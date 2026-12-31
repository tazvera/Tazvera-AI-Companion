/**
 * Bounded, privacy-safe runtime event recorder for avatar diagnostics.
 * Records event metadata only; it deliberately rejects free-form payload text.
 */
const LEVELS=new Set(["debug","info","warn","error"]);
const TYPES=new Set(["frame-drop","asset-load","asset-error","state-change","gesture","viseme","context-loss","context-restore"]);
const clamp=(v,a,b)=>Math.max(a,Math.min(b,Number.isFinite(Number(v))?Number(v):a));
export function createAvatarEventBuffer(options={}){
 const capacity=Math.floor(clamp(options.capacity??128,8,2048));
 const events=new Array(capacity);let start=0,size=0,sequence=0,dropped=0,disposed=false;
 function record(type,level="info",meta={}){
  if(disposed||!TYPES.has(type)||!LEVELS.has(level))return false;
  const details=meta&&typeof meta==="object"&&!Array.isArray(meta)?meta:{};
  const item={id:++sequence,type,level,at:Number.isFinite(details.at)?details.at:Date.now()};
  for(const key of ["durationMs","count","value"]){
   if(Number.isFinite(details[key]))item[key]=clamp(details[key],0,600000);
  }
  if(size===capacity){events[start]=item;start=(start+1)%capacity;dropped++}
  else{events[(start+size)%capacity]=item;size++}
  return true;
 }
 function read(filter={}){
  const criteria=filter&&typeof filter==="object"&&!Array.isArray(filter)?filter:{};
  const level=LEVELS.has(criteria.level)?criteria.level:null;
  const type=TYPES.has(criteria.type)?criteria.type:null;
  const after=Number.isFinite(criteria.afterId)?criteria.afterId:-Infinity;
  const result=[];
  for(let i=0;i<size;i++){
   const item=events[(start+i)%capacity];
   if(item.id>after&&(!level||item.level===level)&&(!type||item.type===type))result.push(Object.freeze({...item}));
  }
  return Object.freeze(result);
 }
 function clear(){events.fill(undefined);start=0;size=0}
 function stats(){return Object.freeze({capacity,size,dropped,sequence,disposed})}
 function dispose(){if(disposed)return;clear();disposed=true}
 return Object.freeze({record,read,clear,stats,dispose});
}
