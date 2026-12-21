const fs=require('fs'),vm=require('vm'),assert=require('assert')
const html=fs.readFileSync('frontend/index.html','utf8')
const nodes={}
for(const [,id] of html.matchAll(/id="(.*?)"/g))nodes[id]={focus(){},removeAttribute(){},click(){this.onclick()}}
const main={}
const context={document:{querySelector:()=>main,body:{classList:{add(){},remove(){}}},addEventListener(){}},window:{scrollTo(){}},$:id=>nodes[id],draw(){},focusMap(){},pause(){}}
vm.runInNewContext('const chapters='+fs.readFileSync('frontend/app.js','utf8').split('const chapters=')[1],context)
nodes.time.value=14
nodes.present.click()
for(const target of ['/forecast#intelligence','/forecast#adaption','/forecast','/forecast#historical','/forecast#blackout']){
 nodes.nextSlide.click()
 assert.equal(nodes.evidence.src,target)
 assert(main.hidden)
}
nodes.nextSlide.click()
assert.equal(nodes.time.value,48)
assert(!main.hidden)
nodes.prevSlide.click()
nodes.nextSlide.click()
nodes.nextSlide.click()
assert.equal(nodes.time.value,14)
assert(nodes.brief.hidden)
console.log('Presentation navigation and timeline restoration passed')
