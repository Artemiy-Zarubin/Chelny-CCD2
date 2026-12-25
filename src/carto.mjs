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
pixels.fill(color('3f5232'))
for(const [kind,x,y,z,sx,sy,sz,a] of boxes){
    if(kind==='parking'||kind==='garden'||kind==='walk'&&sx>40)drawBox(x,y,sx,sy,a,color(({parking:'8c8f8f',garden:'5d6a3c',walk:'9c9f98'})[kind]))
}
for(const wood of model.thickets||[])shape(wood,0,0,color('2f4626'))
for(const [id,p,car] of paths)line(p,car?5.8:1.75,color(car?'8b8e8d':'8f9179'))
for(const [kind,x,y,z,sx,sy,sz,a] of boxes) {
    if(['tree','canopy','shrub','birch','linden','spruce'].includes(kind))drawBox(x,y,sx*.82,sy*.82,a,color('33502b'))
    if(kind!=='roof')continue
    drawBox(x+2.3,y-3,sx+3,sy+3,a,color('36442f'))
    drawBox(x,y,sx+2.2,sy+2.2,a,color('8f9291'))
    drawBox(x,y,sx,sy,a,color('d9dbd9'))
    if(sx>7&&sy>7)drawBox(x,y,sx-4,sy-4,a,color('c6c9c7'))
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
shape(model.parkingEssen.outline,0,0,color('8c8f8f'))
for (const [x,y] of model.parkingEssen.slots)drawBox(x,y,4.2,1.9,-.528,color('c1c6c3'))
for(const building of model.buildings){
    if(!building.outline)continue
    shape(building.outline,3,-4,color('36442f'))
    line(building.outline,1.6,color('a9acaa'))
    shape(building.outline,0,0,color(building.floors>=5?'dcdedc':'c3c7c5'))
}
for(const route of model.walks || [])if(!route.id.startsWith('W-'))line(route.p,2.1,color('a5a68f'))
for(const fill of [false,true]){
    for(const r of [...roads.slice(4),...roads.slice(0,2)])line(r.p,r.width+(r.median||0)+(fill?0:3.3),color(fill?'8d9192':'c4c7c5'))
}
for(const r of roads.slice(0,2))line(r.p,1.05,color('c9cccb'))
for(const x of [-48.2,42.85])drawBox(x,2.55,3.8,50,0,color('e6dec4'))
drawBox(1,2.55,38,51,0,color('384446'))
for(const r of roads.slice(2,4)){
    line(r.p,r.width+3.5,color('c4c7c5'))
    line(r.p,r.width,color('8d9192'))
    line(r.p,1.05,color('c9cccb'))
}
for(const r of roads)if(r.median)line(r.p,r.median,color('4c6038'))
for(const outline of model.junctionContours || [])shape(outline,0,0,color('8d9192'))
for(const route of model.exam||[])line(route.line,3.4,color('d9713c'))
for(const route of model.tram)line(route,1.7,color('908477'))
for(const stop of model.transport.stops)drawBox(...stop.point,5.75,5.75,0,color('356590'))
for(const q of model.lamps||[]){
    const [x,y]=q.xyz
    drawBox(x,y,6,6,0,color('efe9ce'))
    drawBox(x,y,4,4,0,color('bb5143'))
}
const buf=Buffer.alloc(W*H*3)
for(let i=0,k=0;i<pixels.length;i++,k+=3){
    const v=pixels[i]
    buf[k]=v>>16&255
    buf[k+1]=v>>8&255
    buf[k+2]=v&255
}
fs.writeFileSync('work/carto.rgb',buf)
fs.writeFileSync('work/carto.json',JSON.stringify({x0,y0,W,H,center,scale}))
console.log('Plan',W,H,x0,y0,buf.length)
