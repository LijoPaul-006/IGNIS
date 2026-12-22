<div id="lab"><small>RESEARCH &amp; EVALUATION</small><h1>Model Lab</h1><div class="tabs"><a href="/forecast">Validation</a><a href="#adaption">Adaption AI</a><a href="#stress">Stress test</a></div><div data-tab="models">
<p>Next-day fire detection · US satellite records · 1 km cells</p>
</div><div data-tab="adaption"><div id="report"></div></div><div data-tab="models"><div id="validation"></div>
</div><div data-tab="stress"><h2 id="stress">Scenario stress test</h2>
<article>
<p>Compare nearest and risk-weighted dispatch under identical conditions over eight simulated hours.</p>
<button id="local">Run 12 local scenarios</button><button id="download" disabled>Save results</button>
<details><summary>Import Adaption AI scenarios · JSONL</summary>
<p>Dataset ID and JSONL export required. Up to 100 scenarios per file, 2 MB maximum. Duplicate and invalid scenarios are excluded.</p>
<label>Dataset ID <input id="source" maxlength="120"></label><input type="file" id="batch" aria-label="Import scenarios" accept=".jsonl,.json"><button id="import">Run import</button></details>
<p id="progress" role="status">Run the sample scenarios or import a dataset.</p>
<div id="outcomes"></div></article></div></div>
<script>
{
const q=k=>document.getElementById(k), fields=['seed','origin','units','wind','shift']
let result
function parseScenario(row){
 let s=JSON.parse(row)
 if(typeof s.enhanced_completion==='string')s=JSON.parse(s.enhanced_completion)
 if(Object.keys(s).length!==5||!fields.every(k=>Number.isInteger(s[k]))||s.seed<0||s.seed>99999||s.origin<0||s.origin>4095||s.units<1||s.units>4||![0,90,180,270].includes(s.wind)||![6,18,49].includes(s.shift))throw Error()
 return Object.fromEntries(fields.map(k=>[k,s[k]]))
}
async function batch(local){
 for(const id of ['local','download','import'])q(id).disabled=true
 q('outcomes').replaceChildren()
 try{
 const file=q('batch').files[0],id=q('source').value.trim()
 if(!local&&(!id||!file||file.size>2000000))throw Error('Enter a dataset ID and select a JSONL file under 2 MB.')
 const lines=local?Array.from({length:12},(_,i)=>JSON.stringify({seed:Math.floor(i/3)+1,origin:2070,wind:90*Math.floor(i/3),units:3,shift:[6,18,49][i%3]})):(await file.text()).trim().split(/\r?\n/)
 if(lines.length>100)throw Error('Use up to 100 rows per batch.')
 const unique=new Set()
 let rejected=0
 for(const l of lines)try{unique.add(JSON.stringify(parseScenario(l)))}catch{rejected++}
 if(!unique.size)throw Error('No valid scenarios. Check the JSON fields.')
 const rows=[]
 result={source:local?'Local simulation':'Imported scenarios',dataset:local?null:id,file:local?null:file.name,rejected,duplicates:lines.length-rejected-unique.size,rows}
 for(const body of unique){
 q('progress').textContent='Running '+(rows.length+1)+' / '+unique.size
 const r=await fetch('/simulate',{method:'POST',body})
 if(!r.ok)throw Error('Simulation failed.')
 const a=await r.json()
 const summary=f=>{const x=f.at(-1);return {hectares:x.area,actions:x.used,meters:100*x.travel,extinctionMinutes:x.active.length?null:10*(f.length-1)}}
 const nearest=summary(a.nearest),risk=summary(a.risk)
 rows.push({scenario:JSON.parse(body),nearest,risk,savedHa:nearest.hectares-risk.hectares})
 }
 q('progress').textContent=result.source+' · '+rows.length+' completed · '+rejected+' rejected · '+result.duplicates+(result.duplicates===1?' duplicate':' duplicates')+' · Mean reduction '+(rows.reduce((t,r)=>t+r.savedHa,0)/rows.length).toFixed(1)+' ha'
 q('outcomes').innerHTML='<table><tr><th>Seed / wind reversal</th><th>Nearest ha</th><th>Risk ha</th><th>Saved ha</th></tr>'+rows.map(r=>'<tr><td>'+r.scenario.seed+' / '+(r.scenario.shift===49?'None':r.scenario.shift/6+' h')+'</td><td>'+r.nearest.hectares+'</td><td>'+r.risk.hectares+'</td><td>'+r.savedHa+'</td></tr>').join('')+'</table>'
 q('download').disabled=false
 }catch(e){q('progress').textContent=e.message}finally{q('local').disabled=q('import').disabled=false}
}
q('local').onclick=()=>batch(true)
q('import').onclick=()=>batch(false)
q('download').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));a.download='ignis-batch.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
}
</script>
