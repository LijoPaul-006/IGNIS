const fs=require('fs'),vm=require('vm'),assert=require('assert')
const src=fs.readFileSync(__dirname+'/IGNIS-Adaption.html','utf8').split('<script>')[1].split('</script>')[0]
const ctx={assert,console,clearInterval,Option:function(){},document:{getElementById:id=>nodes[id]??={value:id==='pool'?'all':'0',replaceChildren(){}},querySelectorAll:()=>[]}}
const nodes={}
vm.runInNewContext(src+`
;(async()=>{
const rows=csv.trim().split('\\n').slice(1)
assert.equal(rows.length,600)
for(let i=0;i<600;i++) {
 const r=rows[i].split(',').map(Number)
 predict(cases[i]).forEach((v,j)=>assert(Math.abs(v-r[9+j])<1e-7))
}
for(const k of ['win','loss','tie','initial','targeted']){
 el('pool').value=k;populate();await el('run').onclick();console.log(k,list.length,el('verdict').textContent)
}
for(const s of data.trace){
 const a=await(await ignisSimulation({body:JSON.stringify({...s,pair:1,weather:0,speed:20})})).json()
 assert.equal(a.nearest.at(-1).area,s.risk[0]);assert.equal(a.risk.at(-1).area,s.team[0])
}
console.log('Passed 1200 predictions and 133 paired replays')
})()`,ctx)
