import {CONTACT_MS,contactPose,impactKind,type ImpactKind} from './impact'
// Original, asset-free perspective models: painter-sorted faces projected from
// three-dimensional coordinates. Canvas 2D is the portable drawing surface.
type P=[number,number,number]
type Shape={vertices:P[]; color:string}
type SceneState={phase:string; boss:boolean; approach:number; hitMs:number; correct:boolean; combo:number; shields:number}
export function createTrailScene(canvas:HTMLCanvasElement){
  const c=canvas.getContext('2d')
  if(!c)return (_s:SceneState,_t:number,_reduced:boolean)=>{}
  let W=0,H=0,scale=0, polys:Shape[]=[]
  const TAU=Math.PI*2
  const column=(x:number,y:number,z:number,wide:number,high:number,deep:number,colors:readonly string[],slant=0)=>{
    const a=x-wide/2,b=x+wide/2,l=z-deep/2,r=z+deep/2,t=y+high
    const v:P[]=[[a,y,l],[b,y,l],[b,y,r],[a,y,r],[a+slant,t,l],[b+slant,t,l],[b+slant,t,r],[a+slant,t,r]]
    for(const [i,face] of [[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7]].entries())
      polys.push({vertices:face.map(k=>v[k]),color:colors[i%colors.length]})
  }
  const spike=(x:number,y:number,z:number,wide:number,high:number,depth:number,colors:readonly string[],tilt=0)=>{
    const v:P[]=[[x-wide/2,y,z-depth/2],[x+wide/2,y,z-depth/2],[x+wide/2,y,z+depth/2],[x-wide/2,y,z+depth/2],[x+tilt,y+high,z]]
    for(let i=0;i<4;i++)polys.push({vertices:[v[i],v[(i+1)%4],v[4]],color:colors[i%colors.length]})
  }
  const stone=['#576888','#404f6e','#465773','#586787','#73849f']
  const dark=['#425372','#344662','#2c3e61','#263d56','#587a92']
  const leaf=['#4a9c98','#387d84','#315d76','#518e97','#70b8a9']
  const crystal=['#ad88ee','#8152b6','#654094','#9872d1','#d6b4ff']
  const skin=['#ffd7a9','#e6ae8d','#d7a192','#b67f73','#ffe2bc']
  const armor=['#90dbd8','#63b7bd','#447b9b','#669daf','#b0eae2']
  const bronze=['#f5c784','#c18a63','#9b655f','#af7c64','#ffe3a0']
  let at=0
  function view(pt:P){
    const [x,y,z]=pt, adjustedX=x*.982-z*.19
    const depth=(z*.982+x*.19)*.92-y*.39+10.8
    const up=(z*.982+x*.19)*.39+y*.92
    return {x:W*.49+adjustedX*scale/depth,y:H*.71-up*scale/depth,depth}
  }
  function paint(points:P[], color:string|CanvasGradient){
    c!.beginPath()
    points.forEach((p,i)=>{const s=view(p);if(i)c!.lineTo(s.x,s.y);else c!.moveTo(s.x,s.y)})
    c!.closePath();c!.fillStyle=color;c!.fill()
  }
  function oval(x:number,z:number,size:number,color:string){
    const points=Array.from({length:12},(_,i):P=>[x+Math.cos(i*TAU/12)*size,.025,z+Math.sin(i*TAU/12)*size*.58])
    paint(points,color)
  }
  function backdrop(boss:boolean,t:number){
    const sky=c!.createLinearGradient(0,0,0,H*.75)
    sky.addColorStop(0,boss?'#232648':'#162846');sky.addColorStop(.68,boss?'#8a6687':'#596d98');sky.addColorStop(1,'#a3a2a8')
    c!.fillStyle=sky;c!.fillRect(0,0,W,H)
    const glow=c!.createRadialGradient(W*.76,H*.20,0,W*.76,H*.20,H*.24)
    glow.addColorStop(0,'#ffe8a9a0');glow.addColorStop(1,'#ffe8a900');c!.fillStyle=glow;c!.fillRect(0,0,W,H*.55)
    c!.fillStyle='#fff1bf';c!.beginPath();c!.arc(W*.76,H*.20,H*.083,0,TAU);c!.fill()
    for(let band=0;band<3;band++){
      c!.beginPath();c!.moveTo(0,H*.65)
      const stride=W/12
      for(let i=-1;i<=13;i++){
        const x=i*stride-(t*(band+1)*4)%stride
        const y=H*(.24+band*.115+((Math.sin(i*2.37+band)*.07)+.087))
        c!.lineTo(x,y);c!.lineTo(x+stride*.30,y+H*(.028+band*.018))
      }
      c!.lineTo(W,H*.74);c!.lineTo(0,H*.74);c!.closePath()
      c!.fillStyle=['#4e5479','#535d83','#4a647e'][band];c!.fill()
    }
  }
  function hero(x:number,t:number,s:SceneState,reduced:boolean){
    const swinging=!reduced&&s.hitMs>=0&&s.correct, run=reduced?0:swinging?0:Math.sin(t*13)
    const reach=swinging?contactPose(s.hitMs,true).reach:0, bob=Math.abs(run)*.055+reach*.13
    const z=.1, scarf=.23+(reduced?0:Math.cos(t*10)*.08)
    oval(x,z,.46,'#1c35446b')
    for(let i=0;i<2;i++){
      column(x-.2+i*.38+run*(i?-.15:.15),.04+(i?Math.max(0,-run):Math.max(0,run))*.08,z+.11*(i?-1:1),.26,.42,.28,dark)
      column(x-.14+i*.38+run*(i?-.16:.16),.035,z+.11*(i?-1:1),.29,.13,.33,bronze)
    }
    column(x,.38+bob,z,.65,.59,.42,armor,reach*.14)
    column(x,.35+bob,z-.01,.65,.11,.44,dark)
    column(x+.09,.96+bob,z,.53,.49,.43,skin)
    column(x+.018,1.29+bob,z,.58,.25,.49,bronze,.04)
    column(x+.13,1.115+bob,z-.233,.45,.13,.06,dark)
    column(x+.221,1.14+bob,z-.270,.061,.065,.016,['#fbf6bb'])
    column(x+.37,.51+bob,z-.08,.26,.35,.26,dark,.07)
    column(x+.48,.63+bob,z-.17,.21,.18,.23,skin)
    // Rotate the actual grip, guard and blade as one rigid shape. The blade,
    // not a screen overlay, passes through the rune at the impact frame.
    const pivotX=x+.49,pivotY=.74+bob, sign=s.combo%2?1:-1
    const wind=swinging?Math.min(1,s.hitMs/21):0
    const cut=swinging?Math.max(0,Math.min(1,(s.hitMs-21)/(CONTACT_MS+21))):0
    const settle=swinging?Math.max(0,1-Math.max(0,s.hitMs-124)/177):0
    const ang=.20+sign*(wind*.74-cut*1.38)*settle, cs=Math.cos(ang),sn=Math.sin(ang)
    function blade(points:number[][],color:string){
      polys.push({vertices:points.map(([u,v]):P=>[pivotX+u*cs-v*sn,pivotY+u*sn+v*cs,z-.24]),color})
    }
    blade([[-.05,-.055],[.31,-.055],[.31,.055],[-.05,.055]],'#a98263')
    blade([[.26,-.14],[.37,-.13],[.36,.15],[.28,.17]],'#ffdb9b')
    blade([[.35,-.059],[.98,-.041],[1.16,.02],[.95,.078],[.35,.075]],'#efdaa4')
    blade([[.36,.021],[1.16,.02],[.95,.078],[.35,.075]],'#fffae6')
    polys.push({vertices:[[x-.14,.94+bob,z-.25],[x-.63,.97+scarf+bob,z-.20],[x-.80,.91+scarf+bob,z-.17],[x-.38,.83+bob,z-.24]],color:'#ed8b82'})
  }
  function monster(x:number,s:SceneState,t:number,reduced:boolean){
    const contact=s.hitMs>=0?contactPose(s.hitMs,s.correct):undefined
    const defeated=!reduced && s.correct && (!s.boss || s.shields===0) && contact && contact.age>=0
    const z=.16, size=s.boss?1.72:1
    const fade=defeated?Math.min(1,contact.age/228):0
    const fall=1-.73*fade
    const jump=(reduced?0:Math.sin(t*7)*.075)+(defeated?.25*Math.sin(fade*Math.PI):0)
    const x1=x+(defeated?fade*.48:0),y=.09+Math.max(0,jump)
    const shade=s.boss?dark:crystal
    oval(x1,z,.55*size,'#20293e75')
    column(x1,y,z,.95*size*fall,.68*size*fall,.76*size*fall,shade,.11)
    if(!defeated){
      spike(x1-.31*size,y+.58*size,z,.42*size,.34*size,.48*size,s.boss?bronze:crystal,-.17)
      spike(x1+.29*size,y+.58*size,z,.40*size,.41*size,.48*size,s.boss?bronze:crystal,.2)
      for(const eye of [-.23,.07])column(x1+eye*size,y+.34*size,z-.39*size,.13*size,.14*size,.07*size,['#ffe5a8'])

    }
  }
  function shieldAt(x:number,pips:number){
    if(!pips)return
    const p=view([x,.9,-.38]),rx=scale/14*.92,ry=rx*1.25
    c!.save();c!.translate(p.x,p.y);c!.rotate(-.11)
    c!.lineWidth=Math.max(2,rx*.052);c!.lineCap='round'
    for(let i=0;i<3;i++){
      const a=-Math.PI/2+i*TAU/3
      c!.beginPath();c!.ellipse(0,0,rx,ry,0,a+.075,a+TAU/3-.075)
      c!.strokeStyle=i<pips?'#9bf4eb':'#366575';c!.stroke()
    }
    c!.restore()
  }
  function cutMark(x:number,y:number,r:number,alpha:number,chain:number){
    c!.save();c!.translate(x,y);c!.scale(r,r*(chain%2?-1:1));c!.globalAlpha=alpha
    c!.fillStyle='#f5a749'
    c!.beginPath();c!.moveTo(-1.23,.37);c!.quadraticCurveTo(-.02,.15,.83,-.75)
    c!.quadraticCurveTo(.47,-.01,-.13,.19);c!.lineTo(-.03,.24);c!.closePath();c!.fill()
    c!.fillStyle='#fff3c7'
    c!.beginPath();c!.moveTo(-.94,.30);c!.quadraticCurveTo(-.05,.11,.78,-.68)
    c!.quadraticCurveTo(.14,.02,-.50,.25);c!.closePath();c!.fill()
    c!.restore()
  }
  function burst(kind:ImpactKind,x:number,y:number,r:number,age:number,reduced:boolean){
    if(age<0)return
    const hurt=kind==='hurt',hard=kind==='shield'||kind==='finish',end=kind==='finish'?265:hard?215:hurt?185:150
    const t=Math.min(1,age/end)
    if(t>=1)return
    const color=hurt?'#ffa094':hard?'#a2fff1':'#ffd678',core=hurt?'#ffd8b9':hard?'#deffff':'#fff6ce'
    c!.save();c!.translate(x,y);c!.scale(r,r)
    const pulse=reduced?.48:Math.max(.14,.94-t*.85)
    c!.globalAlpha=(1-t)*(reduced?.76:.98);c!.fillStyle=core
    // One local, asymmetric impact star, never a full-screen flash.
    c!.beginPath()
    for(let i=0;i<10;i++){
      const a=i*Math.PI/5-.55,rad=(i%2?.10:.54+(i%3)*.11)*pulse
      const px=Math.cos(a)*rad,py=Math.sin(a)*rad
      if(i)c!.lineTo(px,py);else c!.moveTo(px,py)
    };c!.closePath();c!.fill()
    if(!reduced){
      const count=kind==='finish'?15:hard?10:hurt?6:8
      for(let i=0;i<count;i++){
        const a=i*2.399+.17;const v=.58+(i%4)*.22
        const d=.11+(1-(1-t)*(1-t))*(hard?1.21:.91)*v
        const px=Math.cos(a)*d,py=Math.sin(a)*d*.71+t*t*.34
        c!.save();c!.translate(px,py);c!.rotate(a+(hard?t*2.6:0))
        c!.fillStyle=i%3?color:core;c!.beginPath()
        const w=(hard?.20:.25)*(1-t*.54),h=(hard?.075:.032)*(1-t*.4)
        c!.moveTo(w*.6,0);c!.lineTo(-w,h);c!.lineTo(-w*.52,-h);c!.closePath();c!.fill();c!.restore()
      }
      if(hard){c!.globalAlpha=(1-t)*.69;c!.strokeStyle=color;c!.lineWidth=.04*(1-t*.5)
        c!.beginPath();c!.ellipse(0,0,.20+t*1.1,.14+t*.73,-.2,-2.8,2.15);c!.stroke()}
    }
    c!.restore()
  }
  return (s:SceneState,t:number,reduced:boolean)=>{
    const cssW=canvas.clientWidth,cssH=canvas.clientHeight
    if(cssW<=0||cssH<=0)return
    const ratio=Math.min(devicePixelRatio||1,1.65)
    if(canvas.width!==Math.round(cssW*ratio)||canvas.height!==Math.round(cssH*ratio)){
      canvas.width=Math.round(cssW*ratio);canvas.height=Math.round(cssH*ratio)
    }
    W=cssW;H=cssH;scale=Math.min(W*1.48,H*2.14); at=reduced?0:t; polys=[]
    c.setTransform(ratio,0,0,ratio,0,0)
    const approach=Math.min(1,Math.max(0,s.approach))
    backdrop(s.boss,at)
    const ground=c.createLinearGradient(0,H*.33,0,H)
    ground.addColorStop(0,s.boss?'#614d73':'#4e7890');ground.addColorStop(1,s.boss?'#273751':'#294959')
    c.fillStyle=ground;c.fillRect(0,H*.62,W,H*.38)
    paint([[-26,0,-4],[26,0,-4],[33,0,13.5],[-33,0,20.5]],ground)
    for(let i=0;i<32;i++){
      const z=i%3===0 ? -1.32-(i%5)*.29 : 1.82+(i%9)*.34
      const x=(i%16)*1.34-9.8-(at*.47)%1.34+(i%5)*.11
      if(i%3===0)paint([[x,.02,z],[x+.14,.02,z],[x+.21,.02,z+.13],[x+.08,.02,z+.18]],'#315565')
      else paint([[x,.02,z],[x+.33,.02,z],[x+.45,.02,z+.14],[x+.04,.02,z+.21]],i%4?'#4a7187':'#62939b')
    }
    paint([[-45,.008,-1.15],[45,.008,-1.15],[45,.008,1.5],[-45,.008,1.5]],'#a17d76')
    for(let d=-7;d<12;d++){
      const x=d*1.14-(at*(s.phase==='fight'?1.7:.48))%1.14
      paint([[x,.015,-1.06],[x+.46,.015,-1.06],[x+.02,.015,1.42],[x-.42,.015,1.42]],d%2?'#b4897b':'#a57c72')
    }
    for(let i=0;i<11;i++){
      const x=i*1.69-8.4-(at*.46)%1.69, z=3.2+((i*13)%5)*.54,w=.42+((i*11)%5)*.12
      column(x,0,z,.18,.70,.18,stone)
      spike(x,.47,z,w*1.8,.95,w*1.8,leaf)
      spike(x,.87,z,w*1.45,.98,w*1.45,leaf,.10)
      if(i%2===0)spike(x+.47,.03,z+1.5,.28,.39,.33,crystal,-.07)
    }
    for(let j=0;j<6;j++){
      const x=j*2.09-5.8-(at*.63)%2.09, z=1.82+(j%2)*.38
      spike(x,.03,z,.26,.29,.38,leaf,-.08)
      spike(x+.15,.03,z+.19,.29,.38,.42,leaf,.12)
      if(j%2===0)spike(x-.09,.05,z-.02,.17,.23,.22,['#ebbd85','#b37f81','#895e7b','#e2a68b'])
    }
    for(let i=0;i<7;i++){
      const x=1.78*i-5.4-(at*.75)%1.78
      column(x,.015,-2.14+(i%2)*.32,.23,.16+(i%3)*.13,.28,stone)
      if(i%3===0)spike(x-.41,.06,-2.17,.28,.54,.37,crystal,.09)
    }
    const active=s.hitMs>=0, targetX=3.12-approach*3.25, home=-2.22
    const pose=contactPose(Math.max(0,s.hitMs),s.correct)
    const reach=active&&!reduced?pose.reach:0,knock=active&&!reduced?pose.recoil:0
    // Fast answers happen before the monster walks into range. Close the actual
    // projected distance so the sword can't "hit" empty air on a quick tap.
    const gap=Math.max(0,targetX-home-(s.boss?1.68:1.50))
    const hx=s.correct?home+gap*reach*.76:home-.30*knock
    const ex=s.correct?targetX-gap*reach*.24+knock*.23:targetX-(targetX-home-.86)*reach
    hero(hx,at,s,reduced)
    monster(ex,s,at,reduced)
    polys.sort((a,b)=>depth(b)-depth(a))
    function depth(item:Shape){return item.vertices.reduce((sum,pt)=>sum+view(pt).depth,0)/item.vertices.length}
    for(const face of polys)paint(face.vertices,face.color)
    if(s.boss)shieldAt(ex,s.shields+Number(active&&s.correct&&pose.age<0))
    if(active){
      const kind=impactKind(s.correct,s.boss,s.shields),p=view([s.correct?ex-(s.boss?.60:.40):hx+.20,s.correct&&s.boss?1.02:.78,-.28])
      const radius=Math.min(H*.20,W*.17,78)
      if(s.correct&&!reduced&&s.hitMs<204){
        const slash=Math.min(1,s.hitMs/56),opacity=Math.max(0,1-Math.max(0,pose.age)/135)
        cutMark(p.x,p.y,radius*(.52+.72*slash),opacity,s.combo)
      }
      burst(kind,p.x,p.y,radius,pose.age,reduced)
    }
  }
}
