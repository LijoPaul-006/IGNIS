if(location.hostname==='127.0.0.1'&&['8766','8767','8768'].includes(location.port))location.replace('http://127.0.0.1:8769/'+location.search)
const $=id=>document.getElementById(id),keys=['nearest','risk'],colors=['#ff975b','#a9dbb7']
const preset=new URLSearchParams(location.search),forecast=/^(?:[0-9]|1[01])$/.test(preset.get('forecast'))?preset.get('forecast'):null
const fields=['seed','wind','units','shift','speed','weather']
if(forecast!==null||preset.has('origin'))$('region').value='0'
$('region').disabled=forecast!==null
let snapshot
$('edit').onclick=()=>{
 pause()
 snapshot=[$('region').value,...fields.map(k=>$(k).value)]
 $('settings').showModal()
}
$('close').onclick=()=>$('settings').close()
$('settings').onclose=()=>{if(snapshot)['region',...fields].forEach((k,i)=>$(k).value=snapshot[i])}
for(const [id,n] of [['back',-1],['forward',1]])$(id).onclick=()=>{pause();$('time').stepUp(n);draw()}
let data,config,timer,origin=2070,request=0,background,hover=null
const pairs=[['Nearest response','Risk-weighted response'],['Risk-weighted response','Coordinated response'],['Nearest response','Coordinated response']]
const initialPair=['0','1','2'].includes(preset.get('pair'))?+preset.get('pair'):preset.has('origin')?0:1
$('pair').value=initialPair
$('pair').hidden=forecast!==null
$('pair').onchange=()=>run()
const names=forecast===null?[...pairs[initialPair]]:['Local spread risk','Local + daily forecast']
$('maps').innerHTML=names.map((name,k)=>'<article style="--c:'+colors[k]+'"><button class="expand" aria-label="Focus map '+(k?'B':'A')+'" aria-pressed="false"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6"/></svg></button><h2>'+name+'</h2><canvas aria-label="'+name+'" width="640" height="640"></canvas><div class="stats"></div></article>').join('')
const maps=[...document.querySelectorAll('canvas')]
function focusMap(chosen){
 maps.forEach(m=>{
   m.parentElement.hidden=!!chosen&&chosen!==m
   m.parentElement.querySelector('button').setAttribute('aria-pressed',String(chosen===m))
 })
 $('maps').classList.toggle('single',!!chosen);schedule()
}
maps.forEach(m=>m.parentElement.querySelector('button').onclick=()=>focusMap($('maps').classList.contains('single')?null:m))
document.addEventListener('keydown',e=>{if(e.key==='Escape')focusMap(null)})
names.forEach((n,k)=>$('roster').add(new Option(n,k)))
$('roster').value='1'
function pause(){document.body.classList.remove('playing');clearInterval(timer);timer=null;$('play').textContent='Play'}
function terrain(){
 const layer=$('layer').selectedIndex; $('trees').disabled=layer!==0
 $('gradient').textContent=['Click to ignite','Darker blue = wetter','Darker green = denser','Lighter = higher','Green trees · straw grass/crops · grey built · blue water'][layer]
 const c=document.createElement('canvas');c.width=c.height=640
 const ctx=c.getContext('2d'),im=ctx.createImageData(640,640),g=data.terrain
 const alt=(x,y)=>g[Math.min(63,Math.max(0,y))*64+Math.min(63,Math.max(0,x))][0]
 for(let y=0;y<640;y++)for(let x=0;x<640;x++){
  const i=Math.floor(x/10),j=Math.floor(y/10),u=x/10-i,v=y/10-j
  const [,fuel,m]=g[j*64+i],a=alt(i,j),b=alt(i+1,j),d=alt(i,j+1)
  const h=(a*(1-u)+b*u)*(1-v)+(d*(1-u)+alt(i+1,j+1)*u)*v
  const real=!!data.cover
  const light=real?Math.max(-32,Math.min(38,(b+d-2*a)*.55))+(h-2250)*.055:(b+d-2*a)*1.45+(h-500)*.12
  const offset=real?(h-1870)*.31:h-380
  const grain=((Math.imul(x*1163+y*16529,2654435761)>>>16)%19)-9
  const contour=0
  const shade=light+grain+contour
  let col=layer===0?[47+shade-fuel*12,79+shade+20*fuel,64+shade+12*m]:layer===1?[160-270*m,230-230*m,240-140*m]:layer===2?[210-185*fuel,231-150*fuel,138-80*fuel]:[40+offset*.7+contour,64+offset*.59+contour,75+offset*.43+contour]
  if(real){
   const [,tree,other,water,built]=data.cover[j*64+i]
   if(layer===4)col=water>=50?[50,135,196]:built>=40?[150,148,160]:tree>other?[33,102,73]:[175,155,91]
   if(layer===0){
    if(built>40)col=[80+light,84+light,96+light]
    else if(water>=50)col=[39,102,161]
    else if(other>tree)col=[91+shade,98+shade,53+shade]
   }
  }
  im.data.set([...col,255],(640*y+x)*4)
 }
 ctx.putImageData(im,0,0)
 if(data.prior)data.prior.forEach((p,i)=>{ctx.fillStyle='rgba(180,114,255,'+Math.min(.85,p*2)+')';ctx.fillRect(i%64*10,(i>>6)*10,10,10)})
 return c
}
const xy=i=>[i%64*10+5,(i>>6)*10+5],loc=i=>(i%64)+', '+(i>>6)
function draw(){
 if(!data)return
 const t=+$('time').value,at=f=>f[Math.min(t,f.length-1)]
 const shift=config.shift
 $('event').textContent=t===0?'Ignition':t===48?'End of exercise':!config.speed||shift>48?'No wind reversal':t<shift?'Wind reverses in '+(shift-t)*10+' min':t===shift?'Wind reversal':'Wind reversed at '+shift/6+' h'
 Array.from($('hours').children).forEach((b,h)=>{
   b.classList.toggle('moment',h===Math.floor(t/6))
   b.classList.toggle('shift',config.speed>0&&h*6===shift)
 })
 $('time').style.setProperty('--progress',100*t/48+'%')
 $('site').textContent=data.cover?'Doddabetta':data.prior?'Forecast experiment':'Synthetic terrain'
 $('count').textContent=config.units+(config.units===1?' crew':' crews')+'  ·  '+(!config.speed||config.shift>48?'No reversal':'Wind reversal at '+config.shift/6+' h')
 $('gradient').textContent=$('layer').selectedIndex===0?(relief?(panMode?'Drag to pan · Turn off Pan to ignite':'Drag to orbit · Click to ignite'):'Click to ignite'):$('gradient').textContent
 $('clock').textContent=Math.floor(t/6)+'h '+String(t%6*10).padStart(2,'0')+'m'
 maps.forEach((map,k)=>{
  const frames=data[keys[k]],f=at(frames),ctx=map.getContext('2d')
  map.parentElement.classList.toggle('out',!f.active.length)
  if(relief)render3D(ctx,frames,f,t)
  else {
  ctx.drawImage(background,0,0)
  const cell=(i,color)=>{ctx.fillStyle=color;ctx.fillRect(i%64*10,(i>>6)*10,10,10)}
  for(const step of frames.slice(0,t+1))for(const i of step.active)cell(i,'#40363b')
  for(const i of f.risk)cell(i,'#ffda75')
  f.active.forEach(i=>cell(i,i%3?'#ff6532':'#ff943d'))
  ctx.lineWidth=2;ctx.strokeStyle='#b6fcffac'
  f.agents.forEach(([i],n)=>{
   ctx.beginPath();frames.slice(0,t+1).forEach(frame=>ctx.lineTo(...xy(frame.agents[n][0])));ctx.stroke()
   if(f.targets[n]!=null){ctx.setLineDash([6,6]);ctx.beginPath();ctx.moveTo(...xy(i));ctx.lineTo(...xy(f.targets[n]));ctx.stroke();ctx.setLineDash([])}
  })
  f.agents.forEach(([i,c,n],idx)=>{
   const [x,y]=xy(i)
   ctx.beginPath();ctx.arc(x,y,13,0,Math.PI*2);ctx.fillStyle=n?'#8cffff':'#b0bec5';ctx.fill();ctx.strokeStyle='#101a23';ctx.stroke()
   ctx.font='bold 16px Arial';ctx.textAlign='center';ctx.fillStyle='#09161f';ctx.fillText(idx+1,x,y+5)
  })
  ctx.fillStyle='#0b171ed9';ctx.fillRect(10,592,132,38);ctx.fillStyle='white';ctx.font='16px Arial';ctx.textAlign='center';ctx.fillText('1 km',76,613);ctx.fillRect(26,619,100,3)
  if(hover!==null){ctx.strokeStyle='white';ctx.strokeRect(hover%64*10,(hover>>6)*10,10,10)}
  }
  map.nextElementSibling.innerHTML=[['Affected',f.area.toLocaleString()+' ha'],['Active cells',f.active.length],['Actions',f.used],['Travel',(f.travel/10).toFixed(1)+' km']].map(([l,v])=>'<span>'+l+'<b>'+v+'</b></span>').join('')
 })
 const a=at(data.nearest),b=at(data.risk),delta=a.area-b.area
 $('delta').textContent=(delta>0?'+':'')+delta+' ha'
 $('delta').style.color=delta<0?colors[0]:colors[1]
 $('difference').textContent=delta===0?'Equal area affected':(100*Math.abs(delta)/a.area).toFixed(1)+'% '+(delta>0?'less':'more')+' area affected under B'
 const max=Math.max(...keys.map(k=>data[k].at(-1).area))
 $('peak').textContent='Peak '+max+' ha'
 $('plot').innerHTML=[1,40,80].map(y=>'<path stroke="#35434c" d="M0 '+y+'h260"/>').join('')+keys.map((k,n)=>'<polyline fill="none" stroke="'+colors[n]+'" stroke-width="2.5" '+(n?'stroke-dasharray="5 3"':'')+' points="'+Array.from({length:49},(_,j)=>j*260/48+','+(80-78*data[k][Math.min(j,data[k].length-1)].area/max)).join(' ')+'"/>').join('')+'<path stroke="white" d="M'+t*260/48+' 0v82"/>'
 $('plot').innerHTML+=[a,b].map((v,i)=>'<circle cx="'+clamp(t*260/48,4,256)+'" cy="'+clamp(80-78*v.area/max,4,78)+'" r="3.8" stroke="#16241e" fill="'+colors[i]+'"/>').join('')
 const f=+$('roster').value?b:a
 $('crews').innerHTML=f.agents.map(([i,c,n],k)=>'<div class="crew"><b>Unit 0'+(k+1)+'</b><em>'+(!n?'Depleted':c?'Cooling down':f.targets[k]!=null?'Assigned':f.travelled[k]>=54&&+$('roster').value===1&&config.pair?'At limit':'Standby')+'</em><div class="meter" style="--stock:'+(100*n/8)+'%"></div>'+n+'/8 left · '+(f.travelled[k]/10).toFixed(1)+' km · '+loc(i)+(f.targets[k]!=null?' → '+loc(f.targets[k]):'')+'</div>').join('')
 $('end').innerHTML=keys.map((k,n)=>{const frames=data[k];return '<span style="color:'+colors[n]+'">'+names[n]+'</span><br>'+(frames.at(-1).active.length?'Active after 8 h':'Out at '+(frames.length-1)*10+' min')}).join('<br>')
 $('status').textContent='Seed '+config.seed+'　·　Ignition '+loc(config.origin)+'　·　'+(config.speed?(['E →','S ↓','W ←','N ↑'][a.wind/90]??a.wind+'°')+' '+config.speed+' km/h':'Calm')+'　·　'+(a.weather>0?'Rain':a.weather<0?'Drying':'Steady')
 if(hover!==null){const [h,v,m]=data.terrain[hover];$('status').textContent='Cell '+loc(hover)+'　·　'+h+' m　·　Fuel '+Math.round(v*100)+'%　·　Base moisture '+Math.round(m*100)+'%'+(data.cover?' · Trees '+data.cover[hover][1]+'% · Built '+data.cover[hover][4]+'%':'')}
}
async function run(){
 pause()
 const id=++request,s={origin,region:+$('region').value}
 if(forecast!==null)s.forecast=Number(forecast)
 else s.pair=+$('pair').value
 for(const k of fields)s[k]=+$(k).value
 $('status').textContent='Running matched simulations…';$('maps').setAttribute('aria-busy','true')
 try{
  const response=await ignisSimulation({method:'POST',body:JSON.stringify(s)})
  if(!response.ok)throw Error()
  const result=await response.json()
  if(id!==request)return
  if(s.pair!==undefined){
   pairs[s.pair].forEach((name,k)=>{
    names[k]=name;maps[k].previousElementSibling.textContent=name;maps[k].setAttribute('aria-label',name);$('roster').options[k].text=name
   })
   $('trade').textContent=s.pair?'Coordinated crews prioritize nearby spreading fronts. After 3 km they accept short trips only. Travel limit per unit is 5.4 km.':''
  }
  data=result;config=s;mesh=null;drawRidge();hover=null;$('present').disabled=false
  $('land').disabled=!data.cover
  if(!data.cover && $('layer').selectedIndex===4)$('layer').selectedIndex=0
  $('place').textContent=data.cover?'Doddabetta, Ooty · 1,873–2,626 m · Copernicus elevation and ESA 2021 land cover · Simulated weather and ignition':'Synthetic elevation, vegetation and weather'
  background=terrain()
  $('time').value=preset.has('origin')?48:18
  if(data.prior)$('guide').innerHTML='<p style="color:#cfadff">Purple blocks show a US daily forecast from tile '+data.tile+' on synthetic terrain. Each 1 km block shares one score. Only crew priorities change. <a href="/IGNIS/">Reset</a></p>'
  draw()
 }catch(e){
  if(id!==request)return
  if(config){
   origin=config.origin
   for(const k of [...fields,'region','pair'])if(k in config)$(k).value=config[k]
   draw()
   notice('Could not run that scenario. Previous results restored.')
  }else if(preset.has('origin')||preset.has('forecast')){
   location.replace(location.pathname)
  }else $('status').textContent='Simulation unavailable. Reload to try again.'
 }finally{if(id===request)$('maps').removeAttribute('aria-busy')}
}
// Shared orthographic camera. Elevation uses metres, XY units are 100 m cells.
let relief=true,angle=-.52,tilt=.66,zoom=1,drag=null,mesh,queued=false
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x))
function schedule(){if(!queued){queued=true;requestAnimationFrame(()=>{queued=false;draw()})}}
// Project each measured cell centre and four shared corner heights. Keep the
// nearest triangle per pixel so picking and colouring use the same surface.
let panX=0,panY=0
const W=1280,H=980
function noise(i){
 let v=Math.imul(i+113,0x9e3779b1)
 v=Math.imul(v^(v>>>16),0x45d9f3b)
 return ((v^(v>>>16))>>>0)/4294967296
}
function buildSurface(){
 const ca=Math.cos(angle),sa=Math.sin(angle),st=Math.sin(tilt),ct=Math.cos(tilt)
 const scale=Math.min(6.68,4.25/st)*zoom,vertical=+$('rise').value
 const heights=data.terrain.map(a=>a[0]),low=Math.min(...heights),high=Math.max(...heights)
 const base=(low+high)/2
 function point(x,y,z){
  const d=(x-32)*sa+(y-32)*ca,h=(z-base)*vertical/100
  return [320+panX+scale*((x-32)*ca-(y-32)*sa),224+panY+scale*(d*st-h*ct),d*ct+h*st,z,x,y]
 }
 const get=(x,y)=>heights[clamp(y,0,63)*64+clamp(x,0,63)]
 const corners=Array.from({length:4225},(_,i)=>{
  const x=i%65,y=Math.floor(i/65)
  return point(x,y,(get(x,y)+get(x-1,y)+get(x,y-1)+get(x-1,y-1))/4)
 })
 const buffer=document.createElement('canvas');buffer.width=W;buffer.height=H
 const g=buffer.getContext('2d');g.scale(2,2)
 const sky=g.createRadialGradient(320,210,10,320,240,420)
 sky.addColorStop(0,'#344f43');sky.addColorStop(1,'#0a1715')
 g.fillStyle=sky;g.fillRect(0,0,640,490)
 const floor=low-240/vertical
 g.strokeStyle='#d4ffed12';g.lineWidth=.8;g.beginPath()
 for(let j=-160;j<=220;j+=5){
  for(const [a,b] of [[point(j,-190,floor),point(j,260,floor)],[point(-190,j,floor),point(260,j,floor)]]){
   g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1])
  }
 }
 g.stroke()
 const image=g.getImageData(0,0,W,H),pixels=image.data
 const owner=new Int16Array(W*H).fill(-1),depth=new Float32Array(W*H).fill(-Infinity)
 const tex=background.getContext('2d').getImageData(0,0,640,640).data
 const terrainLayer=$('layer').selectedIndex===0
 const contours=$('isolines').checked
 function triangle(a,b,c,id,light,tree){
  const ax=2*a[0],ay=2*a[1],bx=2*b[0],by=2*b[1],cx=2*c[0],cy=2*c[1]
  const det=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
  if(Math.abs(det)<1e-7)return
  const x0=Math.max(0,Math.floor(Math.min(ax,bx,cx))),x1=Math.min(W-1,Math.ceil(Math.max(ax,bx,cx)))
  const y0=Math.max(0,Math.floor(Math.min(ay,by,cy))),y1=Math.min(H-1,Math.ceil(Math.max(ay,by,cy)))
  for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
   const u=((by-cy)*(x+.5-cx)+(cx-bx)*(y+.5-cy))/det
   const v=((cy-ay)*(x+.5-cx)+(ax-cx)*(y+.5-cy))/det,w=1-u-v
   if(Math.min(u,v,w)<-1e-7)continue
   const i=y*W+x,d=u*a[2]+v*b[2]+w*c[2]
   if(d<depth[i])continue
   depth[i]=d
   if(tree){
    treeIds[i]=id
    canopy[i]=((tree[0]*light)|0)<<16 | ((tree[1]*light)|0)<<8 | ((tree[2]*light)|0)
    continue
   }
   owner[i]=id
   const z=u*a[3]+v*b[3]+w*c[3],j=i*4
   if(id<0){
    const tint=(z-floor)*vertical/24+3*Math.sin((z-floor)*vertical*.11)
    pixels[j]=16+tint;pixels[j+1]=30+tint;pixels[j+2]=27+tint
   }else{
    const tx=clamp(Math.floor(10*(u*a[4]+v*b[4]+w*c[4])),0,639)
    const ty=clamp(Math.floor(10*(u*a[5]+v*b[5]+w*c[5])),0,639)
    const k=(ty*640+tx)*4
    const line=contours&&Math.abs(z-50*Math.round(z/50))<1.8?34:0
    for(let n=0;n<3;n++)pixels[j+n]=tex[k+n]*light+line
   }
  }
 }
 const faces=heights.map((z,i)=>{
  const x=i%64,y=i>>6,j=x+65*y,mid=point(x+.5,y+.5,z)
  const p=[corners[j],corners[j+1],corners[j+66],corners[j+65]]
  const dx=(get(x+1,y)-get(x-1,y))/200,dy=(get(x,y+1)-get(x,y-1))/200
  const shade=terrainLayer?clamp(1.22+.42*(dx+dy)/Math.hypot(1,dx,dy),.65,1.7):1
  for(let k=0;k<4;k++){
   const a=p[k],b=p[(k+1)%4]
   triangle(mid,a,b,i,shade)
   if([y===0,x===63,y===63,x===0][k]){
    const l=point(a[4],a[5],floor),r=point(b[4],b[5],floor)
    triangle(a,b,r,-1,1);triangle(r,l,a,-1,1)
   }
  }
  return {mid}
 })
 // Rasterize representative trees separately. Their crowns share the terrain
 // depth buffer, but never change the ground cell selected by the pointer.
 let canopy=null,treeIds=null
 if(terrainLayer && $('trees').checked){
  canopy=new Uint32Array(W*H)
  treeIds=new Int16Array(W*H).fill(-1)
  for(let i=0;i<4096;i++){
   const cover=data.cover?.[i]
   const density=cover?cover[1]/100:clamp((data.terrain[i][1]-.4)*1.7,0,1)
   if(!density||cover&&(cover[3]>=50||cover[4]>=40))continue
   const x=i%64,y=i>>6,j=x+65*y
   const count=Math.floor(density*1.85+noise(i+23))
   for(let k=0;k<count;k++){
    const seed=i*47+k*13+1
    const u=(k ? .68 : .28)+.29*(noise(seed)-.5),v=.16+.68*noise(seed+1)
    const cx=x+u,cy=y+v
    const z=heights[i]
    const p=[corners[j],corners[j+1],corners[j+66],corners[j+65]]
    const sx=u-.5,sy=v-.5
    const edge=Math.abs(sx)>Math.abs(sy)?(sx>0?1:3):(sy>0?2:0)
    const a=p[edge],b=p[(edge+1)%4]
    const offset=[sx,sy,-sx,-sy][edge],reach=Math.max(Math.abs(sx),Math.abs(sy))
    const foot=z+(reach-offset)*(a[3]-z)+(reach+offset)*(b[3]-z)
    const pine=noise(seed+2)>.63
    const h=(pine?1.15:.88)*(.78+.66*noise(seed+3)),r=(pine ? .24 : .31)*(.78+.36*noise(seed+4))
    const vertex=(dx,dy,dz)=>point(cx+dx,cy+dy,foot+dz*100/vertical)
    const bottom=vertex(0,0,-.06),top=vertex(0,0,h)
    if(bottom[0]<-18||bottom[0]>658||bottom[1]<-18||bottom[1]>530)continue
    const hue=noise(seed+5)
    const tint=pine?[36,78,55]:[54+hue*39,98+hue*35,51+hue*17]
    function ring(rad,lift){
     return Array.from({length:6},(_,n)=>{
      const a=n*Math.PI/3+hue
      return vertex(rad*Math.cos(a),rad*Math.sin(a),lift*h)
     })
    }
    const trunk=ring(.065,0),branch=vertex(0,0,.7*h),tip=vertex(0,0,.82*h)
    const lower=ring(r,pine ? .22 : .36),upper=ring(r*(pine ? .76 : .94),pine ? .5 : .7)
    for(let n=0;n<6;n++){
     const m=(n+1)%6
     const light=.78-.39*Math.cos((n+.5)*Math.PI/3+hue-.72)
     triangle(trunk[n],trunk[m],branch,i,.82,[100,70,42])
     triangle(lower[n],lower[m],branch,i,.47,tint)
     if(pine){
      triangle(lower[n],lower[m],tip,i,light,tint)
     }else{
      triangle(lower[n],lower[m],upper[m],i,light*.84,tint)
      triangle(lower[n],upper[m],upper[n],i,light*.87,tint)
     }
     triangle(upper[n],upper[m],top,i,light+.22,tint)
    }
   }
  }
 }
 return {canopy,treeIds,faces,scale,background,angle,tilt,zoom,vertical,owner,image,panX,panY,contours,frame:g.createImageData(W,H)}
}
function render3D(output,frames,f,t){
 if(!mesh||mesh.background!==background||mesh.angle!==angle||mesh.tilt!==tilt||mesh.zoom!==zoom||mesh.vertical!==+$('rise').value||mesh.panX!==panX||mesh.panY!==panY||mesh.contours!==$('isolines').checked)mesh=buildSurface()
 const {faces,scale,owner,image,frame}=mesh
 let scene=scenes.get(output)
 if(!scene){
  const layer=()=>{const c=document.createElement('canvas');c.width=W;c.height=H;return c}
  scene={baseLayer:layer(),hud:layer()}
  scenes.set(output,scene)
 }
 const flags=new Uint8Array(4096)
 for(const step of frames.slice(0,t+1))for(const i of step.active)flags[i]=1
 for(const i of f.risk)flags[i]=2
 for(const i of f.active)flags[i]=3
 const px=frame.data
 px.set(image.data)
 for(let j=0;j<owner.length;j++){
  const i=owner[j]
  const state=flags[i],k=4*j
  if(mesh.treeIds && mesh.treeIds[j]>=0 && !flags[mesh.treeIds[j]] && !state && i!==hover){
   const rgb=mesh.canopy[j]
   px[k]=rgb>>16;px[k+1]=(rgb>>8)&255;px[k+2]=rgb&255;continue
  }
  if(i<0)continue
  if(state===1){const l=px[k+1]*.3;px[k]=39+l;px[k+1]=26+l;px[k+2]=25+l}
  if(state===2){px[k]=255;px[k+1]=211;px[k+2]=90}
  if(state===3){px[k]=255;px[k+1]=67+(i*37+t*19)%74;px[k+2]=21}
  if(i===hover){px[k]=155+px[k]*.4;px[k+1]=155+px[k+1]*.4;px[k+2]=155+px[k+2]*.4}
 }
 scene.baseLayer.getContext('2d').putImageData(frame,0,0)
 const ctx=scene.hud.getContext('2d')
 ctx.clearRect(0,0,W,H)
 scene.scale=scale;scene.tilt=tilt;scene.wind=windVector(f.wind,angle,tilt,config.speed)
 scene.emitters=[]
 ctx.save();ctx.scale(2,2)
 function line(a,b){ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1])}
 const dir=angle+f.wind*Math.PI/180
 const vx=Math.cos(dir),vy=Math.sin(dir)*Math.sin(tilt)
 for(const i of f.active){
  const [x,y]=faces[i].mid
  if(x>=0&&x<640&&y>=0&&y<490&&owner[Math.floor(y*2)*W+Math.floor(x*2)]===i)
    scene.emitters.push([x,y,noise(i)])
 }
 ctx.fillStyle='#0a1514da';ctx.fillRect(496,18,125,38)
 ctx.fillStyle='#f2ebd3';ctx.font='bold 16px monospace'
 ctx.fillText(config.speed?config.speed+' km/h':'Calm',540,43)
 if(config.speed){
  ctx.save();ctx.translate(517,37);ctx.rotate(Math.atan2(vy,vx))
  ctx.beginPath();ctx.moveTo(12,0);ctx.lineTo(-8,-7);ctx.lineTo(-4,0);ctx.lineTo(-8,7);ctx.fill();ctx.restore()
 }
 if(hover!==null){
  const [x,y]=faces[hover].mid
  ctx.strokeStyle='white';ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(x,y,10,0,Math.PI*2);ctx.stroke()
 }
 ctx.lineWidth=2;ctx.strokeStyle='#91f4ffad'
 f.agents.forEach(([i],n)=>{
  ctx.beginPath();frames.slice(0,t+1).forEach(frame=>{const [x,y]=faces[frame.agents[n][0]].mid;ctx.lineTo(x,y)});ctx.stroke()
  if(f.targets[n]!=null){ctx.setLineDash([5,4]);ctx.beginPath();line(faces[i].mid,faces[f.targets[n]].mid);ctx.stroke();ctx.setLineDash([])}
 })
 ctx.textAlign='center';ctx.font='bold 17px Arial'
 const badges=[]
 f.agents.forEach(([i,c,left],n)=>{
  const [x,y]=faces[i].mid
  if(x<0||x>640||y<0||y>490)return
  let by=clamp(y-24,17,469)
  while(badges.some(([a,b])=>Math.hypot(x-a,by-b)<28))by+=y<140?29:-29
  badges.push([x,by])
  ctx.strokeStyle=ctx.fillStyle=left?'#82faff':'#b0bec5'
  ctx.beginPath();line([x,y],[x,by]);ctx.stroke()
  ctx.beginPath();ctx.arc(x,by,13,0,Math.PI*2);ctx.fill();ctx.strokeStyle='#0b1518';ctx.stroke()
  ctx.fillStyle='#081117';ctx.fillText(n+1,x,by+6)
 })
 ctx.save();ctx.translate(47,53);ctx.rotate(Math.atan2(Math.sin(angle),Math.cos(angle)*Math.sin(tilt)))
 ctx.fillStyle='#edf5fa';ctx.beginPath();ctx.moveTo(0,-15);ctx.lineTo(9,12);ctx.lineTo(0,7);ctx.lineTo(-9,12);ctx.fill();ctx.fillText('N',0,-21);ctx.restore()
 ctx.textAlign='left';ctx.fillStyle='#c2d3d9';ctx.font='16px monospace';ctx.fillText('6.4 × 6.4 km',19,464)
 ctx.textAlign='right';ctx.fillText('Height ×'+mesh.vertical+'   '+zoom.toFixed(2)+'× zoom',620,464)
 ctx.restore()
 paintScene(output,scene,$('motion').checked?performance.now():0)
 if(!animation&&$('motion').checked)animation=requestAnimationFrame(animateEffects)
}
// All motion is illustrative. Only simulated active cells emit particles.
const scenes=new Map()
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
$('motion').checked=!reduced.matches
for(const key of ['trees','motion','smoke'])$(key).onchange=()=>{if(key==='trees')mesh=null;schedule()}
function windVector(bearing,heading,pitch,speed){
 const a=heading+bearing*Math.PI/180
 return [Math.cos(a)*speed/20,Math.sin(a)*Math.sin(pitch)*speed/20]
}
function sprite(stops){
 const c=document.createElement('canvas');c.width=c.height=96
 const g=c.getContext('2d'),rad=g.createRadialGradient(48,48,0,48,48,48)
 stops.forEach((s,i)=>rad.addColorStop(i/(stops.length-1),s))
 g.fillStyle=rad;g.fillRect(0,0,96,96)
 return c
}
const glow=sprite(['#ff991966','#ff48012b','#ff470000'])
const plume=sprite(['#d1c8b8ef','#a69e95cc','#78736f86','#48464200'])
const soot=sprite(['#554e49ec','#544e49bb','#49464488','#3b383500'])
function paintScene(ctx,scene,now){
 const {baseLayer,hud,emitters,scale,tilt,wind}=scene
 const [wx,wy]=wind
 ctx.drawImage(baseLayer,0,0)
 ctx.save();ctx.scale(2,2)
 const up=Math.cos(tilt),sec=now*.001
 ctx.globalCompositeOperation='lighter'
 for(const [x,y,p] of emitters){
  const phase=sec*(7+3*p)+p*91
  const flicker=Math.sin(phase)+.4*Math.sin(phase*2.7)
  const h=scale*(1.05+.74*p+.27*flicker),r=scale*(1.35+.15*flicker)
  ctx.drawImage(glow,x-r,y-r,r*2,r*2)
  ctx.globalCompositeOperation='source-over'
  const dx=h*(wx*.53+.16*Math.sin(phase*1.72)),dy=h*(wy*.53-up)
  for(let k=0;k<2;k++){
   const w=scale*(k ? .22 : .45),a=k ? .55 : 1
   ctx.fillStyle=k?'#fff6b1f5':'#ff630feb'
   ctx.beginPath();ctx.moveTo(x-w,y)
   ctx.bezierCurveTo(x-w*1.4,y-h*.45,x+dx*.65-w*.3,y+dy*.5,x+dx*a,y+dy*a)
   ctx.quadraticCurveTo(x+dx*.3+w*1.4,y+dy*.38,x+w,y)
   ctx.closePath();ctx.fill()
  }
  ctx.globalCompositeOperation='lighter'
  const spark=(p*34+sec*.87)%1
  if(p>.68){
   ctx.fillStyle='rgba(255,182,63,'+(1-spark)+')'
   ctx.fillRect(x+scale*(wx*3*spark+Math.sin(phase*.4)*.38),y+scale*spark*(wy*3-up*4),1.5,1.5)
  }
 }
 ctx.globalCompositeOperation='source-over'
 if($('smoke').checked){
  const stride=Math.max(1,Math.ceil(emitters.length/46))
  for(let n=0;n<emitters.length;n+=stride){
   const [x,y,p]=emitters[n]
   for(let j=0;j<7;j++){
    const age=(sec*(.22+.075*p)+j/7+p*7)%1
    const drift=scale*age*(7+6*p)
    const lift=scale*(.65+age*(6+6*p))*up
    const spread=scale*age
    const cx=x+drift*wx+spread*(1.4*Math.sin(4*age+p*56+sec*.72)+p-.5)
    const cy=y+drift*wy-lift+spread*.85*Math.cos(sec*.6+p*34+age*5)
    const r=scale*(.55+age*(2.65+p*1.25))
    ctx.globalAlpha=(.17+.10*p)*Math.sin(Math.PI*age)**.75*(1-age*.6)
    ctx.drawImage(age<.36?soot:plume,cx-r,cy-r,2*r,2*r)
   }
  }
 }
 ctx.restore();ctx.drawImage(hud,0,0)
}
let lastPaint=0,animation=0
function animateEffects(now){
 animation=0
 if(!relief||document.hidden||!$('motion').checked)return
 let active=false
 for(const [ctx,scene] of scenes){
  if(!scene.emitters.length||ctx.canvas.parentElement.hidden)continue
  active=true
  if(now-lastPaint>=40)paintScene(ctx,scene,now)
 }
 if(now-lastPaint>=40)lastPaint=now
 if(active)animation=requestAnimationFrame(animateEffects)
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden)schedule()})
function pick(m,e){
 const rect=m.getBoundingClientRect()
 const x=640*(e.clientX-rect.left)/rect.width,y=(relief?490:640)*(e.clientY-rect.top)/rect.height
 if(!relief)return clamp(Math.floor(x/10),0,63)+64*clamp(Math.floor(y/10),0,63)
 if(!mesh)return null
 if(x<0||y<0||x>=640||y>=490)return null
 const id=mesh.owner[Math.floor(y*2)*W+Math.floor(x*2)]
 return id<0?null:id
}
for(const m of maps){
 m.onpointerdown=e=>{
  if(!data||e.button!==0||drag||!e.isPrimary)return
  drag={cell:pick(m,e),pointer:e.pointerId,pan:relief&&(panMode||e.shiftKey),px:panX,py:panY,x:e.clientX,y:e.clientY,angle,tilt,moved:false};m.setPointerCapture(e.pointerId)
 }
 m.onpointermove=e=>{
  if(!data||!e.isPrimary)return
  if(drag){
   const x=e.clientX-drag.x,y=e.clientY-drag.y
   if(Math.hypot(x,y)>4)drag.moved=true
   if(relief&&drag.moved){hover=null;if(drag.pan){
    panX=clamp(drag.px+640*x/m.clientWidth,-300*zoom,300*zoom)
    panY=clamp(drag.py+490*y/m.clientHeight,-240*zoom,240*zoom)
   }else{angle=drag.angle+x/135;tilt=clamp(drag.tilt+y/210,.32,1.42)}
   schedule()}
  }else{const i=pick(m,e);if(i!==hover){hover=i;schedule()}}
 }
 m.onpointerup=e=>{
  if(!drag||e.pointerId!==drag.pointer)return
  const start=drag;drag=null
  if(start.moved||start.pan||Math.hypot(e.clientX-start.x,e.clientY-start.y)>4)return
  const i=start.cell;if(i===null)return
  if(!data.terrain[i][1]){notice('Choose a cell with vegetation.');return}
  origin=i;run()
 }
 m.onpointercancel=m.onlostpointercapture=e=>{if(drag?.pointer===e.pointerId)drag=null}
 m.onpointerleave=()=>{hover=null;schedule()}
}
function setView(value){
 maps.forEach(m=>{m.width=value?W:640;m.height=value?H:640});relief=value;hover=null
 $('camera').hidden=!value; $('effects').hidden=!value;if(!value)scenes.clear()
 $('spatial').setAttribute('aria-pressed',String(value))
 $('flat').setAttribute('aria-pressed',String(!value))
 $('maps').classList.toggle('three',value)
 schedule()
}
$('flat').onclick=()=>setView(false)
$('spatial').onclick=()=>setView(true)
$('reset').onclick=()=>{angle=-.52;tilt=.66;zoom=1;panX=panY=0;if(panMode)$('pan').click();$('rise').value='2';schedule()}
$('plus').onclick=()=>{zoom=Math.min(3,zoom+.25);schedule()}
$('minus').onclick=()=>{zoom=Math.max(.75,zoom-.25);schedule()}
$('rise').onchange=schedule
let panMode=false
$('pan').onclick=()=>{
 panMode=!panMode
 $('pan').setAttribute('aria-pressed',String(panMode))
 $('maps').classList.toggle('panning',panMode);schedule()
}
$('isolines').onchange=schedule
function jump(t){pause();$('time').value=t;draw()}
$('rewind').onclick=()=>jump(0)
for(let h=0;h<=8;h++){
 const b=document.createElement('button')
 b.textContent=h+'h';b.onclick=()=>jump(h*6)
 $('hours').append(b)
}
let noticeTimer
function notice(text){
 clearTimeout(noticeTimer)
 $('notice').textContent=text;$('notice').hidden=false
 noticeTimer=setTimeout(()=>$('notice').hidden=true,3500)
}
setView(true)
$('layer').onchange=()=>{if(data){background=terrain();draw()}}
$('roster').onchange=draw
$('controls').onsubmit=e=>{e.preventDefault();if(snapshot[0]!==$('region').value)origin=2070;snapshot=null;$('settings').close();run()}
$('time').oninput=()=>{pause();draw()}
$('play').onclick=()=>{
 if(!data||timer)return pause()
 if(+$('time').value===48){$('time').value=0;draw()}
 document.body.classList.add('playing');$('play').textContent='Pause'
 timer=setInterval(()=>{$('time').stepUp();draw();if(+$('time').value>=48)pause()},+$('rate').value)
}
$('rate').onchange=()=>{if(timer){pause();$('play').click()}}
$('save').onclick=()=>{
 if(!data)return
 const rows=[Object.keys(config).join(',')+',policy,minute,affected_ha,active_cells,actions,travel_m,wind_toward_deg,weather_factor']
 keys.forEach((k,n)=>data[k].forEach((f,i)=>rows.push([...Object.values(config),names[n],i*10,f.area,f.active.length,f.used,f.travel*100,f.wind,f.weather].join(','))))
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([rows.join('\n')],{type:'text/csv'}));a.download='ignis-comparison.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function apply(s){
 const v={speed:20,weather:0,...s}
 if(![...fields,'origin'].every(k=>Number.isInteger(v[k]))||v.origin<0||v.origin>4095||v.seed<0||v.seed>99999||!fields.slice(1).every(k=>Array.from($(k).options).some(o=>+o.value===v[k])))throw Error()
 origin=v.origin;$('region').value=forecast===null&&v.region===1?1:0
 for(const k of fields)$(k).value=v[k]
}
if(preset.has('forecast')&&forecast===null)notice('Unknown forecast. Showing the standard simulation.')
if(preset.has('origin'))try{apply(Object.fromEntries([...preset].map(([k,v])=>[k,+v])))}catch{notice('Invalid scenario link. Default settings applied.')}
$('scenario').onchange=async e=>{
 try{
  const file=e.target.files[0];if(!file||file.size>65536)throw Error()
  const s=JSON.parse(await file.text())
  apply(s.enhanced_completion?JSON.parse(s.enhanced_completion):s);run()
 }catch{notice('Choose a valid scenario file up to 64 KB.') }finally{e.target.value=''}
}
run()

