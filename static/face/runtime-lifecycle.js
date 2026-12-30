/**
 * Idempotent owner for browser listeners, timeouts and runtime disposers.
 * Cleanup is reverse-ordered and continues even if one disposer throws.
 */
export function createAvatarRuntimeLifecycle(environment=globalThis){
 const cleanups=[];const timers=new Set();let disposed=false,cleanupErrors=0;
 function add(disposer){
  if(typeof disposer!=="function")return ()=>false;
  if(disposed){try{disposer()}catch(_){cleanupErrors++}return ()=>false}
  cleanups.push(disposer);
  return ()=>{const index=cleanups.indexOf(disposer);if(index<0)return false;cleanups.splice(index,1);try{disposer()}catch(_){cleanupErrors++}return true};
 }
 function listen(target,type,handler,options){
  if(disposed||!target||typeof target.addEventListener!=="function"||
    typeof target.removeEventListener!=="function"||typeof handler!=="function")return ()=>false;
  target.addEventListener(type,handler,options);
  let active=true;
  return add(()=>{if(!active)return;active=false;target.removeEventListener(type,handler,options)});
 }
 function timeout(callback,delayMs){
  if(disposed||typeof callback!=="function"||
    typeof environment.setTimeout!=="function"||
    typeof environment.clearTimeout!=="function")return null;
  const delay=Math.max(0,Math.min(120000,Number.isFinite(Number(delayMs))?Number(delayMs):0));
  const id=environment.setTimeout(()=>{timers.delete(id);if(!disposed)callback()},delay);
  timers.add(id);return id;
 }
 function clearTimeoutId(id){
  if(id===null||id===undefined||!timers.has(id)||typeof environment.clearTimeout!=="function")return false;
  timers.delete(id);try{environment.clearTimeout(id)}catch(_){cleanupErrors++;return false}return true;
 }
 function dispose(){
  if(disposed)return false;
  disposed=true;
  if(typeof environment.clearTimeout==="function")for(const id of timers){try{environment.clearTimeout(id)}catch(_){cleanupErrors++}}
  timers.clear();
  for(let i=cleanups.length-1;i>=0;i--){try{cleanups[i]()}catch(_){cleanupErrors++}}
  cleanups.length=0;return true;
 }
 function snapshot(){return Object.freeze({disposed,cleanupCount:cleanups.length,pendingTimers:timers.size,cleanupErrors})}
 return Object.freeze({add,listen,timeout,clearTimeout:clearTimeoutId,dispose,snapshot,get disposed(){return disposed}});
}
