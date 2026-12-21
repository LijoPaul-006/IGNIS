const fs=require('fs'),vm=require('vm'),assert=require('assert')
const read=f=>fs.readFileSync(f,'utf8'),html=read('mission/Intelligence.html')
const nodes=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],{}]))
const env={location:{protocol:'file:'},document:{getElementById:k=>nodes[k],querySelectorAll:()=>[]}}
nodes.case.value=0;nodes.arm.value='Combined';nodes.split.value='overall'
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],env)
assert(nodes.links.hidden)
const train=JSON.parse(read('reports/tune_holdout.json')).train.Combined.slice(-63)
train.forEach(([s,y],i)=>{nodes.case.value=i;nodes.case.onchange();assert(nodes.sample.textContent.includes(y.toLocaleString('en-US')+' ha'))})
for(const [key,r] of Object.entries(JSON.parse(read('reports/tune.json')))){
 nodes.split.value=key;nodes.split.onchange()
 for(const v of Object.values(r))if(v.mae)assert(nodes.bars.innerHTML.includes(v.mae.toFixed(2)))
}
for(const arm of ['Combined','Local126']){
 nodes.arm.value=arm;nodes.arm.onchange()
 assert.equal((nodes.rest.innerHTML.match(/<tr>/g)||[]).length,22)
}
const page=read('frontend/forecast.html')
assert(page.includes('id="intel"'))
assert(read('frontend/index.html').includes('/forecast#intelligence'))
env.document.querySelector=env.document.getElementById=k=>nodes[k]??={}
env.window={scrollTo(){}}
for(const hash of ['#intelligence','#blackout','#historical','#adaption','#stress','']){
 env.location.hash=hash
 vm.runInNewContext('function route(){'+page.split('function route(){')[1].split('window.addEventListener')[0]+';route()',env)
 assert.equal(nodes.intel.hidden,hash!=='#intelligence')
 assert.equal(nodes.mission.hidden,hash!=='#blackout')
 assert.equal(nodes.main.hidden,['#intelligence','#blackout'].includes(hash))
}
console.log('63 samples, 2 comparisons, both rankings and 6 routes passed')
