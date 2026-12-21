const fs=require('fs'),vm=require('vm'),assert=require('assert')
const js=fs.readFileSync('frontend/app.js','utf8')
const slice=(a,b)=>js.slice(js.indexOf(a),js.indexOf(b,js.indexOf(a)))
const image=(w,h)=>({data:new Uint8ClampedArray(w*h*4)})
const canvas={getContext:()=>({getImageData:(x,y,w,h)=>image(w,h),createImageData:image,
 scale(){},createRadialGradient:()=>({addColorStop(){}}),fillRect(){},beginPath(){},moveTo(){},lineTo(){},stroke(){}})}
const ctx={background:canvas,document:{createElement:()=>canvas},data:{terrain:Array.from({length:4096},(_,i)=>[500+Math.sin(i%64/6)*55])},
 angle:-.52,tilt:.66,zoom:1,relief:true,$:()=>({checked:true,value:2,selectedIndex:0})}
vm.runInNewContext(slice('const clamp=', 'function schedule')+slice('let panX=', 'function render3D')+slice('function pick(', 'for(const m of maps)')+';mesh=buildSurface()',ctx)
for(const size of [437.5,850]){
 const rect={left:28.5,top:312.25,width:size,height:size*490/640}
 const m={getBoundingClientRect:()=>rect}
 const at=(x,y)=>ctx.pick(m,{clientX:rect.left+x*size/640,clientY:rect.top+y*size/640})
 for(const [angle,zoom] of [[-.52,1],[1.2,1.5],[-1.4,2.5]]){
  ctx.angle=angle;ctx.zoom=zoom
  vm.runInNewContext('panX=15;panY=-10;mesh=buildSurface()',ctx)
  for(let i=0;i<4096;i+=17){
   const [x,y]=ctx.mesh.faces[i].mid
   if(x>0&&x<640&&y>0&&y<490)assert.equal(at(x,y),i)
  }
  assert.equal(at(-1,-1),null)
 }
}
console.log('3D cell-centre picking passed at two widths and three camera angles')
// Check the wind projection for all four bearings, including orbit and calm.
vm.runInNewContext(slice('function windVector(', 'function sprite('),ctx)
for(const angle of [0,.65,2.3,-1.18]){
 for(const wind of [0,90,180,270]){
  const v=ctx.windVector(wind,angle,.65,20),reverse=ctx.windVector((wind+180)%360,angle,.65,20)
  const calm=ctx.windVector(wind,angle,.65,0),fast=ctx.windVector(wind,angle,.65,40)
  for(let i=0;i<2;i++){
   assert(Math.abs(v[i]+reverse[i])<1e-10)
   assert(Math.abs(fast[i]-2*v[i])<1e-10)
   assert(calm[i]===0)
  }
 }
}
// Ground selection must survive adding crowns. No tree geometry on water.
ctx.data.cover=Array.from({length:4096},(_,i)=>i%2?[0,0,0,100,0]:[0,100,0,0,0])
ctx.$=id=>({checked:true,value:2,selectedIndex:0})
const oldOwner=ctx.mesh.owner
vm.runInNewContext('mesh=buildSurface()',ctx)
assert.deepStrictEqual(ctx.mesh.owner,oldOwner)
assert(ctx.mesh.treeIds.some(id=>id>=0))
assert(!ctx.mesh.treeIds.some(id=>id>=0&&id%2===1))
console.log('Forest picking, water exclusion, orbit, wind reversal and calm passed')
