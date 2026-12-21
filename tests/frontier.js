const fs=require('fs'),vm=require('vm'),assert=require('assert')
const html=fs.readFileSync('frontend/forecast.html','utf8')
const results=JSON.parse(fs.readFileSync('frontend/results.json'))
const nodes={frontier:{textContent:html.split('id="frontier">')[1].split('</script>')[0]},model:{value:'front'},cases:{add(){},selectedIndex:0}}
const box={replaceChildren(){this.maps=[]},append(a){this.maps.push(a)}}
const document={getElementById:id=>nodes[id]??={},querySelector:()=>box,createElement:()=>({querySelector:()=>({getContext:()=>({fillRect(){}})})})}
vm.runInNewContext([...html.matchAll(/<script>([\s\S]*?)<\/script>/g)][1][1],{document,Option:function(){},fetch:async()=>({json:async()=>results})})
setImmediate(()=>{
 for(const display of ['fire','errors'])for(const value of ['front','base']){
  nodes.errors.value=display
  nodes.model.value=value
  nodes.model.onchange()
  assert(nodes.metrics.innerHTML.includes(value==='front'?'0.348':'0.342'))
  assert.equal(nodes.replay.hidden,value==='front')
  results.samples.forEach((s,i)=>{
   nodes.cases.selectedIndex=i
   nodes.cases.onchange()
   assert.equal(box.maps.length,3);assert.equal(box.maps[1].innerHTML.includes('Forecast errors'),display==='errors')
   const [hits,fp,fn]=nodes.info.textContent.match(/\d+/g).map(Number)
   assert.equal(hits+fn,s.actual.filter(v=>v===1).length)
   if(value==='front')assert.equal(hits+fp,JSON.parse(nodes.frontier.textContent).tiles[s.tile].length)
  })
 }
 console.log('48 forecast views passed')
})
