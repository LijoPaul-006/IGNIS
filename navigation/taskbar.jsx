import './controls'
import {createRoot} from 'react-dom/client'
import {useLayoutEffect,useState} from 'react'
import RubberSegment from './RubberSegment'
import './taskbar.css'

const nav=document.querySelector('body.ops > nav,body.lab > nav')
const links=nav?Array.from(nav.querySelectorAll(':scope > a')):[]
const items=links.map(link=>({value:link.pathname+link.hash,label:link.textContent.trim()}))
const host=document.createElement('div')
host.className='taskbar'
if(links.length)nav.querySelector('b').after(host)
function current(){
 const path=location.pathname+location.hash
 return items.some(i=>i.value===path)?path:location.pathname===links[0].pathname?items[0].value:items[1].value
}
function Taskbar(){
 const [active,setActive]=useState(current)
 useLayoutEffect(()=>{
   nav.classList.add('segmented')
   let timer
   const sync=()=>{clearTimeout(timer);timer=null;setActive(current())}
   const select=e=>{
     setActive(e.detail)
     clearTimeout(timer)
     const target=e.detail
     if(target!==current()||target!==location.pathname+location.hash)
       timer=setTimeout(()=>{timer=null;location.assign(target)},matchMedia('(prefers-reduced-motion: reduce)').matches?0:180)
   }
   // The validation and stress pages share the Model Lab slot.
   const returnToLab=e=>{
     if(location.pathname===links[1].pathname && ['','#stress'].includes(location.hash)
         && e.target.closest('button[aria-checked=true]') && !timer)
       location.hash='intelligence'
   }
   host.addEventListener('click',returnToLab,true)
   host.addEventListener('selectroute',select)
   window.addEventListener('hashchange',sync)
   window.addEventListener('pageshow',sync)
   return ()=>{clearTimeout(timer);nav.classList.remove('segmented');host.removeEventListener('click',returnToLab,true);host.removeEventListener('selectroute',select);window.removeEventListener('hashchange',sync);window.removeEventListener('pageshow',sync)}
 },[])
 return <RubberSegment items={items} value={active} aria-label="IGNIS navigation"
  onChange={value=>host.dispatchEvent(new CustomEvent('selectroute',{detail:value}))}
  trackColor="#1c1c1e" thumbColor="#fafafa" textColor="#fafafa" activeTextColor="#18181b"
  size="md" radius={13} inset={4} equalSlots stretch={100} squash={3} speed={1} glide={75} draggable/>
}
if(links.length)createRoot(host).render(<Taskbar/>)
