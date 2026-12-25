// @ts-expect-error Shared with the headless game tests.
import {crossing,horizon as ridgeLine} from './game.mjs'

const city=Array.from({length:36},(_,i)=>({
  x:i/35,w:.021+((i*71)%19)/1000,h:.046+((i*37)%15)/105,t:(i*5)%3,
}))
const ns='http://www.w3.org/2000/svg'
type Point=[number,number]

export function track(board:HTMLElement){
  const node=<K extends keyof SVGElementTagNameMap>(name:K,attrs:Record<string,string|number>={})=>{
    const item=board.ownerDocument.createElementNS(ns,name)
    for(const [key,value] of Object.entries(attrs))item.setAttribute(key,String(value))
    return item
  }
  const root=node('svg',{class:'sprint-track','aria-hidden':'true',focusable:'false'})
  const sky=node('linearGradient',{id:'sprint-sky',x1:'0%',y1:'0%',x2:'0%',y2:'100%'})
  ;[['0%','#122547'],['52%','#463461'],['100%','#1a2440']].forEach(([offset,color])=>sky.append(node('stop',{offset,'stop-color':color})))
  const defs=node('defs');defs.append(sky)
  const horizon=node('g'), roads=node('g'), moving=node('g'), markings=node('g'), gates=node('g'), robot=node('g')
  root.append(defs,horizon,roads,moving,markings,gates,robot);board.prepend(root)
  let w=0,h=0
  const view=(lane:number,z:number)=>{
    const depth=.13+z*.87
    return {x:w*(.5+(lane-1)*(.084+.237*depth)),y:h*(ridgeLine+(1-ridgeLine)*z)}
  }
  const path=(layer:SVGGElement,c:string,stroke='none',width=1)=>{
    const item=node('path',{fill:c,stroke,'stroke-width':width,'stroke-linejoin':'round','stroke-linecap':'round'})
    layer.append(item);return item
  }
  const plot=(item:SVGPathElement,p:Point[],close=false)=>item.setAttribute('d',p.map(([x,y],i)=>(i?'L':'M')+x.toFixed(2)+','+y.toFixed(2)).join(' ')+(close?' Z':''))
  const lanePaths=Array.from({length:3},()=>path(roads,'#192d46'))
  const steps=Array.from({length:8},(_,i)=>path(moving,'none',i%2===0?'#536a91':'#475b82',1.1))
  const gateColors=['#8ce5cd','#f6cc8e','#c8aeff']
  const arches=gateColors.map(c=>{
    const arch=path(gates,'none',c,2.4)
    arch.setAttribute('class','sprint-arch')
    return arch
  })
  robot.setAttribute('class','sprint-robot')
  const tail=path(robot,'#a1ffe295')
  robot.append(node('ellipse',{cx:0,cy:'.32',rx:'.92',ry:'.28',fill:'#07132f'}),
    node('rect',{x:'-.87',y:'-.57',width:'1.74',height:'.86',rx:'.36',fill:'#ffce79'}),
    node('rect',{x:'-.69',y:'-.43',width:'1.38',height:'.53',rx:'.16',fill:'#152d4b'}),
    ...[-.33,.33].map(x=>node('rect',{x:x-.085,y:'-.29',width:'.17',height:'.24',rx:'.05',fill:'#aeffed'})))
  function resize(){
    w=board.clientWidth;h=board.clientHeight
    if(!w||!h)return
    root.setAttribute('viewBox','0 0 '+w+' '+h)
    horizon.replaceChildren(node('rect',{width:w,height:h,fill:'url(#sprint-sky)'}),
      node('circle',{cx:w*.752,cy:h*.14,r:Math.min(h*.127,w*.107),fill:'#79619e'}))
    for(let i=0;i<25;i++){
      const x=((i*113+41)%997)/997*w, y=(.016+((i*43+7)%31)*.0063)*h
      horizon.append(node('rect',{x,y,width:i%4===0?2:1,height:1,fill:i%3===0?'#acdfed':'#8b9bc2'}))
    }
    for(const p of city){
      const x=(p.x-.012)*w,bw=p.w*w,bh=p.h*h*.77,y=h*(ridgeLine+.023)-bh
      horizon.append(node('rect',{x,y,width:bw,height:bh,fill:['#15223a','#1e2b48','#2c4063'][p.t]}))
      for(let yy=y+5;yy<y+bh-3;yy+=7){
        horizon.append(node('rect',{x:x+bw*.2,y:yy,width:Math.max(1,bw*.12),height:1.3,fill:'#8194b5'}))
        if(bw>9)horizon.append(node('rect',{x:x+bw*.65,y:yy,width:1.5,height:1.3,fill:'#8194b5'}))
      }
    }
    const left=view(-.5,0),right=view(2.5,0)
    plot(path(horizon,'#172942'),[[0,h],[left.x,left.y],[right.x,right.y],[w,h]],true)
    for(let i=0;i<3;i++){
      const a=view(i-.49,0),b=view(i+.49,0),c=view(i+.49,1),e=view(i-.49,1)
      plot(lanePaths[i],[[a.x,a.y],[b.x,b.y],[c.x,c.y],[e.x,e.y]],true)
    }
    markings.replaceChildren()
    const finishLeft=view(-.5,crossing),finishRight=view(2.5,crossing)
    const timingLine=path(markings,'none','#bed669',2)
    timingLine.setAttribute('class','sprint-crossing')
    timingLine.setAttribute('stroke-dasharray','8 5')
    plot(timingLine,[[finishLeft.x,finishLeft.y],[finishRight.x,finishRight.y]])
    for(let i=0;i<4;i++){
      const a=view(i-.5,0),b=view(i-.5,1)
      plot(path(markings,'none',i===0||i===3?'#87d7e4':'#7c96bb',i===0||i===3?2.4:1.4),[[a.x,a.y],[b.x,b.y]])
    }
    for(let i=0;i<3;i++){
      const a=view(i,.17),b=view(i,.94)
      const dash=path(markings,'none','#6986a8')
      dash.setAttribute('stroke-dasharray','4 9')
      plot(dash,[[a.x,a.y],[b.x,b.y]])
    }
  }
  function draw(d:number,z:number,lane:number,visible:boolean,picked:boolean,reduced:boolean){
    if(!w||!h)return
    const chosen=Math.round(lane)
    for(let i=0;i<3;i++)lanePaths[i].setAttribute('fill',i===chosen&&picked?'#2b535f':i===1?'#273958':'#1e3251')
    moving.setAttribute('visibility',reduced?'hidden':'visible')
    if(!reduced)steps.forEach((step,i)=>{
      const v=((i/8+(d/570))%1)**2.4
      const a=view(-.51,v),b=view(2.51,v)
      plot(step,[[a.x,a.y],[b.x,b.y]])
    })
    gates.setAttribute('visibility',visible?'visible':'hidden')
    if(visible)arches.forEach((arch,i)=>{
      const p=view(i,z),span=w*(.043+.088*z),tall=h*(.06+.158*z)
      arch.setAttribute('stroke',picked&&i===chosen?'#b6ffed':gateColors[i])
      arch.setAttribute('stroke-width',String(2+z*3))
      plot(arch,[[p.x-span,p.y],[p.x-span,p.y-tall],[p.x+span,p.y-tall],[p.x+span,p.y]])
    })
    const p=view(lane,crossing),size=Math.min(w*.071,h*.14)
    robot.setAttribute('transform','translate('+p.x+','+p.y+') scale('+size+')')
    tail.setAttribute('visibility',reduced?'hidden':'visible')
    if(!reduced)plot(tail,[[-.45,0],[-.22,.46+.20*Math.sin(d*.04)],[.18,.71],[.49,0]],true)
  }
  return {resize,draw,view,dimension:()=>({w,h})}
}
