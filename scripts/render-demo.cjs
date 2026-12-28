// Two aspect ratios from the same real browser captures and chapter timings.
const {createCanvas,loadImage} = require("@napi-rs/canvas");
const path = require("node:path");
const fs = require("node:fs");
const {spawn,execFileSync} = require("node:child_process");
const {once} = require("node:events");
const root = path.resolve(__dirname,"../src/figurecheck/web/static");
const asset = path.join(root,"lessons");
const output = path.resolve(__dirname,"../output/demo");
const {seconds,chapters} = require(path.join(asset,"demo.json"));
const score = path.join(__dirname,"cart-demo-score.m4a");
const shots = require(path.join(output,"shots.json"));
const points = fs.readFileSync(path.join(asset,"Cart-motion.csv"),"utf8").trim().split(/\r?\n/).slice(1)
  .map(row=>row.split(",").map(Number));
const FPS=24, ink="#10264a", blue="#115cda", accent="#ed6327", muted="#385375";
const smooth=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t);};
const frames={};
const editor=[977,79,398,440];
const scenes=[
  // time, capture, crop in logical editor pixels, emphasis rectangle, pointer
  [6,"home",[607,117,438,254],"home",true],
  [10,"chart",shots.chart],
  [13,"sheet",[0,122,548,418],[45,211,412,59]],
  [17,"sheet",[0,70,540,392],"sheet",true],
  [20,"setup",[977,150,398,490],[993,296,365,105]],
  [23.6,"error",[977,302,398,381],"error"],
  [26,"chart",[347,379,312,261],[439,489,39,59]],
  [28,"fitTab",[965,73,410,295],"fitTab",true],
  [30,"fit",editor,"fit",true],
  [32,"linear",editor,"linear",true],
  [34,"slope",shots.slope],
  [36,"slope",[47,201,279,158],[79,222,141,38]],
  [39,"slope",shots.slope,null,false,"2 meters every second"],
  [44,"residual",[977,116,398,425],[992,447,177,35],true],
  [47,"check",shots.check,null,false,"Measured minus predicted"],
  [51,"check",[48,514,551,275],[319,725,48,39],false,"3 s: 5.80 m - 6.09 m"],
  [55,"check",shots.check,[68,618,887,138]],
  [59,"export",[789,0,587,237],"export",true],
  [61,"format",editor,"format",true],
  [63,"pdf",editor,"pdf",true],
  [65,"download",editor,"download",true],
  [67,"file",[0,0,584,236],"file",true],
  [70,"save",[203,0,353,381],"save",true],
  [73,"home",[607,117,438,254],"home"],
  [75,"sheet",[0,177,480,339],[185,329,132,31],false,"Try changing B3"],
  [78,"slope",shots.slope],
];
function render(c,portrait,t) {
  const w=portrait?900:1600,h=portrait?1600:900;
  function box(x,y,width,height,r,color,stroke,line=2) {
    c.beginPath();c.roundRect(x,y,width,height,r);
    if(color){c.fillStyle=color;c.fill();}
    if(stroke){c.lineWidth=line;c.strokeStyle=stroke;c.stroke();}
  }
  function text(str,x,y,size=30,color=ink,weight=500,align="left",max=w) {
    c.font=weight+' '+size+'px "Segoe UI"';c.textAlign=align;c.fillStyle=color;
    c.fillText(str,x,y,max);
  }
  function wrap(str,x,y,width,size,color,weight=500) {
    let line="";
    c.font=weight+' '+size+'px "Segoe UI"';
    for(const word of str.split(" ")) {
      if(line && c.measureText(line+" "+word).width>width){
        text(line,x,y,size,color,weight);y+=size*1.32;line="";
      }
      line+=(line?" ":"")+word;
    }
    text(line,x,y,size,color,weight);
    return y+size*1.32;
  }
  function circle(x,y,r,color) {
    c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill();
  }
  function line(x,y,X,Y,color,width) {
    c.strokeStyle=color;c.lineWidth=width;c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);c.stroke();
  }
  function brand(x,y,scale) {
    c.drawImage(frames.logo,x,y,48*scale,48*scale);
    text("FigureCheck",x+60*scale,y+36*scale,34*scale,ink,700);
  }
  c.fillStyle="#f1f6ff"; c.fillRect(0,0,w,h);
  const index=chapters.findLastIndex(([at])=>t>=at);
  const [at,title,body]=chapters[index],elapsed=t-at;
  if(index===0 || index===chapters.length-1) {
    const end=index>0;
    const x=portrait?87:745,y=portrait?800:170,bw=portrait?727:747,bh=portrait?544:534;
    brand(portrait?58:79,portrait?90:68,1.18);
    const left=portrait?58:81, top=portrait?350:355;
    const titles=end?["Your data.","Your turn."]:["How fast is","this cart?"];
    for(let i=0;i<2;i++) {
      c.save();const v=smooth((elapsed-.13*i)/.45);c.globalAlpha=v;
      text(titles[i],left,top+108*i+24*(1-v),portrait?111:103,i?blue:ink,700);
      c.restore();
    }
    if(end)text("figurecheck.app/app",left,top+224,43,ink,600);
    else wrap("Find the speed from eight distance measurements.",left,top+205,portrait?720:570,portrait?47:39,muted);
    for(let k=0;k<8;k++){
      line(x+k*bw/7,y,x+k*bw/7,y+bh,"#d3e0f5",2);
      line(x,y+bh*k/7,x+bw,y+bh*k/7,"#d3e0f5",2);
    }
    text("Distance (m)",x,y-27,29,muted,600);
    text("Time (s)",x+bw,y+bh+64,29,muted,600,"right");
    const p=smooth((elapsed-(end?0:1.05))/(end?1.35:3.15));
    c.lineCap="round";
    line(x,y+bh*.947,x+bw*p,y+bh*(.947-.88*p),blue,8);
    for(const [sec,distance] of points) {
      const r=smooth((elapsed-(end ? .08 : .3)*sec)/.32);
      const a=x+(sec-1)*bw/7,b=y+bh*(1.08-distance/16);
      circle(a,b,16*r,"white");circle(a,b,12*r,accent);
    }
    const offset=(elapsed*1.47)%9;
    const pos=x+bw*.76*Math.min(1,offset/8);
    box(pos-36,y+bh+26,72,28,7,blue);
    circle(pos-23,y+bh+55,9,ink);circle(pos+23,y+bh+55,9,ink);
    return;
  }
  const i=scenes.findLastIndex(([start])=>t>=start);
  const [start,key,crop,focus,click,note]=scenes[i];
  const age=t-start, duration=(scenes[i+1]?.[0]||81)-start;
  brand(54,48,1);
  const count=chapters.length-2;
  text(String(index).padStart(2,"0")+"  /  "+count,w-55,84,29,blue,600,"right");
  const tx=portrait?55:63,tw=portrait?w-110:465;
  c.save();
  c.translate(0,16*(1-smooth(elapsed/.35)));
  const bottom=wrap(title,tx,portrait?204:308,tw,portrait?61:56,ink,700);
  wrap(body,tx,bottom+16,tw,portrait?38:33,muted);
  c.restore();
  const [sx,sy,sw,sh]=crop;
  const zone=portrait?[38,560,824,832]:[556,136,990,654];
  const factor=Math.min(zone[2]/sw,zone[3]/sh,key==="slope"?3:portrait?2.22:1.94);
  const dw=sw*factor,dh=sh*factor;
  const px=zone[0]+(zone[2]-dw)/2,py=zone[1]+(zone[3]-dh)/2;
  c.save();
  const zoom=1+.014*smooth(age/duration);
  c.translate(px+dw/2,py+dh/2);
  c.scale(zoom,zoom);c.translate(-dw/2,-dh/2);
  c.shadowColor="#14386618";c.shadowBlur=28;c.shadowOffsetY=12;
  box(-6,-6,dw+12,dh+12,16,"white","#cbdaf0",2);
  c.shadowColor="transparent";
  c.save();box(0,0,dw,dh,12);c.clip();
  c.drawImage(frames[key],sx*1.5,sy*1.5,sw*1.5,sh*1.5,0,0,dw,dh);
  c.restore();
  if(focus) {
    const [a,b,d,e]=typeof focus==="string"?shots[focus]:focus;
    const ax=(a-sx)*factor,ay=(b-sy)*factor,aw=d*factor,ah=e*factor;
    const on=smooth(age/.32);
    c.save();c.globalAlpha=on;
    box(ax-4,ay-4,aw+8,ah+8,10,"#166bff0b",blue,3);
    c.restore();
    if(click){
      const q=1-smooth(age/(duration*.65));
      const dx=ax+aw*.61-q*110,dy=ay+ah*.52+q*90;
      const pulse=smooth((age-duration+.54)/.54);
      if (pulse>0) {
        c.save();c.globalAlpha=1-pulse;
        circle(dx,dy,9+pulse*48,"#0e65e830");circle(dx,dy,6+pulse*12,blue);c.restore();
      }
      c.save();c.translate(dx,dy);c.scale(1-pulse*.16,1-pulse*.16);
      c.beginPath();c.moveTo(0,0);c.lineTo(7,36);c.lineTo(15,26);c.lineTo(24,43);
      c.lineTo(32,39);c.lineTo(23,22);c.lineTo(36,21);c.closePath();
      c.strokeStyle="white";c.lineWidth=5;c.stroke();c.fillStyle=ink;c.fill();c.restore();
    }
  }
  c.restore();
  if(note) {
    const mid=zone[0]+zone[2]/2,ny=Math.min(py+dh+66,h-85);
    text(note,mid,ny,portrait?40:33,blue,700,"center");
  }
  for(let k=0;k<count;k++) {
    const len=(w-116)/count;
    box(58+len*k,h-46,len-9,7,3,k<index?"#1165db":"#d1def1");
  }
}

