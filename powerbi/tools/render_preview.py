"""Render a data-derived PNG preview, not a Power BI runtime screenshot."""
from pathlib import Path
import argparse, json, statistics, math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

p=argparse.ArgumentParser(description=__doc__); p.add_argument('--source-root',type=Path,default=Path(__file__).resolve().parents[2]); p.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'preview.png')
args=p.parse_args(); days=json.loads((args.source_root/'outputs/studio.json').read_text())['days']
actual=lambda day,h: day['actual'][h]
profile={k:[statistics.mean(day[k][h] for day in days) for h in range(24)] for k in ['actual','forecast','baseline']}
mae=lambda day,h,k:abs(day[k][h]-actual(day,h))
error={k:[statistics.mean(mae(day,h,k) for day in days) for h in range(24)] for k in ['forecast','baseline']}
m,b=(statistics.mean(error[k]) for k in ['forecast','baseline']); hits=sum(day['actual_peak_hour']==day['forecast_peak_hour'] for day in days)
S=1.5
BG='#102B36';PANEL='#F8FBF7';INK='#17363E';SOFT='#BFD2D1';G='#C9EE77';T='#0B766D';A='#B56122';MUTE='#486569';GRID='#D7E3DF'
im=Image.new('RGB',(int(1280*S),int(800*S)),BG);draw=ImageDraw.Draw(im)
def xy(*p):return tuple(round(c*S) for c in p)
@lru_cache(None)
def ff(sz,bold=False):
 for name in (['DejaVuSans-Bold.ttf','segoeuib.ttf','Arial Bold.ttf'] if bold else ['DejaVuSans.ttf','segoeui.ttf','Arial.ttf']):
  try:return ImageFont.truetype(name,round(sz*S))
  except OSError:pass
 raise RuntimeError('Install DejaVu Sans or Segoe UI')
def txt(x,y,t,size,color=INK,bold=False,anchor='lt'):
 draw.text(xy(x,y),t,font=ff(size,bold),fill=color,anchor=anchor)
def line(points,color,width=1):draw.line([xy(x,y) for x,y in points],fill=color,width=max(1,round(width*S)),joint='curve')
def rect(x,y,w,h,c):draw.rectangle(xy(x,y,x+w,y+h),fill=c)
def panel(x,y,w,h):draw.rounded_rectangle(xy(x,y,x+w,y+h),radius=round(3*S),fill=PANEL)
def label(x,y,label):txt(x,y,label,11,T,True)
txt(30,23,'CLEVERSTREAMS  /  MANUFACTURING INTELLIGENCE',13,G,True)
txt(29,51,'Plant energy forecast review',34,'#F7FBF5',True)
txt(30,99,'Day-ahead replay   |   South Korea   |   Held-out period: Nov–Dec 2018',15,SOFT)
for title,x,w in [('Month',850,172),('Day',1038,217)]:
 panel(x,20,w,80);txt(x+13,31,title,13,MUTE,True);rect(x+12,55,w-24,31,'#E6EFEA');txt(x+20,63,'All',14)
 line([(x+w-34,69),(x+w-29,73),(x+w-24,69)],MUTE,1.2)
labels=[('Model MAE',f'{m:.2f}','kWh  ·  model error'),('Baseline MAE',f'{b:.2f}','kWh  ·  prior-week error'),('Error reduction',f'{1-m/b:.2%}','relative to prior week'),('Peak-hour match',f'{hits/len(days):.1%}',f'{hits} / {len(days)} complete days')]
for x,(name,value,notes) in zip([24,338,652,966],labels):
 panel(x,131,291,110);label(x+14,143,name.upper());txt(x+13,163,value,32,INK,True);txt(x+15,213,notes,13,MUTE)
for x,w,title in [(24,730,'Mean hourly energy profile (kWh)'),(772,485,'Hourly forecast error (MAE, kWh)')]:
 panel(x,260,w,352);txt(x+15,276,title,19,INK,True)
def legend(x,y,labels):
 for name,color in labels:
  line([(x,y+6),(x+18,y+6)],color,3);txt(x+24,y,name,12,MUTE)
  x+=24+draw.textlength(name,font=ff(12))/S+21
legend(43,312,[('Actual kWh',INK),('Forecast kWh',T),('Prior week kWh',A)])
legend(791,312,[('Model MAE',T),('Baseline MAE',A)])
def plotbox(l,r,t,b,maxv):
 step=20 if maxv<200 else 50
 top=math.ceil(maxv/step)*step
 for tick in range(0,top+1,step):
  y=b-tick/top*(b-t);line([(l,y),(r,y)],GRID);txt(l-7,y,str(tick),10,MUTE,anchor='rm')
 for h in [0,4,8,12,16,20,23]:txt(l+h/23*(r-l),b+9,str(h),10,MUTE,anchor='mt')
 txt((l+r)/2,b+28,'Plant-local start hour',11,MUTE,anchor='mt')
 return lambda v:b-v/top*(b-t)
left,right=79,729; Y=plotbox(left,right,349,553,max(max(v) for v in profile.values()))
for k,c in [('baseline',A),('forecast',T),('actual',INK)]:
 line([(left+h/23*(right-left),Y(v)) for h,v in enumerate(profile[k])],c,2.5)
l,r=821,1235;B=553;Y=plotbox(l,r,349,B,max(max(v) for v in error.values()))
for h in range(24):
 center=l+6+h/23*(r-l-12);wid=5.3
 for off,k,color in [(-wid-0.45,'forecast',T),(.45,'baseline',A)]:
  y=Y(error[k][h]);rect(center+off,y,wid,B-y,color)
txt(30,638,'HOW TO READ THIS REPORT',13,G,True)
txt(30,663,'Filter to one day to replay its 24 hours; with several days selected, each chart point is an average.',16,'#F7FBF5')
txt(30,690,'MAE = mean absolute hourly error in kWh. The peak-hour match is not a billing-demand measure.',14,SOFT)
txt(30,715,'Historical benchmark from one steel plant. Lower forecast error does not establish energy savings.',14,SOFT)
line([(30,752),(1250,752)],'#36525B')
txt(30,766,'DATA-RENDERED PREVIEW  /  DEFAULT SELECTION',11,G,True)
txt(1250,766,'Not a native Power BI Desktop screenshot.',11,SOFT,anchor='rt')
args.output.parent.mkdir(parents=True,exist_ok=True);im.save(args.output,optimize=True)