// Keep the running simulation mounted so presentation never resets a scenario.
const chapters=[
 ['Dispatch replay','How does crew strategy change the fire footprint?',null],
 ['Model Lab','How do generated scenarios enter training?', '/IGNIS/forecast.html#intelligence'],
 ['Adaption AI','How does the training mix affect prediction error?','/IGNIS/forecast.html#adaption'],
 ['Model evaluation','How do the three models compare on the same test cells?','/IGNIS/forecast.html'],
 ['Historical forecast','Where did the forecast match the next day’s observations?','/IGNIS/forecast.html#historical'],
 ['The Blackout','Where is the fire likely to spread when sensors disagree?', '/IGNIS/forecast.html#blackout'],
 ['Dispatch outcome','At eight hours, what did each strategy cost in travel and affected area?',null]
]
let slide=-1, savedTime
function showChapter(index){
 pause()
 slide=index
 const [title,question,url]=chapters[index]
 $('chapter').textContent='0'+(index+1)+ ' / '+String(chapters.length).padStart(2,'0')+'   ·   '+title.toUpperCase()
 $('question').textContent=question
 $('prevSlide').disabled=index===0
 $('nextSlide').textContent=index===chapters.length-1?'Finish':'Next →'
 $('brief').hidden=false
 document.body.classList.add('presenting')
 document.querySelector('main').hidden=!!url
 const frame=$('evidence')
 frame.hidden=!url
 if(url)frame.src=url
 else{
   $('time').value=index===0?savedTime:48
   draw()
 }
 window.scrollTo(0,0)
 $('nextSlide').focus({preventScroll:true})
}
function endShow(){
 pause()
 slide=-1
 $('brief').hidden=$('evidence').hidden=true
 $('evidence').removeAttribute('src')
 document.body.classList.remove('presenting')
 document.querySelector('main').hidden=false
 $('time').value=savedTime
 draw()
 $('present').focus()
}
$('present').onclick=()=>{savedTime=$('time').value;focusMap(null);showChapter(0)}
$('prevSlide').onclick=()=>{if(slide>0)showChapter(slide-1)}
$('nextSlide').onclick=()=>slide===chapters.length-1?endShow():showChapter(slide+1)
$('exitSlides').onclick=endShow
function slideKey(e){
 if(slide<0||e.defaultPrevented||e.altKey||e.metaKey||e.ctrlKey||e.target.closest?.('input,select,textarea,[role=radio]'))return
 if(e.key==='Escape')endShow()
 if(e.key==='ArrowRight')$('nextSlide').click()
 if(e.key==='ArrowLeft')$('prevSlide').click()
}
document.addEventListener('keydown',slideKey)
$('evidence').onload=()=>{
 const doc=$('evidence').contentDocument
 if(!doc)return
 doc.documentElement.classList.add('embedded')
 doc.addEventListener('keydown',slideKey)
 for(const frame of doc.querySelectorAll('iframe:not([hidden])')){
   frame.contentDocument?.addEventListener('keydown',slideKey)
   const links=frame.contentDocument?.getElementById('links')
   if(links)links.hidden=true
 }
 doc.defaultView.scrollTo(0,0)
}

