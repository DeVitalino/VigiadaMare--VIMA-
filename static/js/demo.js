/* Motor de reserva em JavaScript: espelha simulator.py (rev.2), sem calibração. */
window.MareDemo=(()=>{
 const defaults={area_m2:100000,runoff_coefficient:.8,storage_capacity_m3:4000,drainage_capacity_m3h:2400,pump_capacity_m3h:600,initial_volume_m3:1200};
 const rain=[0,0,2,5,12,28,40,35,20,8,2,0,0,0,0,0,0,0,0,0,0,0,0,0];
 const sea=[-.65,-.5,-.2,.1,.4,.7,.9,.85,.65,.3,-.1,-.45,-.65,-.55,-.3,0,.35,.65,.8,.65,.35,0,-.35,-.6];
 const localISO=t=>new Date(t-3*3600000).toISOString().slice(0,19)+'-03:00';
 const round=(v,n=3)=>Math.round(v*10**n)/10**n;
 function forecast(){const now=Date.now(),start=Math.floor(now/3600000)*3600000+3600000;return {source:'demo',region:'Itapagipe',timezone:'America/Bahia',updated_at:localISO(now),sea_level_reference:'MSL',forecast:rain.map((r,i)=>({time:localISO(start+i*3600000),precipitation_mm:r,sea_level_m:sea[i]}))};}
 const levels=['low','moderate','high','critical'];
 function run(f,p,start=null,end=null){let v=p.initial_volume_m3,overflow=0,pumped=0,peak=v;const cap=p.storage_capacity_m3,rows=[];
  f.forEach((x,i)=>{const incoming=x.precipitation_mm*p.area_m2*p.runoff_coefficient/1000,prev=i?f[i-1].sea_level_m:x.sea_level_m;let spill=0,pump=0,hourPeak=v;
   for(let j=0;j<12;j++){const waterLevel=prev+(x.sea_level_m-prev)*(j+.5)/12;let available=v+incoming/12;const head=-.4+Math.min(1,available/cap)-waterLevel;const natural=Math.min(available,p.drainage_capacity_m3h*Math.min(1,Math.sqrt(Math.max(0,head)))/12);available-=natural;
    const early=start!==null&&i>=start&&(end===null||i<end);const q=available>=.55*cap||early?Math.min(p.pump_capacity_m3h/12,Math.max(0,available-.05*cap)):0;available-=q;spill+=Math.max(0,available-cap);v=Math.min(cap,available);pump+=q;hourPeak=Math.max(hourPeak,v);}
   overflow+=spill;pumped+=pump;peak=Math.max(peak,hourPeak);const risk=spill>1e-8||hourPeak/cap>=1?'critical':hourPeak/cap>=.85?'high':hourPeak/cap>=.55?'moderate':'low';rows.push({v,spill,pump,risk});});return {rows,overflow_m3:overflow,pumped_m3:pumped,peak_volume_m3:peak};}
 function simulate(body){const p=body.parameters,f=body.forecast;if(body.source!=='demo'||body.sea_level_reference!=='MSL'||!Array.isArray(f)||f.length<1||f.length>24)throw Error('Cenário local inválido.');for(const k of Object.keys(defaults)){if(!Number.isFinite(p[k])||p[k]<0||p[k]>1e9)throw Error('Parâmetro inválido: '+k);}if(p.area_m2<1||p.storage_capacity_m3<1||p.runoff_coefficient>1||p.initial_volume_m3>p.storage_capacity_m3)throw Error('Parâmetros inválidos.');
  const r=run(f,p);let q=r;const better=(a,b)=>round(a.overflow_m3,6)<round(b.overflow_m3,6)||(round(a.overflow_m3,6)===round(b.overflow_m3,6)&&round(a.pumped_m3,6)<round(b.pumped_m3,6));
  if(r.overflow_m3>1e-8&&p.pump_capacity_m3h>0)for(let start=0;start<f.length;start++)for(let end=start+1;end<=f.length;end++){const candidate=run(f,p,start,end);if(better(candidate,q))q=candidate;}
  const timeline=f.map((x,i)=>({...x,reactive_volume_m3:round(r.rows[i].v),predictive_volume_m3:round(q.rows[i].v),reactive_overflow_m3:round(r.rows[i].spill),predictive_overflow_m3:round(q.rows[i].spill),risk_level:r.rows[i].risk,reactive_pumped_m3:round(r.rows[i].pump),predictive_pumped_m3:round(q.rows[i].pump)}));
  const windows=timeline.filter(x=>['high','critical'].includes(x.risk_level));const totals=x=>Object.fromEntries(['overflow_m3','pumped_m3','peak_volume_m3'].map(k=>[k,round(x[k])]));
  return {source:'demo',validated:false,summary:{risk_level:levels[Math.max(...timeline.map(x=>levels.indexOf(x.risk_level)))],peak_precipitation_mm:Math.max(...f.map(x=>x.precipitation_mm)),peak_sea_level_m:Math.max(...f.map(x=>x.sea_level_m)),critical_start:windows[0]?.time??null,critical_end:windows.at(-1)?.time??null},reactive:totals(r),predictive:totals(q),reduction_percent:round(r.overflow_m3>1e-8?Math.max(0,Math.min(100,100*(1-q.overflow_m3/r.overflow_m3))):0,2),timeline};}
 function scenario(peakRain,peakSea,base=forecast()){const maxRain=Math.max(...base.forecast.map(x=>x.precipitation_mm)),maxSea=Math.max(...base.forecast.map(x=>x.sea_level_m));return {...base,source:'demo',forecast:base.forecast.map(x=>({...x,precipitation_mm:round(maxRain?x.precipitation_mm/maxRain*peakRain:0),sea_level_m:round(x.sea_level_m+peakSea-maxSea)}))};}
 return {defaults,forecast,simulate,scenario};})();
