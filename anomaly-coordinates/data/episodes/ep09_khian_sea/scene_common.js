/* EP09 shared canvas kit — Khian Sea / 1080x1920 @60fps, local only, deterministic
   调用约定与 EP08 scene_common.js 一致：
     ?len=<秒>&cuts=0.25,0.5,...   -> window.__SEEK__(t) 逐帧驱动
   额外内置：等距经纬投影、简化世界海岸线、红色虚线折返航线、档案印章、吨位条。 */
window.SC=(function(){
  "use strict";
  const W=1080,H=1920;
  const cv=document.getElementById('cv');
  const ctx=cv.getContext('2d');
  const QS=new URLSearchParams(location.search);
  const PAGE_LEN=Math.max(1.2, Number(QS.get('len'))||10);
  const C={bg:'#0B0F17',amber:'#D4AF37',amberHi:'#F5DE9B',red:'#C81E1E',redHi:'#FF6B5A',
           cyan:'#14B8A6',cyanHi:'#7FE8DC',white:'#F4EDE2',dim:'#5B6B7C',green:'#3DDC97',
           ink:'#101A26',ocean:'#081420'};
  const FONT='"Microsoft YaHei","PingFang SC",sans-serif';
  const MONO='"Cascadia Mono","Consolas","Microsoft YaHei",monospace';
  const clamp01=v=>Math.max(0,Math.min(1,v));
  const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  const easeOut=v=>{v=clamp01(v);return 1-Math.pow(1-v,3);};
  const easeIn=v=>{v=clamp01(v);return v*v*v;};
  const easeInOut=v=>{v=clamp01(v);return v<0.5?2*v*v:1-Math.pow(-2*v+2,2)/2;};
  const easeOutBack=v=>{v=clamp01(v);const c=1.7;return 1+(c+1)*Math.pow(v-1,3)+c*Math.pow(v-1,2);};
  const lerp=(a,b,t)=>a+(b-a)*t;
  const seed=i=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x);};
  const fmt=v=>{const n=Math.round(v);return String(n).replace(/\B(?=(\d{3})+(?!\d))/g,',');};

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
          glow=o.glow||0,glowColor=o.glowColor||color,ls=o.ls||0,stroke=o.stroke||0,
          strokeColor=o.strokeColor||'rgba(6,10,16,0.92)';
    ctx.save();ctx.globalAlpha*=alpha;
    ctx.font=weight+' '+size+'px '+font;
    ctx.textAlign=align;ctx.textBaseline=baseline;
    if(ctx.letterSpacing!==undefined)ctx.letterSpacing=(ls||0)+'px';
    if(glow>0){ctx.shadowColor=glowColor;ctx.shadowBlur=glow;}
    if(stroke>0){ctx.lineWidth=stroke;ctx.strokeStyle=strokeColor;ctx.lineJoin='round';ctx.strokeText(s,x,y);}
    ctx.fillStyle=color;ctx.fillText(s,x,y);ctx.restore();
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
          align=o.align||'left',alpha=(o.alpha==null?1:o.alpha),bg=o.bg||'rgba(8,13,20,0.86)',
          font=o.font||MONO;
    ctx.save();ctx.globalAlpha*=alpha;
    ctx.font=(o.weight||'600')+' '+size+'px '+font;
    const w=ctx.measureText(s).width,bw=w+padX*2,bh=size+padY*2;
    let bx=x;if(align==='center')bx=x-bw/2;if(align==='right')bx=x-bw;
    const by=y-bh/2;
    ctx.fillStyle=bg;rr(bx,by,bw,bh,5);ctx.fill();
    ctx.strokeStyle=color;ctx.lineWidth=1.4;ctx.globalAlpha*=0.85;ctx.stroke();
    ctx.globalAlpha=alpha;ctx.fillStyle=color;ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.fillText(s,bx+bw/2,y+1);ctx.restore();
    return {x:bx,y:by,w:bw,h:bh};
  }
  function panel(x,y,w,h,o){
    o=o||{};const color=o.color||'rgba(212,175,55,0.30)',fill=o.fill||'rgba(10,16,25,0.72)';
    ctx.save();ctx.globalAlpha*=(o.alpha==null?1:o.alpha);
    ctx.fillStyle=fill;rr(x,y,w,h,o.r==null?10:o.r);ctx.fill();
    ctx.strokeStyle=color;ctx.lineWidth=(o.lw==null?1.5:o.lw);ctx.stroke();
    ctx.restore();
  }
  function grid(alpha){
    ctx.save();ctx.globalAlpha*=(alpha==null?1:alpha);
    ctx.strokeStyle='rgba(64,102,126,0.085)';ctx.lineWidth=1;
    for(let x=60;x<W;x+=60){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke();}
    for(let y=60;y<H;y+=60){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke();}
    ctx.strokeStyle='rgba(64,102,126,0.16)';ctx.lineWidth=1.4;
    for(let x=60;x<W;x+=300){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke();}
    for(let y=300;y<H;y+=300){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke();}
    ctx.restore();
  }
  /* 底噪颗粒：随 t 量化变化，seek 可复现 */
  function grain(t,alpha){
    const q=Math.floor((t||0)*15);
    ctx.save();ctx.globalAlpha*=(alpha==null?0.05:alpha);
    for(let k=0;k<140;k++){
      const x=seed(k*3+q*17)*W, y=seed(k*7+q*11)*H;
      ctx.fillStyle=k%4===0?C.amber:C.cyanHi;
      ctx.fillRect(x,y,1.6,1.6);
    }
    ctx.restore();
  }
  function bg(){
    const g=ctx.createLinearGradient(0,0,0,H);
    g.addColorStop(0,'#0D1420');g.addColorStop(0.55,'#0B0F17');g.addColorStop(1,'#060A10');
    ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
    grid();
    const vg=ctx.createRadialGradient(W/2,H*0.46,H*0.16,W/2,H*0.5,H*0.82);
    vg.addColorStop(0,'rgba(0,0,0,0)');vg.addColorStop(1,'rgba(0,0,0,0.62)');
    ctx.fillStyle=vg;ctx.fillRect(0,0,W,H);
  }
  /* 顶部 HUD 固定在 y=252（13.1%），避开抖音 0–12% 状态栏 */
  function hud(left,right,sub,subColor){
    txt(left,72,252,{size:22,color:C.amber,font:MONO,weight:'600',ls:1.4});
    txt(right,W-72,252,{size:22,color:C.dim,font:MONO,align:'right',ls:1});
    line(72,292,W-72,292,'rgba(212,175,55,0.26)',1);
    if(sub)txt(sub,72,318,{size:15,color:subColor||'rgba(91,107,124,0.95)',font:MONO,ls:1});
  }
  function ship(cx,cy,len,wid,rot,o){
    o=o||{};const body=o.body||C.ink,stroke=o.stroke||C.amber,glow=(o.glow==null?16:o.glow),alpha=(o.alpha==null?1:o.alpha);
    ctx.save();ctx.globalAlpha*=alpha;ctx.translate(cx,cy);ctx.rotate(rot);
    if(glow>0){ctx.shadowColor=stroke;ctx.shadowBlur=glow;}
    ctx.fillStyle=body;ctx.strokeStyle=stroke;ctx.lineWidth=o.lw||3;
    rr(-len/2,-wid/2,len,wid,wid*0.42);ctx.fill();ctx.stroke();
    ctx.shadowBlur=0;
    ctx.beginPath();
    ctx.moveTo(len/2-wid*0.22,-wid/2);ctx.lineTo(len/2+wid*0.6,0);ctx.lineTo(len/2-wid*0.22,wid/2);
    ctx.closePath();ctx.fillStyle=body;ctx.fill();ctx.strokeStyle=stroke;ctx.stroke();
    ctx.strokeStyle='rgba(255,255,255,0.14)';ctx.lineWidth=1.2;
    for(let x=-len/2+wid*0.7;x<len/2-wid*0.6;x+=wid*0.55){
      ctx.beginPath();ctx.moveTo(x,-wid*0.4);ctx.lineTo(x,wid*0.4);ctx.stroke();
    }
    ctx.restore();
  }
  function hullV(cx,cy,len,wid,yaw,o){ship(cx,cy,len,wid,-Math.PI/2+(yaw||0),o);}
  /* 侧视货轮：holdAlpha 控制货舱是否被飞灰填满 */
  function shipSide(x,y,len,h,o){
    o=o||{};const stroke=o.stroke||C.amber,body=o.body||C.ink,alpha=(o.alpha==null?1:o.alpha),glow=(o.glow==null?12:o.glow);
    ctx.save();ctx.globalAlpha*=alpha;
    if(glow>0){ctx.shadowColor=stroke;ctx.shadowBlur=glow;}
    ctx.beginPath();
    ctx.moveTo(x-len/2,y);ctx.lineTo(x-len/2+h*0.22,y-h*0.42);
    ctx.lineTo(x+len/2-h*0.5,y-h*0.42);ctx.lineTo(x+len/2,y-h*0.2);
    ctx.lineTo(x+len/2-h*0.1,y);ctx.closePath();
    ctx.fillStyle=body;ctx.fill();ctx.strokeStyle=stroke;ctx.lineWidth=2.6;ctx.stroke();
    ctx.shadowBlur=0;
    ctx.beginPath();ctx.rect(x+len/2-h*1.9,y-h*1.15,h*1.5,h*0.73);ctx.fill();ctx.stroke();
    ctx.strokeStyle='rgba(255,255,255,0.12)';ctx.lineWidth=1;
    for(let i=1;i<4;i++){ctx.beginPath();ctx.moveTo(x-len/2+h*0.5,y-h*0.42*i/4);ctx.lineTo(x+len/2-h*0.45,y-h*0.42*i/4);ctx.stroke();}
    ctx.restore();
  }
  function rings(cx,cy,color,t,r0){
    t=t||0;r0=r0||70;
    for(let k=0;k<4;k++){
      const r=r0+((t*180+k*120)%420);
      const a=clamp01(1-r/480)*0.5;
      ctx.save();ctx.strokeStyle=color;ctx.globalAlpha=a;ctx.lineWidth=2;
      ctx.beginPath();ctx.arc(cx,cy,r,0,Math.PI*2);ctx.stroke();ctx.restore();
    }
  }
  function cross(cx,cy,r,color,alpha){
    ctx.save();ctx.globalAlpha*=(alpha==null?1:alpha);ctx.strokeStyle=color;ctx.lineWidth=1.4;
    ctx.beginPath();ctx.moveTo(cx-r,cy);ctx.lineTo(cx+r,cy);ctx.moveTo(cx,cy-r);ctx.lineTo(cx,cy+r);ctx.stroke();
    ctx.beginPath();ctx.arc(cx,cy,r*0.55,0,Math.PI*2);ctx.stroke();ctx.restore();
  }
  function glowDot(x,y,r,color,t,phase){
    const p=0.55+0.45*Math.sin((t||0)*7+(phase||0));
    ctx.save();ctx.fillStyle=color;ctx.shadowColor=color;ctx.shadowBlur=24;
    ctx.beginPath();ctx.arc(x,y,r*(0.85+0.3*p),0,Math.PI*2);ctx.fill();ctx.restore();
  }
  function dimH(x1,x2,y,color,label,offset){
    line(x1,y,x2,y,color,1.6,0.85);
    line(x1,y-12,x1,y+12,color,1.6,0.85);
    line(x2,y-12,x2,y+12,color,1.6,0.85);
    if(label)tag(label,(x1+x2)/2,y+(offset==null?-26:offset),{color:color,size:20,align:'center'});
  }
  function dimV(x,y1,y2,color,label,offset){
    line(x,y1,x,y2,color,1.6,0.85);
    line(x-12,y1,x+12,y1,color,1.6,0.85);
    line(x-12,y2,x+12,y2,color,1.6,0.85);
    if(label)tag(label,x+(offset==null?0:offset),y1+(y2-y1)/2,{color:color,size:20,align:'center'});
  }
  /* ---------- 简化世界海岸线（等距经纬，仅用于示意；非测绘级） ---------- */
  const LAND=[
    [[-168,65],[-162,58],[-153,58],[-147,60],[-140,60],[-132,54],[-127,50],[-124,44],[-122,37],[-117,32],[-112,29],[-108,25],[-105,20],[-97,16],[-92,15],[-88,16],[-86,21],[-90,20],[-94,18],[-97,22],[-97,27],[-93,29],[-89,29],[-84,29],[-81,25],[-80,32],[-76,35],[-74,40],[-70,43],[-66,45],[-60,47],[-56,51],[-64,58],[-78,62],[-85,66],[-95,68],[-110,69],[-125,70],[-140,70],[-155,71]],
    [[-78,8],[-72,11],[-62,10],[-52,5],[-45,-2],[-38,-6],[-35,-8],[-38,-13],[-41,-22],[-48,-26],[-54,-34],[-58,-38],[-62,-40],[-65,-45],[-68,-52],[-73,-52],[-74,-45],[-72,-38],[-71,-30],[-70,-20],[-75,-14],[-79,-6],[-81,-2],[-78,2]],
    [[-17,21],[-16,14],[-13,9],[-8,4],[0,5],[6,4],[9,2],[10,-1],[12,-6],[13,-12],[12,-17],[15,-22],[18,-29],[20,-34],[26,-34],[32,-29],[35,-24],[40,-16],[40,-11],[42,-5],[48,-2],[51,2],[48,10],[44,12],[43,15],[40,20],[38,24],[35,28],[33,31],[25,32],[20,31],[15,32],[10,34],[3,36],[-2,35],[-6,36],[-10,31],[-13,28],[-16,24]],
    [[-9,36],[-9,43],[-2,43],[0,47],[2,51],[5,53],[8,54],[8,57],[12,58],[12,55],[18,55],[24,57],[28,59],[30,65],[28,70],[20,70],[10,64],[5,58],[0,55],[-4,50],[-5,43]],
    [[5,58],[8,58],[11,59],[12,64],[15,68],[22,70],[28,70],[25,65],[24,60],[20,58],[16,56],[12,56],[10,58]],
    [[30,45],[35,50],[45,50],[50,52],[55,52],[60,50],[65,50],[70,45],[75,42],[80,45],[85,47],[90,48],[95,48],[100,45],[105,42],[110,40],[115,40],[120,40],[125,42],[130,42],[133,48],[140,52],[142,46],[140,42],[130,35],[125,33],[122,30],[120,25],[112,22],[108,21],[105,18],[108,14],[110,10],[105,8],[103,1],[100,3],[98,8],[95,12],[92,20],[90,22],[88,21],[87,18],[82,16],[78,9],[77,8],[72,20],[68,23],[66,25],[60,25],[58,22],[56,26],[52,27],[48,30],[45,33],[40,36],[36,36],[34,38],[30,40]],
    [[114,-22],[114,-30],[118,-34],[126,-32],[130,-31],[137,-35],[140,-38],[146,-39],[150,-37],[153,-28],[153,-25],[146,-19],[142,-11],[137,-12],[132,-11],[126,-14],[122,-17]],
    [[-52,60],[-44,60],[-38,65],[-30,68],[-22,70],[-20,76],[-28,82],[-40,83],[-55,82],[-62,76],[-58,68]],
    [[-5,50],[-3,51],[1,51],[0,53],[-1,55],[-2,58],[-5,58],[-6,55],[-5,53]],[[-10,52],[-6,52],[-6,55],[-10,55]],
    [[-84,22],[-80,23],[-76,22],[-74,20],[-78,20],[-82,21]],
    [[-74,20],[-71,20],[-68,19],[-69,18],[-72,18],[-74,19]],
    [[-78.4,18.5],[-76.2,18.1],[-76.4,17.7],[-78.3,18.0]],
    [[-67.3,18.5],[-65.6,18.4],[-66.0,17.9]],
    [[44,-25],[47,-25],[50,-15],[49,-12],[46,-16],[44,-20]],
    [[130,31],[132,34],[136,35],[139,38],[141,41],[145,43],[142,44],[140,38],[136,34],[133,33]],
    [[96,5],[102,0],[106,-6],[102,-5],[98,1],[95,4]],
    [[105,-6],[112,-7],[114,-8],[106,-7]],
    [[109,2],[117,4],[119,-1],[116,-4],[110,-3]],
    [[131,-1],[140,-3],[147,-6],[150,-9],[141,-9],[134,-4]],
    [[80,9.7],[81.8,7.6],[81,6],[79.8,7.5]],
    [[120,18],[122,14],[126,10],[126,7],[122,6],[120,12]]
  ];
  const ISLES=[[-77.5,26.2],[-76.8,25.2],[-78.3,24.8],[-62.2,16.8],[-61.4,15.4],[-61.0,13.9],[-60.9,12.1],
               [-63.1,18.2],[-64.9,18.3],[-25.7,37.7],[-15.8,28.1],[-23.6,15.1],[-15.3,11.2]];
  const MY=900, MX=540;
  const ATL={lon:-42,lat:26,s:7.6}, CARIB={lon:-73,lat:19.6,s:32}, IND={lon:62,lat:10,s:7.4},
        WORLD={lon:10,lat:8,s:5.9}, EURO={lon:6,lat:38,s:9.2};
  function project(lon,lat,cam){return [MX+(lon-cam.lon)*cam.s, MY-(lat-cam.lat)*cam.s];}
  const camLerp=(a,b,k)=>({lon:lerp(a.lon,b.lon,k),lat:lerp(a.lat,b.lat,k),s:lerp(a.s,b.s,k)});
  function world(cam,o){
    o=o||{};
    const rect=o.rect||[40,340,1000,1120];
    ctx.save();
    ctx.beginPath();ctx.rect(rect[0],rect[1],rect[2],rect[3]);ctx.clip();
    const og=ctx.createLinearGradient(0,rect[1],0,rect[1]+rect[3]);
    og.addColorStop(0,'rgba(16,44,60,'+(o.oceanTop||0.55)+')');
    og.addColorStop(0.55,'rgba(10,28,42,'+(o.oceanTop||0.55)+')');
    og.addColorStop(1,'rgba(5,14,24,'+(o.oceanTop||0.55)+')');
    ctx.fillStyle=og;ctx.fillRect(rect[0],rect[1],rect[2],rect[3]);
    /* 经纬网 */
    const step=cam.s>16?2:cam.s>9?5:10;
    ctx.strokeStyle=o.grat||'rgba(80,140,150,0.13)';ctx.lineWidth=1;
    const lon0=Math.floor(cam.lon-720/cam.s),lon1=Math.ceil(cam.lon+720/cam.s);
    const lat0=Math.floor(cam.lat-620/cam.s),lat1=Math.ceil(cam.lat+620/cam.s);
    for(let lo=Math.ceil(lon0/step)*step;lo<=lon1;lo+=step){
      const p=project(lo,0,cam);ctx.beginPath();ctx.moveTo(p[0],rect[1]);ctx.lineTo(p[0],rect[1]+rect[3]);ctx.stroke();
    }
    for(let la=Math.ceil(lat0/step)*step;la<=lat1;la+=step){
      const p=project(0,la,cam);ctx.beginPath();ctx.moveTo(rect[0],p[1]);ctx.lineTo(rect[0]+rect[2],p[1]);ctx.stroke();
    }
    /* 陆地 */
    const la=o.landAlpha==null?1:o.landAlpha;
    for(const poly of LAND){
      ctx.beginPath();
      poly.forEach((pt,i)=>{const p=project(pt[0],pt[1],cam);i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]);});
      ctx.closePath();
      ctx.fillStyle='rgba(19,30,42,'+(0.93*la)+')';ctx.fill();
      ctx.strokeStyle='rgba(212,175,55,'+(0.26*la)+')';ctx.lineWidth=1.5;ctx.stroke();
    }
    for(const pt of ISLES){
      const p=project(pt[0],pt[1],cam);
      ctx.fillStyle='rgba(24,38,52,'+(0.95*la)+')';
      ctx.beginPath();ctx.arc(p[0],p[1],Math.max(2.2,cam.s*0.16),0,Math.PI*2);ctx.fill();
      ctx.strokeStyle='rgba(212,175,55,'+(0.3*la)+')';ctx.lineWidth=1;ctx.stroke();
    }
    ctx.restore();
  }
  function stipple(lon,lat,cam,rPx,color,alpha,t){
    const c=project(lon,lat,cam);const q=Math.floor((t||0)*6);
    ctx.save();ctx.globalAlpha*=(alpha==null?0.5:alpha);ctx.fillStyle=color;
    for(let k=0;k<90;k++){
      const a=seed(k*5.3+q*1.7)*Math.PI*2, rr2=Math.sqrt(seed(k*9.1+q*2.3))*rPx;
      ctx.fillRect(c[0]+Math.cos(a)*rr2,c[1]+Math.sin(a)*rr2*0.75,2.4,2.4);
    }
    ctx.restore();
  }
  /* ---------- 航线 / 站点 / 印章 / 吨位条 ---------- */
  function segsOf(pts){
    const s=[];let total=0;
    for(let i=1;i<pts.length;i++){
      const a=pts[i-1],b=pts[i],L=Math.hypot(b[0]-a[0],b[1]-a[1]);
      s.push({a,b,L});total+=L;
    }
    return {s,total};
  }
  function route(pts,prog,o){
    o=o||{};const color=o.color||C.red,alpha=(o.alpha==null?1:o.alpha),w=o.w||4;
    prog=clamp01(prog);
    const {s,total}=segsOf(pts);let need=total*prog,first=true;
    ctx.save();ctx.globalAlpha*=alpha;ctx.strokeStyle=color;ctx.lineWidth=w;
    ctx.lineCap='round';ctx.lineJoin='round';
    ctx.shadowColor=color;ctx.shadowBlur=(o.glow==null?14:o.glow);
    if(o.dash!==false){ctx.setLineDash(o.dash||[12,13]);ctx.lineDashOffset=-(o.flow||0);}
    ctx.beginPath();
    for(const sg of s){
      if(need<=0)break;
      const f=Math.min(1,need/sg.L);
      if(first){ctx.moveTo(sg.a[0],sg.a[1]);first=false;}else ctx.lineTo(sg.a[0],sg.a[1]);
      ctx.lineTo(sg.a[0]+(sg.b[0]-sg.a[0])*f,sg.a[1]+(sg.b[1]-sg.a[1])*f);
      need-=sg.L*f;
    }
    ctx.stroke();ctx.restore();
  }
  function routePoint(pts,prog){
    prog=clamp01(prog);
    const {s,total}=segsOf(pts);let need=total*prog;
    for(const sg of s){
      if(need<=sg.L){const f=sg.L?need/sg.L:0;return [sg.a[0]+(sg.b[0]-sg.a[0])*f,sg.a[1]+(sg.b[1]-sg.a[1])*f];}
      need-=sg.L;
    }
    return pts[pts.length-1];
  }
  function node(cam,lon,lat,label,o){
    o=o||{};const color=o.color||C.red,pop=(o.pop==null?1:o.pop),alpha=(o.alpha==null?1:o.alpha);
    const p=project(lon,lat,cam);
    ctx.save();ctx.globalAlpha*=alpha;
    cross(p[0],p[1],18+10*pop,color,0.55);
    glowDot(p[0],p[1],7*pop,color,o.t||0,lon);
    if(label){
      const dx=(o.dx==null?22:o.dx),dy=(o.dy==null?-30:o.dy);
      tag(label,p[0]+dx,p[1]+dy,{color:o.labelColor||color,size:o.size||21,
        align:(o.align||(dx<0?'right':'left')),alpha:pop,bg:'rgba(6,10,16,0.86)'});
    }
    ctx.restore();
    return p;
  }
  function stamp(s,x,y,o){
    o=o||{};const color=o.color||C.red,size=o.size||42,rot=(o.rot==null?-0.13:o.rot),
          alpha=(o.alpha==null?1:o.alpha),scale=(o.scale==null?1:o.scale);
    ctx.save();ctx.translate(x,y);ctx.rotate(rot);ctx.scale(scale,scale);ctx.globalAlpha*=alpha;
    ctx.font='800 '+size+'px '+MONO;
    const lines=String(s).split('\n');
    let wmax=0;lines.forEach(l=>{wmax=Math.max(wmax,ctx.measureText(l).width);});
    const padX=size*0.62,padY=size*0.42,lh=size*1.24,
          bw=wmax+padX*2,bh=lh*lines.length+padY*2;
    ctx.fillStyle=o.fill||'rgba(200,30,30,0.10)';rr(-bw/2,-bh/2,bw,bh,6);ctx.fill();
    ctx.strokeStyle=color;ctx.lineWidth=Math.max(4,size*0.11);ctx.stroke();
    ctx.lineWidth=1.6;rr(-bw/2+8,-bh/2+8,bw-16,bh-16,3);ctx.stroke();
    ctx.fillStyle=color;ctx.textAlign='center';ctx.textBaseline='middle';
    lines.forEach((l,i)=>ctx.fillText(l,0,-bh/2+padY+lh*(i+0.5)-1));
    ctx.restore();
    return {w:bw,h:bh};
  }
  function tonBar(x,y,w,h,frac,o){
    o=o||{};
    const f=clamp01(frac);
    ctx.save();
    ctx.fillStyle='rgba(6,10,16,0.55)';rr(x,y,w,h,3);ctx.fill();
    ctx.strokeStyle=o.frame||'rgba(212,175,55,0.38)';ctx.lineWidth=1.4;ctx.stroke();
    const fh=(h-6)*f;
    if(fh>0){
      const g=ctx.createLinearGradient(0,y+h-3,0,y+h-3-fh);
      g.addColorStop(0,'rgba(150,22,22,0.95)');g.addColorStop(1,'rgba(255,107,90,0.92)');
      ctx.fillStyle=g;ctx.fillRect(x+3,y+h-3-fh,w-6,fh);
    }
    for(let i=0;i<=4;i++){
      const ty=y+h*(i/4);
      line(x-9,ty,x+w+9,ty,'rgba(212,175,55,0.22)',1);
    }
    ctx.restore();
    return f;
  }
  /* ---------- 分镜驱动 ---------- */
  function bind(cfg){
    const n=cfg.nShots,cuts=(cfg.cuts||[]).slice(0,n-1).map(Number);
    function frame(t){
      t=clamp(t,0,PAGE_LEN);
      let i=0;while(i<n-1&&t>=cuts[i])i++;
      const a=i>0?cuts[i-1]:0,b=i<n-1?cuts[i]:PAGE_LEN;
      const p=clamp01((t-a)/Math.max(0.0001,b-a));
      ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,W,H);
      window.__ERR__='';
      try{cfg.draw(i,p,t,{n:n,cuts:cuts,a:a,b:b});}
      catch(err){
        window.__ERR__=String((err&&err.message)||err);
        ctx.save();ctx.fillStyle='#3a0d0d';ctx.fillRect(0,0,W,H);
        ctx.fillStyle='#f4ede2';ctx.font='24px monospace';
        ctx.fillText('RENDER ERROR: '+(err&&err.message),40,120);ctx.restore();
      }
    }
    window.__SEEK__=frame;
    window.__READY__=true;
    window.__MODE__=cfg.mode||'';
    frame(Number(QS.get('t'))||0);
    return frame;
  }
  return {W,H,ctx,QS,PAGE_LEN,C,FONT,MONO,
          clamp01,clamp,easeOut,easeIn,easeInOut,easeOutBack,lerp,seed,fmt,
          rr,txt,line,arrow,tag,panel,grid,grain,bg,hud,ship,hullV,shipSide,
          rings,cross,glowDot,dimH,dimV,
          LAND,ISLES,MY,MX,ATL,CARIB,IND,WORLD,EURO,project,camLerp,world,stipple,
          route,routePoint,node,stamp,tonBar,bind};
})();
