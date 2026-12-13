/* EP08 shared canvas kit — local only, deterministic, 1080x1920 @60fps */
window.SC=(function(){
  "use strict";
  const W=1080,H=1920;
  const cv=document.getElementById('cv');
  const ctx=cv.getContext('2d');
  const QS=new URLSearchParams(location.search);
  const PAGE_LEN=Math.max(1.2, Number(QS.get('len'))||10);
  const C={bg:'#080C13',amber:'#E8B04B',amberHi:'#FFD98A',red:'#E23B3B',redHi:'#FF6B6B',
           cyan:'#4FD1E8',cyanHi:'#A8F0FF',white:'#F4EDE2',dim:'#5B6B7C',green:'#3DDC97',
           sand:'#191408',ink:'#16222E'};
  const FONT='"Microsoft YaHei","PingFang SC",sans-serif';
  const MONO='"Cascadia Mono","Consolas","Microsoft YaHei",monospace';
  const clamp01=v=>Math.max(0,Math.min(1,v));
  const easeOut=v=>{v=clamp01(v);return 1-Math.pow(1-v,3);};
  const easeInOut=v=>{v=clamp01(v);return v<0.5?2*v*v:1-Math.pow(-2*v+2,2)/2;};
  const lerp=(a,b,t)=>a+(b-a)*t;
  const seed=i=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x);};
  const fmt=v=>{
    const n=Math.round(v);
    return String(n).replace(/\B(?=(\d{3})+(?!\d))/g,',');
  };
  function rr(x,y,w,h,r){
    r=Math.min(r,Math.abs(w)/2,Math.abs(h)/2);
    ctx.beginPath();ctx.moveTo(x+r,y);
    ctx.arcTo(x+w,y,x+w,y+h,r);ctx.arcTo(x+w,y+h,x,y+h,r);
    ctx.arcTo(x,y+h,x,y,r);ctx.arcTo(x,y,x+w,y,r);ctx.closePath();
  }
  function txt(s,x,y,o){
    o=o||{};
    const size=o.size||40,color=o.color||C.white,font=o.font||FONT,align=o.align||'left',
          baseline=o.baseline||'middle',weight=o.weight||'400',alpha=(o.alpha==null?1:o.alpha),
          glow=o.glow||0,glowColor=o.glowColor||color,ls=o.ls||0;
    ctx.save();ctx.globalAlpha*=alpha;
    ctx.font=weight+' '+size+'px '+font;
    ctx.fillStyle=color;ctx.textAlign=align;ctx.textBaseline=baseline;
    ctx.letterSpacing=(ls||0)+'px';
    if(glow>0){ctx.shadowColor=glowColor;ctx.shadowBlur=glow;}
    ctx.fillText(s,x,y);ctx.restore();
  }
  function line(x1,y1,x2,y2,color,w,alpha,dash){
    ctx.save();ctx.globalAlpha*=(alpha==null?1:alpha);
    ctx.strokeStyle=color;ctx.lineWidth=(w==null?2:w);
    if(dash)ctx.setLineDash(dash);
    ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();ctx.restore();
  }
  function arrow(x1,y1,x2,y2,color,w,alpha,head){
    w=w||4;alpha=(alpha==null?1:alpha);head=head||16;
    ctx.save();ctx.globalAlpha*=alpha;ctx.strokeStyle=color;ctx.fillStyle=color;
    ctx.lineWidth=w;ctx.lineCap='round';
    ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();
    const a=Math.atan2(y2-y1,x2-x1);
    ctx.beginPath();ctx.moveTo(x2,y2);
    ctx.lineTo(x2-head*Math.cos(a-0.42),y2-head*Math.sin(a-0.42));
    ctx.lineTo(x2-head*Math.cos(a+0.42),y2-head*Math.sin(a+0.42));
    ctx.closePath();ctx.fill();ctx.restore();
  }
  function tag(s,x,y,o){
    o=o||{};const color=o.color||C.amber,size=o.size||22,padX=(o.padX==null?12:o.padX),padY=(o.padY==null?8:o.padY),
          align=o.align||'left',alpha=(o.alpha==null?1:o.alpha),bg=o.bg||'rgba(8,12,19,0.86)';
    ctx.save();ctx.globalAlpha*=alpha;
    ctx.font='600 '+size+'px '+MONO;
    const w=ctx.measureText(s).width,bw=w+padX*2,bh=size+padY*2;
    let bx=x;if(align==='center')bx=x-bw/2;if(align==='right')bx=x-bw;
    const by=y-bh/2;
    ctx.fillStyle=bg;rr(bx,by,bw,bh,6);ctx.fill();
    ctx.strokeStyle=color;ctx.lineWidth=1.5;ctx.stroke();
    ctx.fillStyle=color;ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.fillText(s,bx+bw/2,y+1);ctx.restore();
    return {x:bx,y:by,w:bw,h:bh};
  }
  function panel(x,y,w,h,o){
    o=o||{};const color=o.color||'rgba(232,176,75,0.35)',fill=o.fill||'rgba(8,12,19,0.72)';
    ctx.save();ctx.globalAlpha*=(o.alpha==null?1:o.alpha);
    ctx.fillStyle=fill;rr(x,y,w,h,12);ctx.fill();
    ctx.strokeStyle=color;ctx.lineWidth=1.5;ctx.stroke();
    ctx.restore();
  }
  function grid(){
    ctx.save();ctx.strokeStyle='rgba(70,110,140,0.09)';ctx.lineWidth=1;
    for(let x=60;x<W;x+=60){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke();}
    for(let y=60;y<H;y+=60){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke();}
    ctx.strokeStyle='rgba(70,110,140,0.17)';ctx.lineWidth=1.5;
    for(let x=60;x<W;x+=300){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke();}
    for(let y=60;y<H;y+=300){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke();}
    ctx.restore();
  }
  function bg(){
    const g=ctx.createLinearGradient(0,0,0,H);
    g.addColorStop(0,'#0A111B');g.addColorStop(0.55,'#080C13');g.addColorStop(1,'#05080D');
    ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
    grid();
    const vg=ctx.createRadialGradient(W/2,H*0.44,H*0.16,W/2,H*0.5,H*0.8);
    vg.addColorStop(0,'rgba(0,0,0,0)');vg.addColorStop(1,'rgba(0,0,0,0.6)');
    ctx.fillStyle=vg;ctx.fillRect(0,0,W,H);
  }
  function hud(left,right,sub){
    txt(left,72,250,{size:22,color:C.amber,font:MONO,weight:'600',ls:1.5});
    txt(right,W-72,250,{size:22,color:C.dim,font:MONO,align:'right',ls:1});
    line(72,292,W-72,292,'rgba(232,176,75,0.28)',1);
    if(sub)txt(sub,72,318,{size:15,color:'rgba(91,107,124,0.9)',font:MONO,ls:1});
  }
  function footer(label){
    line(72,1770,W-72,1770,'rgba(70,110,140,0.25)',1);
    txt(label||'DOMINO / 08',72,1800,{size:15,color:'rgba(91,107,124,0.55)',font:MONO,ls:2});
    txt('RENDER 60FPS',W-72,1800,{size:15,color:'rgba(91,107,124,0.55)',font:MONO,align:'right',ls:2});
  }
  function ship(cx,cy,len,wid,rot,o){
    o=o||{};const body=o.body||C.ink,stroke=o.stroke||C.amber,glow=(o.glow==null?18:o.glow),alpha=(o.alpha==null?1:o.alpha);
    ctx.save();ctx.globalAlpha*=alpha;ctx.translate(cx,cy);ctx.rotate(rot);
    if(glow>0){ctx.shadowColor=stroke;ctx.shadowBlur=glow;}
    ctx.fillStyle=body;ctx.strokeStyle=stroke;ctx.lineWidth=o.lw||3;
    rr(-len/2,-wid/2,len,wid,wid*0.42);ctx.fill();ctx.stroke();
    if(glow>0)ctx.shadowBlur=0;
    ctx.beginPath();
    ctx.moveTo(len/2-wid*0.22,-wid/2);ctx.lineTo(len/2+wid*0.6,0);ctx.lineTo(len/2-wid*0.22,wid/2);
    ctx.closePath();ctx.fillStyle=body;ctx.fill();ctx.strokeStyle=stroke;ctx.stroke();
    ctx.strokeStyle='rgba(255,255,255,0.16)';ctx.lineWidth=1.3;
    for(let x=-len/2+wid*0.7;x<len/2-wid*0.6;x+=wid*0.55){
      ctx.beginPath();ctx.moveTo(x,-wid*0.4);ctx.lineTo(x,wid*0.4);ctx.stroke();
    }
    ctx.strokeStyle='rgba(232,176,75,0.5)';ctx.lineWidth=1.1;
    ctx.beginPath();ctx.moveTo(-len/2+wid*0.4,0);ctx.lineTo(len/2-wid*0.55,0);ctx.stroke();
    ctx.restore();
  }
  function hullV(cx,cy,len,wid,yaw,o){
    ship(cx,cy,len,wid,-Math.PI/2+(yaw||0),o);
  }
  function rings(cx,cy,color,t){
    t=t||0;
    for(let k=0;k<4;k++){
      const r=90+((t*190+k*130)%540);
      const a=clamp01(1-r/540)*0.55;
      ctx.save();ctx.strokeStyle=color;ctx.globalAlpha=a;ctx.lineWidth=2;
      ctx.beginPath();ctx.arc(cx,cy,r,0,Math.PI*2);ctx.stroke();ctx.restore();
    }
  }
  function cross(cx,cy,r,color,alpha){
    ctx.save();ctx.globalAlpha*=(alpha==null?1:alpha);ctx.strokeStyle=color;ctx.lineWidth=1.5;
    ctx.beginPath();ctx.moveTo(cx-r,cy);ctx.lineTo(cx+r,cy);ctx.moveTo(cx,cy-r);ctx.lineTo(cx,cy+r);ctx.stroke();
    ctx.beginPath();ctx.arc(cx,cy,r*0.55,0,Math.PI*2);ctx.stroke();ctx.restore();
  }
  function glowDot(x,y,r,color,t,phase){
    const p=0.55+0.45*Math.sin((t||0)*7+(phase||0));
    ctx.save();ctx.fillStyle=color;ctx.shadowColor=color;ctx.shadowBlur=26;
    ctx.beginPath();ctx.arc(x,y,r*(0.85+0.3*p),0,Math.PI*2);ctx.fill();ctx.restore();
  }
  function dimH(x1,x2,y,color,label,offset){
    line(x1,y,x2,y,color,2,0.9);
    line(x1,y-13,x1,y+13,color,2,0.9);
    line(x2,y-13,x2,y+13,color,2,0.9);
    if(label)tag(label,(x1+x2)/2,y+(offset==null?-26:offset),{color:color,size:22,align:'center'});
  }
  function dimV(x,y1,y2,color,label,offset){
    line(x,y1,x,y2,color,2,0.9);
    line(x-13,y1,x+13,y1,color,2,0.9);
    line(x-13,y2,x+13,y2,color,2,0.9);
    if(label)tag(label,x+(offset==null?0:offset),y1+(y2-y1)/2,{color:color,size:22,align:'center'});
  }
  function bind(opts){
    const N=Math.max(1,opts.nShots||1);
    const RAW=(QS.get('cuts')||'').split(',').map(Number).filter(v=>isFinite(v)&&v>0&&v<1);
    const FRACS=(RAW.length===N-1)?RAW:Array.from({length:N-1},(_,i)=>(i+1)/N);
    const CUTS_T=FRACS.map(f=>f*PAGE_LEN).sort((a,b)=>a-b);
    let T=0;
    function shotAt(t){let i=0;while(i<CUTS_T.length&&t>=CUTS_T[i])i++;return i;}
    function shotP(t){
      const i=shotAt(t),a=i===0?0:CUTS_T[i-1],b=i<CUTS_T.length?CUTS_T[i]:PAGE_LEN;
      return clamp01((t-a)/Math.max(0.001,b-a));
    }
    function draw(){
      ctx.setTransform(1,0,0,1,0,0);ctx.globalAlpha=1;ctx.clearRect(0,0,W,H);
      bg();
      if(opts.hud)hud(opts.hud[0],opts.hud[1],opts.hud[2]);
      const i=shotAt(T),p=shotP(T);
      opts.draw(i,p,T,{shotAt,shotP,cuts:CUTS_T,len:PAGE_LEN,QS,C});
      if(!opts.noFooter)footer(opts.footer);
    }
    window.__SEEK__=function(t){T=Math.max(0,Math.min(PAGE_LEN,Number(t)||0));draw();return true;};
    window.__SIM_LEN__=PAGE_LEN;
    window.__WAIT_TILES__=function(){return Promise.resolve(true);};
    window.__READY__=true;
    window.__SEEK__(0);
    return {shotAt,shotP,CUTS_T,PAGE_LEN};
  }
  return {W,H,ctx,QS,PAGE_LEN,C,FONT,MONO,
          clamp01,easeOut,easeInOut,lerp,seed,fmt,rr,txt,line,arrow,tag,panel,
          grid,bg,hud,footer,ship,hullV,rings,cross,glowDot,dimH,dimV,bind};
})();
