'use strict';
(() => {
  const el = id => document.getElementById(id);
  const loc = new Intl.NumberFormat('en-US', {maximumFractionDigits: 1});
  const fmt = n => loc.format(n);
  const round0 = n => Math.round(n).toLocaleString('en-US');
  const usd = n => new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2}).format(n);
  const hour = i => String(i).padStart(2,'0')+':00';
  const dateLabel = (s, short=false) => new Intl.DateTimeFormat('en-US',{timeZone:'UTC',weekday:short?undefined:'short',day:'numeric',month:short?'short':'long',year:'numeric'}).format(new Date(s+'T12:00:00Z'));
  const safe = v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const card=(label,value,note,accent=false)=>'<article class="card'+(accent?' accent':'')+'"><span>'+safe(label)+'</span><b>'+safe(value)+'</b><small>'+safe(note)+'</small></article>';
  let memo,drawAgain;
  function draw(target, day, obs, base, band, mini) {
    const host=el(target); const w=Math.max(270,Math.floor(host.clientWidth||590)); const h=mini?(w<500?165:193):(w<500?210:280);
    const left=w<390?35:43, right=10, top=16, bottom=h-28, width=w-left-right, height=bottom-top;
    const vals=[...day.forecast,...(obs?day.actual:[]),...(base?day.baseline:[]),...(band?day.upper:[])];
    const hi=Math.max(1,...vals);const p=Math.pow(10,Math.floor(Math.log10(hi/4))), s=[1,2,2.5,5,10].map(v=>v*p).find(v=>v>=hi/4)||10*p;const ymax=Math.ceil(hi/s)*s;
    const x=i=>left+i*width/23,y=v=>bottom-(v/ymax)*height;
    const line=arr=>arr.map((v,i)=>(i?'L':'M')+x(i).toFixed(1)+' '+y(v).toFixed(1)).join(' ');
    let body='<title>'+safe((obs?'Observed and forecast':'Forecast')+' hourly electricity, '+day.date)+'</title><desc>24 hourly energy totals in kilowatt-hours, from midnight to 23:00 plant-local time. '+(mini?'Open the Studio for an accessible hourly table.':'A table of hourly values is provided below.')+'</desc>';
    for(let i=0;i<=Math.round(ymax/s);i++){let tick=i*s;body+='<path class="grid" d="M'+left+' '+y(tick)+' H'+(w-right)+'"/><text class="axis" x="'+(left-6)+'" y="'+(y(tick)+4)+'" text-anchor="end">'+fmt(tick)+'</text>';}
    for (const i of (w<480?[0,6,12,18,23]:[0,4,8,12,16,20,23])){body+='<text class="axis" x="'+x(i)+'" y="'+(h-6)+'" text-anchor="'+(i===23?'end':(i===0?'start':'middle'))+'">'+String(i).padStart(2,'0')+'</text>';}
    if(band){const polygon=day.upper.map((v,i)=>x(i)+','+y(v)).concat(day.lower.map((v,i)=>x(i)+','+y(v)).reverse()).join(' ');body+='<polygon points="'+polygon+'" fill="#d9c597" opacity=".26"/>';}
    if(obs){body+='<path class="observed-area" d="'+line(day.actual)+' L'+x(23)+' '+bottom+' L'+x(0)+' '+bottom+' Z"/>';}
    if(base){body+='<path class="line previous" d="'+line(day.baseline)+'"/>';}
    if(obs){body+='<path class="line observed" d="'+line(day.actual)+'"/>';}
    body+='<path class="line planned" d="'+line(day.forecast)+'"/>';
    host.innerHTML='<svg role="img" viewBox="0 0 '+w+' '+h+'" xmlns="http://www.w3.org/2000/svg">'+body+'</svg>';
  }
  function setupHub(d) {
    const day=d.days[0],m=d.metrics;
    el('sample-date').textContent=dateLabel(day.date)+' · first day in the test period';
    drawAgain=()=>draw('hubchart',day,true,false,false,true);drawAgain();
    el('scorecards').innerHTML=card('Model error',m.model.mae.toFixed(2)+' kWh','Mean absolute error per hour')+card('Last-week rule',m.baseline.mae.toFixed(2)+' kWh','Same held-out hours')+card('Error reduction',fmt(m.improvement_pct)+'%','Versus the last-week rule',true);
    el('test-span').textContent= dateLabel(day.date,true)+' through '+dateLabel(d.days[d.days.length-1].date,true)+' · '+fmt(m.test_days)+' days · '+fmt(m.test_hours)+' unseen hours. The model picked the exact peak hour on '+Math.round(m.peak_hour_exact_hit_pct*m.test_days/100)+' of '+m.test_days+' days. Use it to flag busy periods, not dispatch an exact-hour intervention.';
    el('model-stats').innerHTML='<p><b>Selected model:</b> '+safe(d.model.name)+'. It uses hourly and weekly patterns and prior-day meter readings, not future production schedules. The October error calibration is separate from the final test.</p><table class="scoretable"><caption>Held-out errors, kWh per hour</caption><thead><tr><th scope="col">Method</th><th scope="col">MAE</th><th scope="col">RMSE</th></tr></thead><tbody><tr><th scope="row">Forecast model</th><td>'+m.model.mae.toFixed(2)+'</td><td>'+m.model.rmse.toFixed(2)+'</td></tr><tr><th scope="row">Last-week rule</th><td>'+m.baseline.mae.toFixed(2)+'</td><td>'+m.baseline.rmse.toFixed(2)+'</td></tr></tbody></table>';
    el('quality-note').textContent=fmt(d.source.rows)+' quarter-hour observations · '+fmt(d.quality.complete_hours)+' complete hours · '+d.quality.days+' days in '+d.source.year+'.';
  }
  function download(day, obs){
    const cols=['date','local_hour','day_ahead_kWh','same_hour_last_week_kWh','lower_pointwise_90pct_kWh','upper_pointwise_90pct_kWh',...(obs?['observed_kWh']:[])];
    const lines=day.forecast.map((v,i)=>[day.date,hour(i),v,day.baseline[i],day.lower[i],day.upper[i],...(obs?[day.actual[i]]:[])].join(','));
    const href=URL.createObjectURL(new Blob([[cols.join(','),...lines].join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=href;a.download='cleverstreams-energy-'+day.date+'-'+(obs?'observed':'forecast')+'.csv';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(href),1000);
  }
  function setupStudio(d){
    const days=new Map(d.days.map(v=>[v.date,v]));const select=el('day'),mode=el('view-switch'),rate=el('rate'),band=el('band');
    select.replaceChildren(...d.days.map(x=>new Option(dateLabel(x.date),x.date)));for (const id of ['day','view-switch','rate','download','band'])el(id).disabled=false;
    const current=()=>days.get(select.value), revealed=()=>mode.value==='observed';
    function scenario(){
      const day=current(),r=Number(rate.value);el('rate-label').textContent=usd(r);el('scenario-values').innerHTML='<div><span>Forecast charge</span><b>'+usd(r*day.forecast_total)+'</b></div>'+(revealed()?'<div><span>Meter-based scenario</span><b>'+usd(r*day.actual_total)+'</b></div>':'');
    }
    drawAgain=()=>draw('replaychart',current(),revealed(),true,band.checked,false);
    function refresh(){
      const day=current(), obs=revealed(),pk=day.forecast_peak_hour,actualPk=day.actual_peak_hour;
      el('run-date').textContent=dateLabel(day.date)+' · forecast issued at local midnight · '+(obs?'observations revealed':'observations hidden');
      el('replay-kpis').innerHTML=card('Forecast total',round0(day.forecast_total)+' kWh','Sum of the 24 forecast hours',true)+card('Forecast peak hour',hour(pk),fmt(day.forecast[pk])+' kWh in this hour')+(obs?card('Observed total',round0(day.actual_total)+' kWh','Observed peak: '+hour(actualPk)+' · '+fmt(day.actual[actualPk])+' kWh'):card('Last-week total',round0(day.baseline_total)+' kWh','Benchmark for this day'));
      el('akey').hidden=!obs;drawAgain();
      const delta=day.forecast_total-day.actual_total;
      el('insight').textContent=obs?'The meter peaked at '+hour(actualPk)+(actualPk===pk?', the same hour the model flagged.':', compared with the model’s '+hour(pk)+' peak.')+' The model '+(delta>=0?'overestimated':'underestimated')+' the day’s total by '+fmt(Math.abs(delta))+' kWh.':'The model flags '+hour(pk)+' as the highest-use hour. Compare it with the same-hour-last-week line, then switch to “After the shift” to check it against the meter.';
      el('table-caption').textContent=dateLabel(day.date)+' · plant-local starting hour · kWh';
      el('cols').innerHTML='<tr><th scope="col">Hour</th><th scope="col">Forecast</th><th scope="col">Last week</th>'+(obs?'<th scope="col">Observed</th>':'')+'</tr>';
      el('rows').innerHTML=day.forecast.map((v,i)=>'<tr><th scope="row">'+hour(i)+'</th><td>'+v.toFixed(2)+'</td><td>'+day.baseline[i].toFixed(2)+'</td>'+(obs?'<td>'+day.actual[i].toFixed(2)+'</td>':'')+'</tr>').join('');
      scenario();
    }
    select.onchange=mode.onchange=refresh;band.onchange=drawAgain;rate.oninput=scenario;el('download').onclick=()=>download(current(),revealed());el('band-note').textContent='October-calibrated 90% interval for each hour. It covered '+fmt(d.metrics.band_test_coverage_pct)+'% of held-out hours; this is not a guarantee for an entire day.';refresh();
  }
  function valid(d){return d.schema_version===1&&d.metrics&&d.model&&d.quality&&Array.isArray(d.days)&&d.days.length>0&&d.days.every(v=>/^\d{4}-\d{2}-\d{2}$/.test(v.date)&&['forecast','actual','baseline','lower','upper'].every(k=>Array.isArray(v[k])&&v[k].length===24&&v[k].every(Number.isFinite)));}
  async function init(){try{const resp=await fetch('../outputs/studio.json');if(!resp.ok)throw Error('forecast data unavailable');const d=await resp.json();if(!valid(d))throw Error('unexpected forecast data');(document.body.dataset.view==='hub'?setupHub:setupStudio)(d);window.addEventListener('resize',()=>{clearTimeout(memo);memo=setTimeout(()=>drawAgain?.(),120)});}catch(e){el('error').hidden=false;el('error').textContent='The verified forecast file could not be loaded. Refresh the page to retry. No sample results have been substituted.';}}
  init();
})();
