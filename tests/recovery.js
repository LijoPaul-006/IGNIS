const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const read=file=>fs.readFileSync(file,'utf8')
const app=read('frontend/app.js')
const line=app.split('\n').find(x=>x.startsWith('const preset='))
for(const [search,want] of [['?forecast=0','0'],['?forecast=11','11'],['?forecast=12',null],['?forecast=oops',null],['?forecast=',null],['',null]]){
 assert.equal(vm.runInNewContext(line+';forecast',{URLSearchParams,location:{search}}),want)
}
const label=app.split('\n').find(x=>x.includes("$('count').textContent"))
const readout=config=>vm.runInNewContext(label,{config,$:()=>({})})
assert.match(readout({units:1,speed:0,shift:18}),/^1 crew .*No reversal/)
assert.match(readout({units:3,speed:20,shift:6}),/^3 crews .*Wind reversal at 1 h/)
const cover=JSON.parse(read('backend/nilgiris.json'))
let calls=0
const env={fetch:async()=>({ok:++calls>1,json:async()=>cover})}
vm.runInNewContext(read('pages/engine.js'),env)
const request={body:JSON.stringify({region:1,origin:2070,seed:1,wind:90,units:1,shift:6})}
;(async()=>{
 await assert.rejects(env.ignisSimulation(request),/Data unavailable/)
 const response=await env.ignisSimulation(request)
 assert.equal((await response.json()).terrain.length,4096)
 await env.ignisSimulation(request)
 assert.equal(calls,2)
 console.log('Forecast links, wind labels and failed terrain download recovery passed')
})()
