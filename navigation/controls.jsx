import {createRoot} from 'react-dom/client'
import RubberSegment from './RubberSegment'
import './controls.css'

const byId=id=>document.getElementById(id)
function mount(anchor,label,items,read,write,width,key){
  const host=document.createElement('div')
  host.className='switch-group switch-'+key
  host.style.setProperty('--group-width',width+'px')
  anchor.before(host)
  const root=createRoot(host)
  let previous
  function sync(){
    const value=read()
    if(previous===value)return
    previous=value
    root.render(<RubberSegment aria-label={label} items={items} value={value}
      trackColor="#1c1c1e" thumbColor="#fafafa" textColor="#fafafa" activeTextColor="#18181b"
      radius={11} inset={3} stretch={100} squash={3} glide={75} draggable
      onChange={(next,i)=>{write(next,i);sync()}}/>)
  }
  sync()
  return sync
}
function selectGroup(id,width,labels,title){
  const select=byId(id)
  if(!select||select.disabled)return
  const label=select.closest('label')
  const name=title||select.getAttribute('aria-label')||label?.firstChild.textContent.trim()
  if(label){
    const block=document.createElement('div')
    block.className='setting-group'
    block.append(name,select)
    label.replaceWith(block)
  }
  const items=Array.from(select.options,(o,i)=>({value:o.value,label:labels?.[i]||o.text}))
  const sync=mount(select,name,items,()=>select.value,value=>{
    select.value=value
    select.dispatchEvent(new Event('change',{bubbles:true}))
  },width,id)
  select.hidden=true
  select.addEventListener('change',sync)
  if(id==='rise')byId('reset').addEventListener('click',sync)
  if(label){
    byId('edit').addEventListener('click',sync)
    byId('settings').addEventListener('close',sync)
  }
}
function buttonGroup(buttons,name,width,key){
  const items=buttons.map(el=>el.textContent.trim())
  const sync=mount(buttons[0],name,items,()=>items[buttons.findIndex(el=>el.getAttribute('aria-pressed')==='true')],(_,i)=>buttons[i].click(),width,key)
  const observer=new MutationObserver(sync)
  for(const button of buttons){
    button.hidden=true
    observer.observe(button,{attributes:true,attributeFilter:['aria-pressed']})
  }
}
if(byId('flat')){
  buttonGroup([byId('flat'),byId('spatial')],'Map perspective',174,'view')
  selectGroup('rise',144,['1×','2×','3×'])
  selectGroup('rate',132)
  for(const key of ['wind','speed','shift','weather','units'])selectGroup(key,400)
}
if(byId('model')){
  selectGroup('model',416)
  selectGroup('errors',284)
}
if(byId('split')){
  selectGroup('split',224)
  selectGroup('arm',218)
}
if(byId('steps')){
  selectGroup('scenario',190)
  selectGroup('now',204,['Active fire','Affected'])
  selectGroup('later',212,['New 60 min','New 30 min'])
  const steps=byId('steps')
  const buttons=Array.from(steps.children)
  const holder=document.createElement('div')
  steps.before(holder)
  holder.append(steps)
  // Keep the original checkpoint container intact for the replay loop.
  const sync=mount(steps,'Simulation checkpoint',buttons.map(b=>b.textContent),()=>buttons.find(b=>b.getAttribute('aria-pressed')==='true')?.textContent,(_,i)=>buttons[i].click(),290,'steps')
  steps.hidden=true
  new MutationObserver(sync).observe(steps,{subtree:true,attributes:true,attributeFilter:['aria-pressed']})
}
const tabs=document.querySelector('#lab .tabs')
if(tabs){
  const routes=Array.from(tabs.querySelectorAll('a'))
  const active=()=>routes.find(link=>link.hash===location.hash)||routes[0]
  const sync=mount(tabs,'Research section',routes.map(link=>link.textContent),()=>active().textContent,(_,i)=>{
    if(routes[i].hash)location.hash=routes[i].hash
    else {history.pushState(null,'',routes[i].pathname);window.dispatchEvent(new Event('hashchange'))}
  },378,'research')
  tabs.hidden=true
  window.addEventListener('hashchange',sync)
}
