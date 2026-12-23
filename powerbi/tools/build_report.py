"""Build the native report definition from the repository's own forecast output."""
from pathlib import Path
import csv, gzip, json, io, base64, uuid, hashlib, os, statistics as st
from datetime import date
from collections import defaultdict
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source-root',type=Path,default=Path(__file__).resolve().parents[2],help='Repository root containing outputs/')
parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parents[1])
args=parser.parse_args();src=args.source_root;out=args.out
d=json.loads((src/'outputs/studio.json').read_text()); metrics=json.loads((src/'outputs/evaluation.json').read_text())['metrics']
groups=d['days']; rows=[]
for day in groups:
    t=day['date']; matched=1 if day['actual_peak_hour']==day['forecast_peak_hour'] else 0
    assert all(len(day[k])==24 for k in ['actual','forecast','baseline','lower','upper'])
    for h in range(24): rows.append([t,t[:7],h,*[day[k][h] for k in ['actual','forecast','baseline','lower','upper']],matched])
assert len(rows)==1464 and len({(r[0],r[2]) for r in rows})==1464
hmean=lambda ix:st.mean(abs(r[3]-r[ix]) for r in rows)
ref=[hmean(4),hmean(5),1-hmean(4)/hmean(5),st.mean([int(x['actual_peak_hour']==x['forecast_peak_hour']) for x in groups]),sum(r[6]<=r[3]<=r[7] for r in rows)/len(rows)]
for got,ex,tol in zip(ref,[metrics['model']['mae'],metrics['baseline']['mae'],metrics['improvement_pct']/100,metrics['peak_hour_exact_hit_pct']/100,metrics['band_test_coverage_pct']/100],[.0001,.0001,.00001,1e-9,1e-9]): assert abs(got-ex)<=tol,(got,ex)
N='PlantEnergy'; T='Hourly'; model=out/(N+'.SemanticModel'); report=out/(N+'.Report')
schema='https://developer.microsoft.com/json-schemas/fabric/'
def J(p,d): p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
def W(p,s): p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s.rstrip()+'\n')
def doc(sc,**kw): return {'$schema':schema+sc+'/schema.json',**kw}
J(out/(N+'.pbip'),doc('pbip/pbipProperties/1.0.0',version='1.0',artifacts=[{'report':{'path':N+'.Report'}}],settings={'enableAutoRecovery':True}))
J(model/'definition.pbism',doc('item/semanticModel/definitionProperties/1.0.0',version='4.2',settings={}))
J(report/'definition.pbir',doc('item/report/definitionProperties/2.0.0',version='4.0',datasetReference={'byPath':{'path':'../'+N+'.SemanticModel'}}))
J(report/'definition/version.json',doc('item/report/definition/versionMetadata/1.0.0',version='2.0.0'))
J(report/'definition/report.json',doc('item/report/definition/report/3.0.0',themeCollection={}))
page='energyReview';pd=report/'definition/pages'/page
J(pd.parent/'pages.json',doc('item/report/definition/pagesMetadata/1.0.0',pageOrder=[page],activePageName=page))
W(model/'definition/database.tmdl','database\n\tcompatibilityLevel: 1601')
W(model/'definition/model.tmdl',"model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\nref table Hourly")
cols=['Day','Month','Hour','Actual','Forecast','PriorWeek','LowerBound','UpperBound','PeakMatch']; types=['string','string','int64','double','double','double','double','double','int64']
meas={
'Actual kWh':('AVERAGE ( Hourly[Actual] )','#,##0.0','Measured kWh averaged over visible hourly observations.'),
'Forecast kWh':('AVERAGE ( Hourly[Forecast] )','#,##0.0','Day-ahead gradient-boosted forecast, averaged over visible hours.'),
'Prior week kWh':('AVERAGE ( Hourly[PriorWeek] )','#,##0.0','Same-hour-prior-week benchmark, averaged over visible hours.'),
'Model MAE':('AVERAGEX ( Hourly, ABS ( Hourly[Forecast] - Hourly[Actual] ) )','0.00','Mean absolute hourly forecast error, in kWh.'),
'Baseline MAE':('AVERAGEX ( Hourly, ABS ( Hourly[PriorWeek] - Hourly[Actual] ) )','0.00','Mean absolute hourly error for copying the same hour one week earlier (kWh).'),
'Error reduction':('DIVIDE ( [Baseline MAE] - [Model MAE], [Baseline MAE] )','0.00%','Relative reduction in hourly mean absolute error, not energy savings.'),
'Peak-hour match':('AVERAGEX ( VALUES ( Hourly[Day] ), CALCULATE ( MAX ( Hourly[PeakMatch] ) ) )','0.0%','Share of represented days whose predicted and observed full-day peak hour matches. Each day contributes once.'),
'Band coverage':('AVERAGEX ( Hourly, IF ( Hourly[Actual] >= Hourly[LowerBound] && Hourly[Actual] <= Hourly[UpperBound], 1, 0 ) )','0.0%','Share of visible hours contained in the pointwise empirical band.'),
'Test hours':('COUNTROWS ( Hourly )','#,##0','Number of held-out hourly observations in context.'),
'Test days':('DISTINCTCOUNT ( Hourly[Day] )','#,##0','Number of test days represented in context.')}
b=['/// Day-ahead out-of-sample replay, one row per plant-local hour.','table Hourly']
for name,(exp,fmt,descr) in meas.items():
 b+=['',f'\t/// {descr}',f"\tmeasure '{name}' = {exp}",f'\t\tformatString: {fmt}']