async function encode(portrait) {
  const w=portrait?900:1600,h=portrait?1600:900;
  const canvas=createCanvas(w,h),ctx=canvas.getContext("2d");
  const target=path.join(asset,portrait?"FigureCheck-Vertical-3.mp4":"FigureCheck-Promo-3.mp4");
  if(!portrait){
    render(ctx,false,4.7);
    fs.writeFileSync(path.join(asset,"FigureCheck-Cover-3.jpg"),canvas.toBuffer("image/jpeg",93));
  }
  if(process.argv.includes("--preview")) {
    const sw=portrait?215:364,sh=portrait?382:205;
    const sheet=createCanvas(sw*4,sh*4),c=sheet.getContext("2d");
    [4,8,15,22,25,27,33,38,42,46,53,57,64,71,77,83].forEach((t,i)=>{
      render(ctx,portrait,t);
      c.drawImage(canvas,i%4*sw,Math.floor(i/4)*sh,sw,sh);
    });
    fs.writeFileSync(path.join(output,portrait?"phone.jpg":"wide.jpg"),sheet.toBuffer("image/jpeg",92));
    return;
  }
  const p=spawn("ffmpeg",["-hide_banner","-loglevel","error","-y","-nostdin","-f","rawvideo",
    "-pix_fmt","rgba","-s",w+"x"+h,"-r",String(FPS),"-i","pipe:0",
    "-i",score,"-map","0:v:0","-map","1:a:0","-c:a","copy",
    "-c:v","libx264","-threads","4","-g",String(2*FPS),"-preset","veryfast","-crf","18",
    "-pix_fmt","yuv420p","-movflags","+faststart","-t",String(seconds),target],
    {stdio:["pipe","ignore","inherit"],windowsHide:true});
  const end=once(p,"close");
  try {
    for(let k=0;k<FPS*seconds;k++){
      render(ctx,portrait,k/FPS);
      if(!p.stdin.write(Buffer.from(canvas.data()))) await once(p.stdin,"drain");
    }
  } finally {p.stdin.end();}
  if ((await end)[0]) throw Error("Could not encode "+target);
  execFileSync("ffmpeg",["-v","error","-xerror","-i",target,"-f","null","-"],{windowsHide:true});
  console.log(path.basename(target),fs.statSync(target).size);
}
(async()=>{
  frames.logo=await loadImage(path.join(root,"favicon.png"));
  for(const key of new Set(scenes.map(scene=>scene[1]))) frames[key]=await loadImage(path.join(output,key+".png"));
  await encode(false);
  await encode(true);
})().catch(error=>{console.error(error);process.exitCode=1;});