function drawRidge(){
 const heights=data.terrain.map(v=>v[0]),lo=Math.min(...heights),hi=Math.max(...heights)
 $('survey').textContent=(data.cover?'Nilgiris   /   11.40073° N   76.73582° E':'Generated grid')+'   /   '+lo+'–'+hi+' m'
 $('ridge').innerHTML=Array.from({length:13},(_,i)=>{
   const y=2+5*i
   const line=heights.slice(y*64,y*64+64).map((h,x)=>x*10+','+(46+4*i-40*(h-lo)/Math.max(1,hi-lo))).join(' ')
   return '<polygon points="0,102 '+line+' 630,102" fill="#1d3027" stroke="#9ab99a" stroke-opacity=".55" stroke-width="1.3"/>'
 }).join('')
}
const stationKey='ignis.station'
function stationName(value){$('station').textContent=value||'Ooty Hacks ’26'}
try{stationName(localStorage.getItem(stationKey))}catch{}
$('station').onclick=()=>{
 $('callsign').value=$('station').textContent
 $('identity').returnValue=''
 $('identity').showModal()
 $('callsign').select()
}
$('identity').onclose=()=>{
 if($('identity').returnValue!=='save')return
 stationName($('callsign').value.trim())
 try{localStorage.setItem(stationKey,$('station').textContent)}catch{}
}