for i,(c,t) in enumerate(zip(cols,types)):
 b+=['',f'\tcolumn {c}',f'\t\tdataType: {t}',f'\t\tsummarizeBy: none',f'\t\tsourceColumn: {c}']
 if i>=3:b.append('\t\tisHidden')
buf=io.StringIO(newline=''); wr=csv.writer(buf,lineterminator='\n');wr.writerow(cols);wr.writerows(rows)
payload=base64.b64encode(gzip.compress(buf.getvalue().encode(),mtime=0)).decode()
fields=', '.join('{"'+c+'", '+({'string':'type text','int64':'Int64.Type','double':'type number'}[t])+'}' for c,t in zip(cols,types))
payload_expr=' &\n'.join('"'+payload[i:i+6000]+'"' for i in range(0,len(payload),6000))
M='let\n    Encoded = '+payload_expr+',\n    Bytes = Binary.Decompress(Binary.FromText(Encoded, BinaryEncoding.Base64), Compression.GZip),\n    Raw = Csv.Document(Bytes, [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),\n    Typed = Table.TransformColumnTypes(Headers, {'+fields+'}, "en-US")\nin\n    Typed'
b+=['','\tpartition Hourly = m','\t\tmode: import','\t\tsource =',*['\t\t\t\t'+l for l in M.splitlines()]]
W(model/'definition/tables/Hourly.tmdl','\n'.join(b))
lit=lambda value:{'expr':{'Literal':{'Value':value}}}
q=lambda text:lit("'"+text.replace("'","''")+"'")
num=lambda n:lit(str(n)+'D')
boolean=lambda v:lit('true' if v else 'false')
col=lambda c:{'solid':{'color':q(c)}}
def props(**params):return [{'properties':params}]
def defaults(**params):return [{'properties':params,'selector':{'id':'default'}}]
NAVY='#102B36'; GREEN='#C9EE77'; CREAM='#F8FBF7'; INK='#17363E'; SOFT='#C1D3D3'; TEAL='#0B766D'; AMBER='#B56122'; BLUE='#44699D'
bg=lambda c:props(show=boolean(True),color=col(c),transparency=num(0))
J(pd/'page.json',doc('item/report/definition/page/2.0.0',name=page,displayName='Forecast review',displayOption='FitToPage',width=1280,height=768,objects={'background':props(color=col(NAVY),transparency=num(0)),'outspace':props(color=col(NAVY),transparency=num(0))}))
def F(name,kind):return {kind:{'Expression':{'SourceRef':{'Entity':T}},'Property':name}}
def proj(name,kind):return {'field':F(name,kind),'queryRef':T+'.'+name,'nativeQueryRef':name}
def qs(**roles):return {'queryState':{k:{'projections':[proj(n,kind) for n,kind in items]} for k,items in roles.items()}}
def padding(n):return props(**{k:num(n) for k in ['top','bottom','left','right']})
visuals=[]
def vis(name,x,y,w,h,visual):
 id=hashlib.sha256(('plant-energy-v1/'+name).encode()).hexdigest()[:20]
 idx=len(visuals); visuals.append((name,x,y,w,h))
 J(pd/'visuals'/id/'visual.json',doc('item/report/definition/visualContainer/2.4.0',name=id,position={'x':x,'y':y,'width':w,'height':h,'z':idx,'tabOrder':idx},visual=visual))
