import * as T from 'three'
async function mount(){
 const {pose,assets,batches,boxes,lamps,night}=JSON.parse(document.querySelector('#data').textContent)
 const [x0,y0,z0,tx,ty,tz,fov]=pose
 const place=(x,y,z)=>new T.Vector3(x-x0,z,y0-y)
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(fov*.661,1440/810,.25,6000)
 const r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
 r.setSize(1440,810)
 r.shadowMap.enabled=true
 r.shadowMap.type=T.PCFShadowMap
 document.body.appendChild(r.domElement)
 camera.position.set(0,z0,0)
 camera.lookAt(place(tx,ty,tz))
 const sky=new T.Mesh(new T.SphereGeometry(5200,28,14),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,vertexShader:"varying vec3 p; void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",fragmentShader:'varying vec3 p;void main(){float v=clamp(normalize(p).y*1.6,0.,1.);gl_FragColor=vec4(mix('+(night?'vec3(.05,.06,.10),vec3(.01,.015,.04)':'vec3(.81,.87,.94),vec3(.30,.58,.86)')+',sqrt(v)),1.);}'}))
 const dome=new T.Scene()
 dome.add(sky.clone())
 const pmrem=new T.PMREMGenerator(r)
 scene.environment=pmrem.fromScene(dome,0,1,6000).texture
 scene.environmentIntensity=.42
 scene.add(sky)
 scene.fog=new T.FogExp2(night?0x0b0e16:0xc3cfde,.00042)
 scene.add(new T.HemisphereLight(0xfffaf3,0xbbc5d6,night?.12:1.45))
 const sun=new T.DirectionalLight(0xffecd4,night?.05:2.5)
 const aim=place(tx,ty,7)
 if(aim.length()>110)aim.setLength(110)
 sun.target.position.copy(aim)
 sun.position.copy(aim).add(new T.Vector3(-202,330,210))
 sun.castShadow=true
 Object.assign(sun.shadow.camera,{left:-194,right:194,top:194,bottom:-194,near:1,far:940})
 sun.shadow.camera.updateProjectionMatrix()
 sun.shadow.mapSize.set(2048,2048)
 sun.shadow.bias=-.00014
 sun.shadow.normalBias=.09
 scene.add(sun,sun.target)
 const material={}
 const load=async(name,src,color)=>{
  const map=await new T.TextureLoader().loadAsync(src)
  if(color)map.colorSpace=T.SRGBColorSpace
  map.wrapS=map.wrapT=T.RepeatWrapping
  map.anisotropy=8
  map.flipY=false
  const factor=name.endsWith('Pavers')?5.8:1
  map.repeat.set(factor,factor)
  return map
 }
 await Promise.all(Object.entries(assets).map(async([name,[src,relief,mask,lit]])=>{
  const look={map:await load(name,src,true),roughness:.89,side:T.DoubleSide}
  if(relief){
   look.normalMap=await load(name,relief)
   look.roughnessMap=look.metalnessMap=await load(name,mask)
   look.roughness=look.metalness=1
   if(night){look.emissiveMap=await load(name,lit,true);look.emissive=new T.Color(1,1,1);look.emissiveIntensity=1.3}
  }
  const m=new T.MeshStandardMaterial(look)
  if(relief)m.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <metalnessmap_fragment>','float metalnessFactor=metalness*texture2D(metalnessMap,vMetalnessMapUv).r;')}
  material[name]=m
 }))
 for(const {mat,bytes}of batches){
  const b=atob(bytes)
  const data=new Uint8Array(b.length)
  for(let i=0;i<b.length;i++)data[i]=b.charCodeAt(i)
  const view=new DataView(data.buffer)
  const n=b.length/16
  const pos=new Float32Array(n*3)
  const uv=new Float32Array(n*2)
  const ix=new Uint16Array(n*1.5)
  for(let i=0;i<n;i++){
   for(let j=0;j<3;j++)pos[i*3+j]=view.getFloat32(i*16+4*j,true)
   for(let j=0;j<2;j++)uv[i*2+j]=T.DataUtils.fromHalfFloat(view.getUint16(i*16+12+j*2,true))
   if(i%4===0)ix.set([i,i+1,i+2,i+2,i+1,i+3],i*1.5)
  }
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.BufferAttribute(pos,3))
  geo.setAttribute('uv',new T.BufferAttribute(uv,2))
  geo.setIndex(new T.BufferAttribute(ix,1))
  geo.computeVertexNormals()
  const mesh=new T.Mesh(geo,material[mat])
  mesh.receiveShadow=true
  mesh.castShadow=!['Blacktop','Patch','Pavers','Lawn','lnyConcrete'].some(key=>mat.endsWith(key))
  scene.add(mesh)
 }
 const blocks=[],trees=[],cones=[]
 let seed=873
 const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
 function box(x,y,z,w,l,h,t,c){blocks.push([place(x,y,z),t,w,h,l,c])}
 for(const [role,x,y,z,w,l,h,t]of boxes){
  if(role==='shrub'){
   for(let i=0;i<5;i++){
    const q=(.32+.1*rand())*w
    trees.push([place(x+Math.cos(i*2.4)*w*.22,y+Math.sin(i*2.4)*w*.22,z+h*(.12*rand())),i,q,h*.56,q*.98,new T.Color().setHSL(.24+rand()*.05,.37+rand()*.27,.17+rand()*.097)])
   }
   continue
  }
  if(role==='spruce'){
   box(x,y,z-h*.42,.24,.24,h*.16,t,0x5d4b3b)
   for(let i=0;i<5;i++)cones.push([place(x,y,z-h*.24+h*.155*i),i,w*(.54-.085*i),h*.27,w*(.54-.085*i),new T.Color().setHSL(.33+rand()*.03,.3+rand()*.1,.13+rand()*.05)])
   continue
  }
  if(role==='birch'||role==='linden'){
   const pale=role==='birch'
   box(x,y,z-h*.2,pale?.2:.24,pale?.2:.24,h*.6,t,pale?0xd8d6cd:0x5f5346)
   for(let i=0;i<9;i++){
    const f=i/8,q=(pale?.25:.33)*w*(1-.42*Math.abs(f-.38))
    trees.push([place(x+Math.cos(i*2.4)*w*.17,y+Math.sin(i*2.4)*w*.17,z+h*(-.2+.6*f)),i,q,h*(pale?.13:.15),q,new T.Color().setHSL((pale?.2:.24)+rand()*.04,.34+rand()*.16,(pale?.25:.19)+rand()*.08)])
   }
   continue
  }
  if(role==='tree'||role==='canopy'){
   box(x,y,z-h*.21,.19,.19,h*.63,t,0x645443)
   for(let i=0;i<8;i++){
    const q=(.18+.115*rand())*w
    trees.push([place(x+Math.cos(i*2.4)*w*.21*rand(),y+Math.sin(i*2.4)*w*.21*rand(),z+h*(.029+.26*rand())),i,q,q*1.16,q*.92,new T.Color().setHSL(.198+rand()*.067,.3+rand()*.21,.19+rand()*.086)])
   }
   continue
  }
  if(role==='streetlight'){
   box(x,y,z,.135,.135,h,t,0x656c71)
   box(x+.47*w*Math.cos(t),y+.47*w*Math.sin(t),z+h*.49,w,.11,.08,t,0x586165)
   box(x+.90*w*Math.cos(t),y+.90*w*Math.sin(t),z+h*.48,.86,.27,.15,t,0x505963)
   continue
  }
  if(['pole','rail','concrete','curb','steps'].includes(role)){box(x,y,z,w,l,h,t,role==='concrete'?0xb3b4b1:0x747778);continue}
  if(role==='skip'){box(x,y,z,w,l,h*.84,t,0x3f6b45);continue}
  if(role.startsWith('kiosk')){box(x,y,z,w,l,h,t,0xb9563c);box(x,y,z+h*.12,w*.86,l*1.02,h*.3,t,0x2a3440);continue}
  if(role==='yardlamp'){box(x,y,z,.11,.11,h,t,0x3c4247);box(x,y,z+h*.47,.42,.42,.34,t,0xe9e6d8);continue}
  if(role==='stop'){box(x,y,z+h*.5,w,l,.12,t,0x50687b);continue}
  if(['aheadRight','transit','crossing','keepRight','mustRight','parkingSign','circleSign','priority','signalWarn','noentry','yield'].includes(role)||role.startsWith('speed')){
   box(x,y,z,w,l,h,t,role==='priority'?0xffc72d:role==='yield'||role==='signalWarn'||role.startsWith('speed')?0xf9f8f2:0x1b6296)
  }
 }
 for(const {xyz:[x,y,h],yaw}of lamps){
  const a=(90-yaw)*Math.PI/180
  box(x,y,h+1.93,.11,.11,4.14,a,0x41494d)
  box(x,y,h+3.45,.31,.43,1.15,a,0x242829)
 }
 const draw=(items,mesh)=>{
  const o=new T.Object3D()
  const group=new T.InstancedMesh(mesh,new T.MeshStandardMaterial({roughness:1}),items.length)
  items.forEach(([p,t,w,h,l,c],i)=>{
    o.position.copy(p);o.rotation.set(0,t,0);o.scale.set(w,h,l);o.updateMatrix()
    group.setMatrixAt(i,o.matrix);group.setColorAt(i,new T.Color(c))
  })
  group.receiveShadow=true;group.castShadow=true;scene.add(group)
 }
 draw(blocks,new T.BoxGeometry(1,1,1))
 draw(trees,new T.IcosahedronGeometry(1,1))
 draw(cones,new T.ConeGeometry(1,1,9))
 r.render(scene,camera)
 document.body.dataset.ready='true'
}
window.addEventListener('DOMContentLoaded',()=>mount())
