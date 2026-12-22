// Browser port of backend/engine.py. No remote service or credentials.
(function(root){
const N=64, {min,max,abs,imul}=Math
// MT19937 with CPython's single-word integer seeding and 53-bit sampling.
function generator(seed){
 const a=new Uint32Array(624)
 a[0]=19650218
 let i=1
 const mix=(x,c)=>imul(x^(x>>>30),c)
 for(;i<624;i++)a[i]=mix(a[i-1],1812433253)+i
 i=1
 for(let k=0;k<1247;k++){
  a[i]=(a[i]^mix(a[i-1],k<624?1664525:1566083941))+(k<624?seed:-i)
  if(++i===624){a[0]=a[623];i=1}
 }
 a[0]=0x80000000
 let n=624
 function word(){
  if(n===624){
   for(let j=0;j<624;j++){
    const v=(a[j]&0x80000000)|(a[(j+1)%624]&0x7fffffff)
    a[j]=a[(j+397)%624]^(v>>>1)^((v&1)?0x9908b0df:0)
   }
   n=0
  }
  let z=a[n++]
  z^=z>>>11;z^=(z<<7)&0x9d2c5680;z^=(z<<15)&0xefc60000
  return (z^(z>>>18))>>>0
 }
 return ()=>((word()>>>5)*67108864+(word()>>>6))/9007199254740992
}
const dist=(a,b)=>abs(a%64-b%64)+abs((a>>6)-(b>>6))
function planCrews(units,fire,threat,left,travelled){
 const bids=[],chosen=new Map(),taken=new Set()
 units.forEach(([pos,cool,stock],n)=>{
  if(cool||!stock)return
  for(const [i,v] of threat){
   const steps=max(0,dist(pos,i)-1),ticks=max(0,Math.floor((steps-1)/2))
   if(v<=0||ticks>=left||(travelled[n]>=30&&steps>6)||steps+travelled[n]>54)continue
   bids.push([-v*(1+.15*min(3,fire.get(i)-1))/(1+ticks)**2.2,steps,n,i])
  }
 })
 bids.sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2]||a[3]-b[3])
 for(const [,,n,i] of bids)if(!chosen.has(n)&&!taken.has(i)){chosen.set(n,i);taken.add(i)}
 return chosen
}
function run(g,s,policy,prior){
 let fire=new Map([[s.origin,4]]),travel=0,used=0
 const burned=new Set([s.origin]),units=[650,693,3402,3445].slice(0,s.units).map(i=>[i,0,8])
 const travelled=units.map(()=>0),frames=[]
 for(let t=0;t<=48;t++){
  const wind=(s.wind+(t>=s.shift?180:0))%360,rad=wind*Math.PI/180
  const wx=Math.cos(rad),wy=Math.sin(rad),strength=(s.speed??20)/20
  const wet=(s.weather||0)*min(1,max(0,(t-9)/6)),hazard=new Map(),edges=[]
  const active=[...fire.keys()].sort((a,b)=>a-b),threat=new Map(active.map(i=>[i,0]))
  for(const i of active)for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){
   const j=i+dx+dy*N
   if(i%N+dx<0||i%N+dx>=N||j<0||j>=4096||burned.has(j))continue
   const [h,f,m]=g[j],len=Math.hypot(dx,dy)
   const p=min(.95,.38*f*(1-min(.97,max(.02,m+(wet>0?.38:.16)*wet)))*Math.exp(.65*strength*(dx*wx+dy*wy)/len+(h-g[i][0])/45)/len)
   hazard.set(j,1-(1-(hazard.get(j)||0))*(1-p))
   edges.push([i,j,p])
   threat.set(i,threat.get(i)+p*(prior?1+3*prior[j]:1))
  }
  const targets=units.map(()=>null)
  frames.push({active,risk:[...hazard].filter(([,v])=>v>.3).map(([i])=>i),agents:units.map(u=>u.slice()),area:burned.size,travel,used,wind,weather:+wet.toFixed(2),travelled:travelled.slice(),targets})
  if(!active.length||t===48)break
  const plan=policy==='team'?planCrews(units,fire,threat,48-t,travelled):null
  const available=new Set(active)
  units.forEach((u,n)=>{
   if(u[1]){u[1]--;return}
   if(!u[2]||!available.size)return
   let a=plan?.get(n),best=Infinity
   if(!plan)for(const i of available){
    const score=dist(u[0],i)-(policy==='risk'?4*threat.get(i):0)
    if(score<best){best=score;a=i}
   }
   if(a===undefined)return
   targets[n]=a;available.delete(a)
   for(let k=0;k<2&&dist(u[0],a)>1;k++){
    u[0]+=u[0]%64!==a%64?Math.sign(a%64-u[0]%64):64*Math.sign(a-u[0])
    travel++;travelled[n]++
   }
   if(dist(u[0],a)<=1){fire.delete(a);u[1]=1;u[2]--;used++}
  })
  const next=new Map()
  for(const [i,v] of fire)if(v>1)next.set(i,v-1)
  for(const [i,j,p] of edges){
   const k=((s.seed*50+t)*4096+i)*4096+j
   let z=imul(k^Math.floor(k/65536),0x45d9f3b)
   z=imul(z^(z>>>16),0x45d9f3b)>>>0
   if(fire.has(i)&&z/4294967296<p){next.set(j,4);burned.add(j)}
  }
  fire=next
 }
 return frames
}
function simulate(s,cover,samples){
 const random=generator(s.seed),moist=()=>+(.1+.4*random()).toFixed(3)
 const terrain=s.region?cover.map(([h,a,b,w,c])=>[h,w>=50?0:+((.81*a+.56*b+.08*(100-a-b-w-c))/100).toFixed(4),moist()]):
 Array.from({length:4096},(_,i)=>[Math.round(500+120*Math.sin(i%64/9)*Math.cos((i>>6)/11)),+(.35+.65*random()).toFixed(3),moist()])
 if(!terrain[s.origin][1])throw Error('Non-fuel origin')
 if(s.forecast!==undefined){
  const {tile,probability:p}=samples[s.forecast],center=p.indexOf(Math.max(...p))
  const [x,y]=[center%64,center>>6].map(v=>min(576,max(0,v*10-27)))
  const prior=terrain.map((_,i)=>max(0,p[Math.floor((y+(i>>6))/10)*64+Math.floor((x+i%64)/10)])/10000)
  return {terrain,tile,prior,nearest:run(terrain,s,'risk'),risk:run(terrain,s,'risk',prior)}
 }
 const [a,b]=[['nearest','risk'],['risk','team'],['nearest','team']][s.pair??0]
 return {terrain,...(s.region?{cover}:{}),nearest:run(terrain,s,a),risk:run(terrain,s,b)}
}
if(typeof module!=='undefined')module.exports=simulate
else {
 const cache={}
 function load(file){return cache[file]??=fetch(file).then(r=>{
  if(!r.ok)throw Error('Data unavailable')
  return r.json()
 }).catch(error=>{delete cache[file];throw error})}
 root.ignisSimulation=async({body})=>{
  const s=JSON.parse(body)
  const data=simulate(s,s.region?await load('./nilgiris.json'):null,s.forecast!==undefined?(await load('./results.json')).samples:null)
  return {ok:true,json:async()=>data}
 }
}
})(globalThis)