def textbox(name,x,y,w,h,lines):
 paras=[{'textRuns':[{'value':s,'textStyle':{'fontFamily':'Segoe UI Semibold' if bold else 'Segoe UI','fontSize':str(pt)+'pt','color':c,**({'fontWeight':'bold'} if bold else {})}}]} for s,pt,c,bold in lines]
 vis(name,x,y,w,h,{'visualType':'textbox','objects':{'general':props(paragraphs=paras)},'visualContainerObjects':{'background':props(show=boolean(False))}})
def slicer(name,x,w):
 vis('select'+name,x,20,w,80,{'visualType':'slicer','query':qs(Values=[(name,'Column')]),'objects':{'data':props(mode=q('Dropdown')),'header':props(show=boolean(True),text=q(name),fontSize=num(10))},'visualContainerObjects':{'background':bg(CREAM),'padding':padding(8)}})
def card(name,x):
 vis('kpi'+name,x,131,291,110,{'visualType':'cardVisual','query':qs(Data=[(name,'Measure')]),'objects':{'value':defaults(fontSize=num(29),fontColor=col(INK)),'label':defaults(fontSize=num(12),fontColor=col(TEAL)),'padding':defaults(paddingUniform=num(4))},'visualContainerObjects':{'background':bg(CREAM),'padding':padding(8)}})
def chart(name,kind,x,w,measures,colors,title):
 y=260;h=352;query=qs(Category=[('Hour','Column')],Y=[(n,'Measure') for n in measures]);query['sortDefinition']={'sort':[{'field':F('Hour','Column'),'direction':'Ascending'}]}
 objects={'legend':props(show=boolean(True),position=q('Top'),fontSize=num(9)),'categoryAxis':props(showAxisTitle=boolean(True),titleText=q('Plant-local start hour')),'valueAxis':props(showAxisTitle=boolean(True),titleText=q('kWh'),start=num(0)),'dataPoint':[{'selector':{'metadata':T+'.'+m},'properties':{'fill':col(c)}} for m,c in zip(measures,colors)]}
 vis(name,x,y,w,h,{'visualType':kind,'query':query,'objects':objects,'visualContainerObjects':{'title':props(show=boolean(True),text=q(title),fontColor=col(INK),fontSize=num(14),bold=boolean(True)),'background':bg(CREAM),'padding':padding(10)}})
textbox('header',24,10,805,108,[('CLEVERSTREAMS  /  MANUFACTURING INTELLIGENCE',11,GREEN,True),('Plant energy forecast review',25,CREAM,True),('Day-ahead replay  |  South Korea  |  Held-out period: Nov–Dec 2018',12,SOFT,False)])
slicer('Month',850,172);slicer('Day',1038,217)
for n,x in zip(['Model MAE','Baseline MAE','Error reduction','Peak-hour match'],[24,338,652,966]): card(n,x)
chart('demand','lineChart',24,730,['Actual kWh','Forecast kWh','Prior week kWh'],[INK,TEAL,AMBER],'Mean hourly energy profile (kWh)')
chart('error','clusteredColumnChart',772,485,['Model MAE','Baseline MAE'],[TEAL,AMBER],'Hourly forecast error (MAE, kWh)')
textbox('evidence',24,633,1232,126,[('HOW TO READ THIS REPORT',11,GREEN,True),('Filter to one day to replay its 24 hours; with several days selected, each chart point is an average.',13,CREAM,False),('MAE = mean absolute hourly error in kWh. A peak match is the exact highest-use hour, not a billing-demand peak.',11,SOFT,False),('Historical benchmark from one steel plant. Lower forecast error does not establish energy savings.',11,SOFT,False)])
W(out/'.gitignore','**/.pbi/\n*.pbix\n*.user')
print({'hours':len(rows),'days':len(groups),'metrics':ref,'visuals':len(visuals),'bytes_embedded':len(payload)})
