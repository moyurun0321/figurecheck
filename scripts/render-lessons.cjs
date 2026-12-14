// Render four short chapters using the actual controls and sample data captured by record-lessons.cjs.
const {createCanvas,loadImage} = require("@napi-rs/canvas");
const path = require("node:path");
const fs = require("node:fs");
const {spawn,execFileSync} = require("node:child_process");
const {once} = require("node:events");
const root = path.resolve(__dirname,"../src/figurecheck/web/static");
const asset = path.join(root,"lessons");
const output = path.resolve(__dirname,"../output/walkthroughs");
const library = require(path.join(asset,"index.json"));
const FPS = 20, W = 1280, H = 720;
const colors = [
  ["#155ac6","#e7f0ff","#123763"],["#007362","#dcf6f0","#123c3b"],
  ["#b54815","#ffeddf","#4f2a1a"],["#7343bc","#eee9ff","#34225e"],
  ["#0c6286","#dff5fb","#0d3854"],["#b23157","#ffe7ee","#55223a"]
];
// Theme, real frame to preview, compact cover title, optional area in CSS pixels.
const art = {
  "getting-started":[0,5,"Your first|graph",[32,447,482,344]],
  "csv-to-scatter-plot":[4,0,"Open a|CSV file",[0,212,338,308]],
  "select-chart-range":[0,3,"Graph a|selection",[0,210,356,289]],
  "average-trials":[1,4,"Average|trials",[519,200,367,330]],
  "edit-chart-labels":[2,7,"Chart|labels",[986,182,377,260]],
  "first-trend-line":[3,4,"Fit a|line",[188,318,497,352]],
  "inspect-measurements":[1,1,"Find the|row"],
  "save-and-reopen":[4,4,"Save and|reopen",[177,25,315,331]],
  "series-error-bars":[2,7,"Error bars|by series"],
  "split-screen":[5,6,"Split|view",[368,150,658,480]],
  "compare-curve-predictions":[3,6,"Compare|models",[977,563,394,247]],
  "find-and-sort":[4,7,"Sort by|value",[0,206,342,328]],
  "spreadsheet-formulas":[1,3,"Average a|column",[512,207,394,346]],
  "scatter-plots-and-error-bars":[5,8,"Add|error bars"],
  "exporting":[0,5,"Export|as PDF",[1005,190,366,351]],
  "pro-multiple-series":[2,6,"Add a|series",[90,348,448,388]],
  "data-and-series":[4,7,"Color by|group"],
  "spreadsheet-editing":[0,5,"Fill a|series",[0,233,301,374]],
  "better-graphs":[5,1,"Chart|review"],
  "scatter-plot-vs-line-graph":[2,8,"Dots or|lines?"],
  "scientific-axis-labels-and-units":[1,5,"Label|the axes"],
  "standard-deviation-vs-standard-error":[5,5,"SD or|SE?"],
  "uncertainty-calculations":[1,6,"Slope|error"],
  "ib-gradient-uncertainty":[4,4,"IB slope|limits"],
  "logarithmic-axes":[3,6,"Log|scales"],
  "publication-ready-figures":[2,5,"Before|export"],
  "fits-and-statistics":[0,4,"Fit a|curve"],
  "choosing-a-curve-fit":[3,8,"Which|fit?"],
  "interpreting-r-squared-and-correlation":[4,2,"Read|R²"],
  "how-to-read-residual-plot":[2,4,"Read the|gaps"],
  "outliers-and-data-cleaning":[5,5,"Check an|outlier"],
  "comparing-two-groups":[1,7,"Compare|groups"],
  "t-test-vs-mann-whitney":[4,4,"Choose|a test"],
  "saving-work":[3,2,"Save a|project"],
  "cubic-spline-curve-fitting":[0,5,"Cubic|splines"],
  "polynomial-regression-degree":[4,5,"Which|degree?"],
  "fourier-curve-fitting-periodic-data":[3,6,"Fourier|fit"],
  "exponential-vs-power-law-fit":[2,2,"Growth|models"],
  "linear-fit-slope":[4,5,"Read the|slope"],
  "fit-through-origin":[5,3,"Through|zero"],
  "set-fit-slope":[1,5,"Set the|slope"],
  "copy-fit-equation":[2,3,"Copy a|formula"],
  "manual-function":[4,3,"Plot a|formula"],
  "log-log-fit":[3,6,"Power|laws"],
  "gaussian-peak":[1,4,"Gaussian|peak"],
  "sine-period":[2,4,"Sine|waves"],
  "logarithmic-fit":[4,4,"Log|fit"],
  "fit-each-series":[0,9,"Fit each|group"],
  "rename-legend":[2,3,"Legend|labels"],
  "zoom-axis-range":[4,5,"Axis|range"],
  "exclude-outlier-fit":[1,6,"Refit one|series"],
  "missing-fit":[5,5,"Missing|fit?"],
  "pro-axis-functions":[3,3,"Transform|Y values"],
  "pro-combine-columns":[1,2,"Divide|columns"],
  "pro-group-panels":[5,4,"Separate|panels"],
  "pro-paired-comparison":[2,6,"Matched|pairs"],
  "pro-export-statistics":[0,5,"Export|statistics"],
  "pro-residual-trend":[3,5,"Check the|baseline"],
  "pro-fit-label":[4,3,"Name the|fit"]
};
const clamp = x=>Math.max(0,Math.min(x,1));
const ease = x=>clamp(x)**2*(3-2*clamp(x));
const mix = (a,b,t)=>a+(b-a)*t;
const ink = "#192d48";
function rect(c,x,y,w,h,r,fill) {
  c.beginPath(); c.roundRect(x,y,w,h,r);
  if (fill) {c.fillStyle=fill; c.fill();}
}
function text(c,str,x,y,size,weight,color,max=Infinity) {
  do {c.font=weight+" "+size+'px "Segoe UI", Arial';size--;} while(size>12 && c.measureText(str).width>max);
  c.fillStyle=color; c.fillText(str,x,y);
}
function wrap(c,str,x,y,width,size,line,weight,color){
  c.font=weight+" "+size+'px "Segoe UI", Arial';
  let words=[];
  for(const word of str.split(/\s+/)){
    const current=words.concat(word).join(" ");
    if (words.length && c.measureText(current).width>width) {
      text(c,words.join(" "),x,y,size,weight,color,width);
      y+=line; words=[];
    }
    words.push(word);
  }
  text(c,words.join(" "),x,y,size,weight,color,width);
  return y;
}
function pointer(c,x,y,scale) {
  c.save();c.translate(x,y);c.rotate(-.28);c.scale(scale,scale);
  c.shadowColor="#14254255";c.shadowBlur=4;c.shadowOffsetY=2;
  c.beginPath();c.moveTo(0,0);c.lineTo(0,31);c.lineTo(8,24);c.lineTo(13,35);
  c.lineTo(20,32);c.lineTo(15,21);c.lineTo(26,21);c.closePath();
  c.lineWidth=3;c.lineJoin="round";c.strokeStyle="#fff";c.stroke();
  c.shadowBlur=0;c.fillStyle="#12203b";c.fill();c.restore();
}
function frameImage(c,image,region,space,ratio,tint) {
  const [x,y,w,h]=region;
  const [left,top,fullWidth,fullHeight]=space;
  const scale=Math.min(fullWidth/w,fullHeight/h,2.45);
  const width=w*scale,height=h*scale;
  const dx=left+(fullWidth-width)/2,dy=top+(fullHeight-height)/2;
  c.save();
  c.shadowColor=tint+"28";c.shadowBlur=26;c.shadowOffsetY=10;
  rect(c,dx,dy,width,height,13,"white");
  c.shadowBlur=0;c.shadowOffsetY=0;c.strokeStyle=tint+"32";c.lineWidth=1.6;c.stroke();
  c.clip();c.drawImage(image,x*ratio,y*ratio,w*ratio,h*ratio,dx,dy,width,height);
  c.restore();
  return mark=>[dx+(mark[0]-x)*scale,dy+(mark[1]-y)*scale,mark[2]*scale,mark[3]*scale];
}
function cover(logo,frame,entry,ratio){
  const [theme,,heading,crop]=entry,[accent,paper,dark]=colors[theme];
  const canvas=createCanvas(960,540),c=canvas.getContext("2d");
  rect(c,0,0,960,540,0,paper);
  c.drawImage(logo,39,37,52,52);text(c,"FigureCheck",103,77,38,700,dark);
  const [one,two]=heading.split("|");
  text(c,one,40,254,84,700,dark,391);
  text(c,two,40,343,84,700,accent,397);
  const map=frameImage(c,frame.image,crop||frame.focus,[473,45,458,434],ratio,dark);
  if(frame.mark){
    const [x,y,w,h]=map(frame.mark);
    const mx=Math.min(901,Math.max(496,x+w*.79)),my=Math.min(417,Math.max(112,y+h*.68));
    pointer(c,mx,my,1.82);
  }
  for(let i=0;i<4;i++)rect(c,42+i*63,457,53,8,4,i?accent+"59":accent);
  return canvas.toBuffer("image/jpeg",92);
}
function regionFor(frame){
  const [x,y,w,h]=frame.focus;
  const [bx,by,bw,bh]=frame.mark||frame.focus;
  // Always show the entire selected control, including native menus that open upward.
  const l=Math.max(0,Math.min(x,bx-12)),t=Math.max(0,Math.min(y,by-12));
  const r=Math.min(frame.image.width/frame.ratio,Math.max(x+w,bx+bw+12));
  const b=Math.min(frame.image.height/frame.ratio,Math.max(y+h,by+bh+12));
  return [l,t,r-l,b-t];
}
function stage(c,logo,slug,frame,previous,time) {
  const [accent,paper,dark]=colors[art[slug][0]];
  const number=Math.min(3,Math.floor(time/7)),step=library[slug].steps[number];
  const elapsed=time-frame.at;
  const transition=ease(elapsed/.27);
  rect(c,0,0,W,H,0,"#ffffff");
  c.drawImage(logo,42,24,45,45);text(c,"FigureCheck",97,57,31,700,ink);
  text(c,library[slug].title,342,56,26,600,"#3f526a",782);
  text(c,(number+1)+" / 4",1150,58,27,700,accent);
  const total=(W-96-36)/4;
  for (let i=0;i<4;i++) {
    const x=48+i*(total+12);
    rect(c,x,86,total,7,3,"#e6ebf2");
    if (time>7*i)rect(c,x,86,total*clamp(time/7-i),7,3,accent);
  }
  rect(c,455,119,795,570,20,paper);
  function photo(f,t,progress){
    if (!f||progress<=0) return;
    c.save();c.globalAlpha=progress;
    const project=frameImage(c,f.image,regionFor(f),[472,138,760,532],f.ratio,dark);
    if(f.mark){
      const [x,y,w,h]=project(f.mark);
      const a=t-f.at, clickAt=Math.min(.93,f.duration*.61);
      const show=ease((a-.18)/.36);
      const aimX=x+w*(w>120 ? .73 : .55),aimY=y+h*.57;
      c.lineWidth=3.4;c.strokeStyle=accent;
      c.globalAlpha=show*progress;
      rect(c,x-4,y-4,w+8,h+8,Math.min(10,h*.5+3),accent+"0E");c.stroke();
      if(f.action!=="look") {
        const drag=f.action==="drag" && previous?.mark;
        let fromX=aimX+(aimX<884?94:-94),fromY=aimY+(aimY<450?71:-71);
        if (drag) {
          const [ox,oy,ow,oh]=project(previous.mark);
          fromX=ox+ow*.6;fromY=oy+oh*.6;
        }
        const pos=ease(a/clickAt),cx=mix(fromX,aimX,pos),cy=mix(fromY,aimY,pos);
        const pulse=a-clickAt;
        const click=f.action==="click"||f.action==="double";
        const p=click?(f.action==="double"&&pulse>.38?pulse-.38:pulse):1;
        c.globalAlpha=progress;
        if (p>=0 && p<.36) {
          c.beginPath();c.arc(cx,cy,7+25*ease(p/.36),0,Math.PI*2);
          c.strokeStyle=accent;c.lineWidth=4;c.globalAlpha=1-p/.36;c.stroke();
        }
        c.globalAlpha=progress;
        pointer(c,cx,cy,1.03-.2*Math.max(0,1-Math.abs(p-.09)/.1));
      }
    }
    c.restore();
  }
  if (transition<1)photo(previous,time,1-transition);
  photo(frame,time,previous?transition:1);
  c.save();
  const enter=ease((time%7)/.31);
  c.translate(0,9-9*enter);
  text(c,"STEP "+(number+1),46,200,22,700,accent);
  const lower=wrap(c,step.name,44,264,392,45,53,700,dark);
  const last=wrap(c,step.text,46,lower+60,386,29,41,400,ink);
  if(last>666) throw Error(slug+": chapter text overflow");
  if(frame.note) {
    const by=Math.min(659,Math.max(574,last+68));
    c.globalAlpha=transition;
    rect(c,46,by-28,5,34,2,accent);
    text(c,frame.note,62,by,25,700,accent,370);
  }
  c.restore();
}
// Generate an original, quiet 4-bar motif. Each new chord lands on a chapter.
function score(theme,folder){
  const hz=44100,seconds=28;
  const data=new Float32Array(hz*seconds);
  const harmony=[
    [[50,57,61,66],[45,52,61,64],[47,54,62,66],[43,50,59,62]],
    [[48,55,59,64],[52,59,62,67],[45,52,60,64],[41,48,57,60]],
    [[53,60,64,69],[48,55,62,67],[50,57,65,69],[46,53,62,65]]
  ][theme%3];
  const seq=[[1,2,3,1,2,1,3,2],[3,1,2,1,3,2,1,2],[2,1,2,3,1,2,3,1]][Math.floor(theme/2)];
  function note(at,key,amount,length,chime) {
    const omega=2*Math.PI*440*2**((key-69)/12);
    const start=Math.floor(hz*at),end=Math.min(data.length,start+hz*length);
    for(let pos=start;pos<end;pos++){
      const t=(pos-start)/hz,phase=omega*t;
      const env=Math.min(1,t/(chime ? .009 : .095))*Math.exp(-(chime?4.6:1.3)*t/length)*(1-t/length);
      data[pos]+=amount*env*(Math.sin(phase)+.19*Math.sin(2.005*phase)+.06*Math.sin(3*phase));
    }
  }
  for(let bar=0;bar<8;bar++){
    const chord=harmony[bar%4],at=bar*3.5;
    chord.forEach((key,i)=>note(at+i*.043,key-12,.056,3.7,false));
    for(let i=0;i<8;i++){
      if (i===3||i===6||bar===7&&i>3)continue;
      const key=chord[seq[(i+bar%2)%8]]+((i===4||i===2&&bar%2)?12:0);
      note(at+.4375*i,key,.077,1.65,true);
      note(at+.4375*i+.328125,key,.016,.9,true);
    }
  }
  const file=path.join(folder,"bed.pcm"),pcm=Buffer.alloc(data.length*2);
  for(let i=0;i<data.length;i++)pcm.writeInt16LE(Math.round(data[i]*22000*clamp((data.length-i)/hz)),i*2);
  fs.writeFileSync(file,pcm);
  return file;
}
async function render(logo,slug){
  const folder=path.join(output,slug),{ratio,frames}=require(path.join(folder,"story.json"));
  const entry=art[slug];
  if(!frames[entry[1]])throw Error("Missing cover frame: "+slug);
  for (const [i,f] of frames.entries()) {
    f.image=await loadImage(path.join(folder,f.file));
    f.duration=(frames[i+1]?.at??28)-f.at; f.ratio=ratio;
  }
  fs.writeFileSync(path.join(asset,slug+".jpg"),cover(logo,frames[entry[1]],entry,ratio));
  const canvas=createCanvas(W,H),c=canvas.getContext("2d");
  if(process.env.STILLS){
    for(const [i,frame] of frames.entries()){
      stage(c,logo,slug,frame,frames[i-1],frame.at+Math.min(1.25,.8*frame.duration));
      fs.writeFileSync(path.join(folder,"preview"+i+".jpg"),canvas.toBuffer("image/jpeg",89));
    }
    return;
  }
  const bed=score(entry[0],folder);
  const target=path.join(folder,slug+".mp4");
  const processVideo=spawn("ffmpeg",["-hide_banner","-loglevel","error","-y","-nostdin","-f","rawvideo",
    "-pix_fmt","rgba","-s","1280x720","-r",String(FPS),"-i","pipe:0","-f","s16le","-ar","44100","-ac","1","-i",bed,
    "-c:v","libx264","-threads","4","-g",String(7*FPS),"-preset","veryfast","-crf","20","-pix_fmt","yuv420p",
    "-c:a","aac","-b:a","96k","-movflags","+faststart","-t","28",target],
    {stdio:["pipe","ignore","inherit"],windowsHide:true});
  const end=once(processVideo,"close");
  let fi=0;
  try {
    for(let k=0;k<FPS*28;k++){
      const t=k/FPS;
      if(t>=frames[fi+1]?.at)fi++;
      stage(c,logo,slug,frames[fi],frames[fi-1],t);
      if(!processVideo.stdin.write(Buffer.from(canvas.data())))await once(processVideo.stdin,"drain");
    }
  } finally {processVideo.stdin.end();}
  if ((await end)[0]!==0)throw Error("Encoding failed: "+slug);
  execFileSync("ffmpeg",["-v","error","-xerror","-i",target,"-f","null","-"],{windowsHide:true});
  fs.copyFileSync(target,path.join(asset,slug+".mp4"));
}
(async()=>{
  const logo=await loadImage(path.join(root,"favicon.png"));
  const jobs=process.argv.slice(2);
  for(const slug of jobs.length ? jobs : Object.keys(art)) {
    if(!Object.hasOwn(art,slug))throw Error("Unknown lesson");
    await render(logo,slug);
    console.log(slug);
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
