import {decompress} from 'ooz-wasm'
import fs from 'node:fs'
const data=fs.readFileSync(0)
let p=0
while(p<data.length) {
 const n=data.readUInt32LE(p), size=data.readUInt32LE(p+4)
 p+=8
 if(n>data.length-p||size>16777216)throw Error('Block bounds')
 process.stdout.write(decompress(data.subarray(p,p+n),size))
 p+=n
}
