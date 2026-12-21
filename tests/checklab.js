const fs=require('fs'),vm=require('vm'),assert=require('assert')
const nodes={}
const document={getElementById:id=>nodes[id]??={files:[],value:'',replaceChildren(){}}}
const fetchServer=(url,opts)=>fetch('http://127.0.0.1:8769'+url,opts)
const html=fs.readFileSync('frontend/forecast.html','utf8')
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)]
scripts.forEach(x=>new vm.Script(x[1]))
vm.runInNewContext(scripts[0][1],{document,fetch:fetchServer})
;(async()=>{
await nodes.local.onclick()
console.log(nodes.progress.textContent)
assert(nodes.progress.textContent.includes('12 completed'))
const row=JSON.stringify({enhanced_completion:fs.readFileSync('docs/example.json','utf8')})
nodes.batch.files=[{size:600,text:async()=>[row,row,'{}'].join('\n')}]
nodes.source.value='fixture'
await nodes.import.onclick()
console.log(nodes.progress.textContent)
assert(nodes.progress.textContent.includes('1 completed · 1 rejected · 1 duplicates'))
})()
