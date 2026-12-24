import fs from 'node:fs'
const model = JSON.parse(fs.readFileSync('work/scene.json','utf8'))
const {origin:[east,,south],extents:[w,h],roads,boxes,paths} = model
const scale = 8192/9000
const center = [(4500+east)*scale,(4500+south)*scale]
const x0 = Math.floor((center[0]-w*scale)/4)*4
const y0 = Math.floor((center[1]-h*scale)/4)*4
const W = Math.ceil((center[0]+w*scale-x0)/4)*4
const H = Math.ceil((center[1]+h*scale-y0)/4)*4
const pixels = new Uint32Array(W*H)
const color = c=>parseInt(c,16)
const rot=Math.PI/6,cs=Math.cos(rot),sn=Math.sin(rot)
const project=(x,y)=>[x*cs-y*sn-model.reduce[0],x*sn+y*cs-model.reduce[1]]
function drawBox(x,y,sx,sy,a,c,raw=false) {
    if(!raw){
        const point=project(x,y)
        x=point[0]
        y=point[1]
        a+=rot
    }
    const cx=center[0]-x0+x*scale,cy=center[1]-y0-y*scale
    const u=Math.cos(a),v=Math.sin(a)
    const w=sx*scale/2, h=sy*scale/2
    const dx=Math.abs(u*w)+Math.abs(v*h)
    const dy=Math.abs(v*w)+Math.abs(u*h)
    for(let i=Math.max(0,Math.floor(cy-dy));i<Math.min(H,cy+dy);i++){
        for(let j=Math.max(0,Math.floor(cx-dx));j<Math.min(W,cx+dx);j++){
            const l=j+.5-cx,d=i+.5-cy
            if(Math.abs(l*u-d*v)<=w&&Math.abs(l*v+d*u)<=h)pixels[i*W+j]=c
        }
    }
}
function line(pts,size,ink) {
    for(let i=1;i<pts.length;i++){
        const [x,y]=pts[i-1],[u,v]=pts[i],d=Math.hypot(u-x,v-y)
        drawBox((u+x)/2,(v+y)/2,d+Math.min(1.7,size*.36),size,Math.atan2(v-y,u-x),ink)
    }
}
pixels.fill(color('3f5f3d'))
drawBox(0,0,w*2-10,h*2-10,0,color('789262'),true)
drawBox(0,0,w*2-28,h*2-28,0,color('678357'),true)
for(const [kind,x,y,z,sx,sy,sz,a] of boxes){
    if(kind==='parking'||kind==='garden'||kind==='walk'&&sx>40)drawBox(x,y,sx,sy,a,color(({parking:'929797',garden:'95a466',walk:'a7ac9f'})[kind]))
}
for(const wood of model.thickets||[])shape(wood,0,0,color('4d6b42'))
for(const [id,p,car] of paths)line(p,car?5.8:1.75,color(car?'85888a':'b9bca6'))
for(const [kind,x,y,z,sx,sy,sz,a] of boxes) {
    if(['tree','canopy','shrub','birch','linden','spruce'].includes(kind))drawBox(x,y,sx*.82,sy*.82,a,color('405f3b'))
    if(kind!=='roof')continue
    drawBox(x+2.3,y-3,sx+3,sy+3,a,color('45574b'))
    drawBox(x,y,sx+2.2,sy+2.2,a,color('616564'))
    drawBox(x,y,sx,sy,a,color('cbd1cb'))
    if(sx>7&&sy>7)drawBox(x,y,sx-4,sy-4,a,color('a6aeac'))
}
function shape(points,dx,dy,ink){
    const p=points.map(([x,y])=>project(x+dx,y+dy)).map(([x,y])=>[center[0]-x0+x*scale,center[1]-y0-y*scale])
    const ys=p.map(q=>q[1])
    for(let i=Math.max(0,Math.floor(Math.min(...ys)));i<Math.min(H,Math.ceil(Math.max(...ys)));i++){
        const xs=[],y=i+.5
        for(let j=1;j<p.length;j++){
            const [a,b]=p[j-1],[u,v]=p[j]
            if((b>y)!==(v>y))xs.push(a+(u-a)*(y-b)/(v-b))
        }
        xs.sort((a,b)=>a-b)
        for(let j=1;j<xs.length;j+=2){
            const l=Math.max(0,Math.round(xs[j-1])),r=Math.min(W,Math.round(xs[j]))
            if(l<r)pixels.fill(ink,i*W+l,i*W+r)
        }
    }
}
shape(model.parkingEssen.outline,0,0,color('979996'))
for (const [x,y] of model.parkingEssen.slots)drawBox(x,y,4.2,1.9,-.528,color('c1c6c3'))
for(const building of model.buildings){
    if(!building.outline)continue
    shape(building.outline,3,-4,color('475443'))
    line(building.outline,2.1,color('52575b'))
    shape(building.outline,0,0,color(building.floors>=5?'cbd1cb':'afb9b5'))
    line(building.outline,1.3,color('dee0dc'))
}
for(const route of model.walks || [])if(!route.id.startsWith('W-'))line(route.p,2.1,color('c9ccaa'))
for(const fill of [false,true]){
    for(const r of [...roads.slice(4),...roads.slice(0,2)])line(r.p,r.width+(r.median||0)+(fill?0:3.3),color(fill?'52595e':'d1d6ca'))
}
for(const r of roads.slice(0,2))line(r.p,1.05,color('8d9898'))
for(const x of [-48.2,42.85])drawBox(x,2.55,3.8,50,0,color('e6dec4'))
drawBox(1,2.55,38,51,0,color('384446'))
for(const r of roads.slice(2,4)){
    line(r.p,r.width+3.5,color('dde2d8'))
    line(r.p,r.width,color('52595e'))
    line(r.p,1.05,color('939a9b'))
}
for(const r of roads)if(r.median)line(r.p,r.median,color('94ae7e'))
for(const outline of model.junctionContours || [])shape(outline,0,0,color('52595e'))
for(const route of model.exam||[])line(route.line,6.4,color('e2572b'))
for(const route of model.tram)line(route,1.7,color('908477'))
for(const stop of model.transport.stops)drawBox(...stop.point,5.75,5.75,0,color('356590'))
for(const q of model.lamps||[]){
    const [x,y]=q.xyz
    drawBox(x,y,6,6,0,color('efe9ce'))
    drawBox(x,y,4,4,0,color('bb5143'))
}
const rgb=v=>[v>>16&255,v>>8&255,v&255]
const rgb565=([r,g,b])=>Math.round(r*31/255)<<11|Math.round(g*63/255)<<5|Math.round(b*31/255)
const expand=v=>[(v>>11)*255/31,(v>>5&63)*255/63,(v&31)*255/31]
const sqDist=(x,y)=>(x[0]-y[0])**2+(x[1]-y[1])**2+(x[2]-y[2])**2
const mix=(x,y)=>x.map((v,i)=>(2*v+y[i])/3)
const buf=Buffer.alloc(W*H/2)
let off=0
for(let y=0;y<H;y+=4)for(let x=0;x<W;x+=4){
    const block=Array.from({length:16},(_,i)=>pixels[(y+(i>>2))*W+x+i%4])
    const colors=Array.from(new Set(block)).map(rgb)
    let pair=[colors[0],colors[0]],distance=0
    for(const a of colors)for(const b of colors){
        const d=sqDist(a,b)
        if(d>distance){distance=d;pair=[a,b]}
    }
    let [a,b]=pair.map(rgb565).sort((a,b)=>b-a)
    if(a===b){if(a<65535)a++;else b--}
    const u=expand(a),v=expand(b),palette=[u,v,mix(u,v),mix(v,u)]
    let bits=0
    for(let p=0;p<16;p++){
        const z=rgb(block[p])
        let best=0,score=Infinity
        for(let k=0;k<4;k++){
            const d=sqDist(z,palette[k])
            if(d<score){score=d;best=k}
        }
        bits|=best<<(2*p)
    }
    buf.writeUInt16LE(a,off)
    buf.writeUInt16LE(b,off+2)
    buf.writeUInt32LE(bits>>>0,off+4)
    off+=8
}
fs.writeFileSync('work/carto.bin',buf)
fs.writeFileSync('work/carto.json',JSON.stringify({x0,y0,W,H,center,scale}))
console.log('BC1',W,H,x0,y0,buf.length)
