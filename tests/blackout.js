const fs=require('fs'),vm=require('vm'),assert=require('assert')
const html=fs.readFileSync('mission/Blackout.html','utf8'),page=fs.readFileSync('frontend/forecast.html','utf8')
assert(page.includes('id="mission"') && page.includes('forecast#blackout'))
const nodes={},ctx=new Proxy({},{get:()=>()=>{}})
function node(){return {selectedIndex:0,children:[],appendChild(b){this.children.push(b)},getContext(){return ctx},setAttribute(){},getBoundingClientRect(){return {left:0,top:0,width:640,height:640}}}}
for(const [,k] of html.matchAll(/id="(\w+)"/g))nodes[k]=node()
nodes.now.value=0;nodes.later.value=3;nodes.routes.checked=true
let tick;vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{setInterval:f=>{tick=f;return 1},clearInterval:()=>{tick=null},document:{getElementById:k=>nodes[k],createElement:node}})
for(const s of [0,1])for(const i of [0,1,2,3,4])for(const a of [0,1])for(const b of [2,3]){
 nodes.scenario.selectedIndex=s;nodes.now.value=a;nodes.later.value=b;nodes.gaps.checked=a
 nodes.steps.children[i].onclick()
 assert(nodes.time.textContent.startsWith('Step '+(18+i*12)))
 assert(nodes.teams.innerHTML.includes('U6'))
 assert(!nodes.a.textContent.includes('NaN')&&!nodes.b.textContent.includes('NaN'))
}
nodes.left.onclick({clientX:639,clientY:639})
assert(nodes.probe.textContent.includes('C4095'))
console.log('40 Blackout views and cell inspection passed')

nodes.cycle.onclick()
assert(nodes.time.textContent.startsWith('Step 18'))
for(let i=0;i<4;i++)tick()
assert(!tick&&nodes.time.textContent.startsWith('Step 66'))
nodes.left.onkeydown({key:'ArrowLeft',preventDefault(){}})
assert(nodes.probe.textContent.includes('C4094'))
console.log('Replay and keyboard selection passed')
