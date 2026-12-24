import fs from 'node:fs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {build} from 'esbuild'
import {chromium} from 'playwright-core'

const profile=process.argv[2]||'Essen'
const views=JSON.parse(fs.readFileSync('../data/views.json','utf8'))
if(!Object.hasOwn(views,profile)||!/^[a-zA-Z0-9_-]+$/.test(profile))throw Error('Unknown view '+profile)
const model=JSON.parse(fs.readFileSync('../work/preview.json','utf8'))
const pose=model.views?.[profile]??views[profile]
if(!pose)throw Error(profile)
const [x0,y0,z0,tx,ty,tz]=pose
const h=Math.hypot(tx-x0,ty-y0),eye=Math.max(1,views[profile][2]-7.2)
const u=(tx-x0)/h,v=(ty-y0)/h
function inside(x,y,r=0,far=645){
 const dx=x-x0,dy=y-y0
 const ahead=dx*u+dy*v
 return ahead+r+eye*2>0&&Math.hypot(dx,dy)<far+r&&Math.abs(dx*v-dy*u)<1.40*(Math.max(0,ahead)+r+1.35*eye)+r
}
const files={'MI_ChelnyCladding':'../work/cladding.png'}
for(const [material,path] of Object.entries(model.images))files[material]='../'+path
const batches=[]
let totals=0
for(const piece of model.batches){
 const [x,y,z]=piece.center
 if(!inside(x,y,Math.hypot(...piece.extent),2900))continue
 const src=fs.readFileSync('../work/preview/'+piece.name+'.bin')
 const pos=4,n=piece.vertices,uv=pos+12*n
 if(src.readUInt32LE(pos-4)!==n)throw Error('mismatch')
 const dst=Buffer.alloc(n*16)
 let idx=0
 for(let j=0;j<n;j+=4){
  const px=x+.01*src.readFloatLE(pos+j*12),py=y-.01*src.readFloatLE(pos+j*12+4)
  const span=.01*Math.max(...[1,2,3].map(i=>Math.hypot(src.readFloatLE(pos+(j+i)*12)-src.readFloatLE(pos+j*12),src.readFloatLE(pos+(j+i)*12+4)-src.readFloatLE(pos+j*12+4))))
  if(!inside(px,py,span,span>2.4?2900:645))continue
  if(span<.7&&Math.hypot(px-x0,py-y0)>215)continue
  for(let i=0;i<4;i++){
   const k=i+j
   dst.writeFloatLE(x+.01*src.readFloatLE(pos+12*k)-x0,idx)
   dst.writeFloatLE(z+.01*src.readFloatLE(pos+12*k+8),idx+4)
   dst.writeFloatLE(y0-y+.01*src.readFloatLE(pos+12*k+4),idx+8)
   src.copy(dst,idx+12,uv+k*8,uv+k*8+4)
   idx+=16
  }
 }
 if(!idx)continue
 totals+=idx/16
 batches.push({mat:piece.material,bytes:dst.subarray(0,idx).toString('base64')})
}
const seen=new Set(batches.map(b=>b.mat))
const link=v=>pathToFileURL(resolve('../'+v)).href
const assets=Object.fromEntries(Object.entries(files).filter(([k])=>seen.has(k)).map(([k,v])=>[k,[link(v.slice(3)),...(model.reliefs?.[k]??[]).map(link)]]))
const night=process.env.CHELNY_NIGHT==='1'
const boxes=model.boxes.filter(([kind,x,y])=>!['asphalt','house','grass','parking','local','walk','subbase'].includes(kind)&&inside(x,y,15))
const lamps=model.lamps.filter(({xyz:[x,y]})=>inside(x,y,12))
console.log('inspect',profile,batches.length,totals,boxes.length)
const script=(await build({entryPoints:['survey.js'],bundle:true,format:'iife',write:false,legalComments:'none',minify:true,target:'es2020'})).outputFiles[0].text
const holder=resolve('../work/survey-'+profile+'.html')
fs.writeFileSync(holder,'<meta charset="utf-8"><style>body{margin:0}canvas{display:block}</style><script type="application/json" id="data">'+JSON.stringify({pose,assets,batches,boxes,lamps,night}).replaceAll('<','\\u003c')+'</script><script>'+script.replaceAll('</script','<\\/script')+'</script>')
let browser
try{
 browser=await chromium.launch({executablePath:process.env.CCD_TEST_CHROME,headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--allow-file-access-from-files']})
 const page=await browser.newPage({viewport:{width:1440,height:810}})
 page.on('pageerror',e=>console.log(e.message))
 page.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,380))})
 await page.goto(pathToFileURL(holder).href,{timeout:85000})
 await page.waitForSelector('body[data-ready=true]',{timeout:80000})
 await page.screenshot({path:'../work/survey-'+profile+'.jpg',type:'jpeg',quality:94})
 console.log('rendered',profile)
}finally{await browser?.close();fs.unlinkSync(holder)}
