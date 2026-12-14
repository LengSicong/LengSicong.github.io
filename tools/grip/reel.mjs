// Edit the ink original, Cycles renders and the two-camera film on a single
// 48 fps clock. The reveal uses a real rendered camera arc, with no morph.
import { createCanvas, loadImage } from '@napi-rs/canvas';
import { readFileSync, writeFileSync } from 'node:fs';
import { once } from 'node:events';

const W=1224,H=816, canvas=createCanvas(W,H), g=canvas.getContext('2d');
const ink=await loadImage('../../src/assets/wave-ink.png');
const path=readFileSync('rally.csv','utf8').trim().split('\n').slice(1).map(s=>s.split(',').slice(1,3).map(Number));
const paper='#fff', cream='#faf9f4', black='#1d261a';
const id=n=>String(n).padStart(3,'0');
const ease=t=>{const u=Math.min(1,Math.max(0,t));return u*u*(3-2*u)};
const frame=(folder,n)=>loadImage('work/'+folder+'/'+id(n)+'.png');
const rect=(x,y,w,h,r)=>{g.beginPath();g.roundRect(x,y,w,h,r);};
function still(img) {
  g.fillStyle=paper;g.fillRect(0,0,W,H);
  g.drawImage(img,0,0,W,H);
}
function line(x1,y1,x2,y2,color,w) {
  g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);
  g.strokeStyle=color;g.lineWidth=w;g.stroke();
}
// A moving cut uncovers the CAD hand underneath the drawing.
function reveal(under,over,p) {
  if(p<=0)return still(under);
  if(p>=1)return still(over);
  still(under);
  const x=(W+80)*ease(p)-40;
  g.save();
  g.beginPath();g.rect(0,0,x,H);g.clip();still(over);g.restore();
  g.save();
  g.globalAlpha=Math.sin(Math.PI*p);
  const grad=g.createLinearGradient(x,24,x,H-24);
  for(const [stop,color] of [[0,'#7c846600'],[.28,'#747e62'],[.72,'#747e62'],[1,'#7c846600']])grad.addColorStop(stop,color);
  line(x,26,x,H-26,grad,2.2);
  g.restore();
}
function caption(text,x,y) {
  g.font='600 24px "Noto Sans"';g.textAlign='center';g.textBaseline='middle';
  const w=g.measureText(text).width+34;
  g.fillStyle=cream;rect(x-w/2,y-23,w,46,13);g.fill();
  g.fillStyle=black;g.fillText(text,x,y-1);
}
function trace(n,dx,dy,sw,sh,sy,alpha) {
  g.save();g.globalAlpha*=alpha;
  g.beginPath();
  for(const [x,y] of path.slice(14,Math.floor(n/2)+1)){
    g.lineTo(dx+x/1080*sw,dy+(y/1400*1104-sy)*sh);
  }
  g.lineCap='round';g.lineWidth=5;g.strokeStyle='rgba(20,29,14,.29)';g.stroke();
  g.setLineDash([1.2,10]);g.lineWidth=3.8;g.strokeStyle='#fff8dc';g.stroke();
  g.restore();
}
function compare(img,f,n) {
  // Let the two views converge. Slide the seam while following the cork
  // vertically in the second pass, retaining the original aspect ratio.
  const merge=ease((f-299)/32);
  const t=(f-312)/188;
  const span=1116-136*merge, h=722;
  const x=(W-span)/2,y=(H-h)/2-5;
  const gap=6*(1-merge);
  const w=(span-gap)/(2-merge),offset=span-w;
  const sh=w/852,sourceH=h/sh;
  const top=ease((t-.27)/.18)-.72*ease((t-.61)/.18)+.67*ease((t-.83)/.17);
  const sy=Math.max(0,1104-sourceH)*(.93-.93*top);
  const split=.5+.355*Math.cos(2*Math.PI*t);
  const seam=offset+(span-offset*2)*split;
  g.save();rect(x,y,span,h,34);g.clip();
  for(const right of [false,true]){
    const dx=x+(right?offset:0);
    g.save();
    g.beginPath();g.rect(x+(right?seam:0),y,right?span-seam:seam,h);g.clip();
    g.drawImage(img,right?852:0,sy,852,sourceH,dx,y,w,h);
    if(f<299 && n>30)trace(n,dx,y,w,sh,sy,.94*ease((n-30)/8)*(1-ease((n-80)/8)));
    g.restore();
  }
  const mid=x+seam;
  line(mid,y,mid,y+h,cream,5);
  caption('Real',x+64,y+h-46);
  caption('3D',x+span-56,y+h-46);
  if(merge>.01) {
    g.save();g.globalAlpha*=merge;
    const cy=y+h*.5;
    g.fillStyle=cream;g.beginPath();g.arc(mid,cy,32,0,Math.PI*2);g.fill();
    for(const d of [-1,1]){
      line(mid+15*d,cy,mid+7*d,cy-8,black,3.1);
      line(mid+15*d,cy,mid+7*d,cy+8,black,3.1);
    }
    g.restore();
  }
  g.restore();
}
async function render(f) {
  g.resetTransform();g.globalAlpha=1;
  g.fillStyle=paper;g.fillRect(0,0,W,H);
  g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';
  if(f<168){
    if(f<28)still(ink);
    else reveal(ink,await frame('orbit',Math.max(0,f-66)),(f-28)/58);
  }
  if(f>=492){
    const flight=await frame('flight',Math.min(287,Math.max(f-504,0)));
    reveal(flight,ink,(f-764)/51);
  }
  if(f<168 || f>=492) {
    // The forearm leaves the frame at the lower edge of the page.
    const feather=g.createLinearGradient(0,H*.87,0,H*.993);
    feather.addColorStop(0,'#ffffff00');feather.addColorStop(1,paper);
    g.fillStyle=feather;g.fillRect(0,0,W,H);
  }
  if(f>=144 && f<516){
    const n=f<312 ? Math.floor(Math.max(0,f-168)*98/144)
                  : Math.min(97,Math.floor((f-312)*98/188));
    const alpha=ease((f-144)/24)*(1-ease((f-492)/24));
    if(alpha<1) {
      g.fillStyle=paper;g.globalAlpha=alpha;g.fillRect(0,0,W,H);
    }
    compare(await frame('edit',n),f,n);
    g.globalAlpha=1;
  }
}
const drafts=process.argv.slice(2).map(Number);
if(drafts.length){
  for(const f of drafts){
    await render(f);
    writeFileSync('work/v8/cuts/'+id(f)+'.png',canvas.toBuffer('image/png'));
  }
} else {
  for(let f=0;f<816;f++){
    await render(f);
    if(!process.stdout.write(Buffer.from(canvas.data())))await once(process.stdout,'drain');
    if(f%48===0)console.error('second',f/48);
  }
}
