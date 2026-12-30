/**
 * Named gaze-target manager with priority, expiry and safe coordinate bounds.
 * A renderer may read the current target without taking ownership of input events.
 */
const clamp=(v,min,max)=>Math.max(min,Math.min(max,Number.isFinite(Number(v))?Number(v):0));
export function createGazeTargets(options={}){
 const limit=Math.max(1,Math.min(32,Math.floor(Number(options.maxTargets)||8)));
 const defaultTtl=Math.max(100,Math.min(30000,Number(options.defaultTtlMs)||5000));
 const targets=new Map();let active=null,disposed=false,revision=0;
 function set(id,point={},settings={}){
  if(disposed||typeof id!=="string"||!id.trim())return false;
  if(!targets.has(id)&&targets.size>=limit)return false;
  const x=clamp(point.x,-1,1),y=clamp(point.y,-1,1);
  const priority=clamp(settings.priority??0,-100,100);
  const ttl=clamp(settings.ttlMs??defaultTtl,100,30000);
  const now=Number.isFinite(settings.nowMs)?settings.nowMs:Date.now();
  targets.set(id,{id,x,y,priority,expiresAt:now+ttl,createdAt:now});
  revision++;return true;
 }
 function remove(id){const removed=targets.delete(id);if(removed){if(active===id)active=null;revision++}return removed}
 function clear(){targets.clear();active=null;revision++}
 function resolve(nowMs=Date.now()){
  if(disposed)return null;
  const now=Number.isFinite(nowMs)?nowMs:Date.now();
  for(const [id,item] of targets)if(item.expiresAt<=now){targets.delete(id);if(active===id)active=null;revision++}
  let winner=null;
  for(const item of targets.values())if(!winner||item.priority>winner.priority||(item.priority===winner.priority&&item.createdAt>winner.createdAt))winner=item;
  active=winner?winner.id:null;
  return winner?Object.freeze({id:winner.id,x:winner.x,y:winner.y,priority:winner.priority,expiresAt:winner.expiresAt}):null;
 }
 function snapshot(){return Object.freeze({size:targets.size,active,ids:Object.freeze(Array.from(targets.keys())),revision,disposed})}
 function dispose(){if(disposed)return;clear();disposed=true}
 return Object.freeze({set,remove,clear,resolve,snapshot,dispose});
}
