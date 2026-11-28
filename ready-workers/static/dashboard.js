const el = id => document.getElementById(id);
const sample = el('csv').value;
el('sample').onclick = () => { el('csv').value = sample; el('file').value = ''; };
el('file').onchange = async () => { if (el('file').files[0]) el('csv').value = await el('file').files[0].text(); };
const scenarios = {'healthy':'Healthy','document-unavailable':'Document unavailable','degraded-recovery':'Degraded recovery'};
async function refresh() {
  const response = await fetch('/ledger', {cache:'no-store'});
  if (!response.ok) throw Error('Ledger unavailable');
  const rows = await response.json();
  el('rows').replaceChildren(...rows.map(r => {
    const tr = document.createElement('tr');
    for (const value of [scenarios[r.profile],r.arm==='A'?'A · Immediate':'B · Hold',r.correct+' / '+r.n,Math.round(r.ms)+' ms',r.attempts]) {
      const td=document.createElement('td'); td.textContent=value; tr.append(td);
    }
    return tr;
  }));
}
let pending;
el('form').onsubmit = async event => {
  event.preventDefault(); el('submit').disabled=true;
  const body=el('csv').value, profile=el('profile').value;
  if (!pending || pending.body!==body || pending.profile!==profile) pending={id:crypto.randomUUID(),body,profile};
  try {
    const response=await fetch('/imports/'+pending.id+'?profile='+profile,{method:'POST',headers:{'Content-Type':'text/csv'},body});
    if (!response.ok) throw Error('Import returned '+response.status+'. Check the CSV or retry.');
    const r=await response.json(); pending=null;
    const title=document.createElement('strong'); title.textContent=r.state==='correct'?'Correct by deadline':r.state;
    const info=document.createElement('p'); info.textContent=(r.arm==='A'?'A · Start immediately':'B · Bounded hold')+' | '+Math.round(r.latency_ms)+' ms / 1,000 ms';
    const pre=document.createElement('pre'); pre.textContent='id,cents\n'+r.output.map(row=>row.join(',')).join('\n');
    const detail=document.createElement('small'); detail.textContent='Remote identity attempts: '+r.remote_attempts+' · Transmitted: '+r.remote_transmitted;
    el('receipt').replaceChildren(title,info,pre,detail);
    await refresh();
  } catch(error) { el('receipt').textContent=error.message; }
  finally {el('submit').disabled=false;}
};
refresh(); setInterval(()=>refresh().catch(()=>{}),5000);
