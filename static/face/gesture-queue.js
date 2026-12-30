/**
 * Priority gesture queue for explicit conversational cues.
 * Queue length, payload shape and playback duration are all bounded.
 */
const clamp=(v,a,b)=>Math.max(a,Math.min(b,Number.isFinite(Number(v))?Number(v):a));
const ALLOWED=new Set(["nod","small-wave","open-palm","thinking-pose","welcome"]);
export function createGestureQueue(options={}){
 const capacity=Math.floor(clamp(options.capacity??12,1,64));
 const maxDuration=clamp(options.maxDurationMs??2400,100,10000);
 const maxAge=clamp(options.maxAgeMs??15000,100,120000);
 const queue=[];let active=null,sequence=0,disposed=false;
 function enqueue(cue={}){
  if(disposed||!cue||typeof cue!=="object"||!ALLOWED.has(cue.type))return false;
  const item={id:++sequence,type:cue.type,priority:clamp(cue.priority??0,-10,10),durationMs:clamp(cue.durationMs??700,100,maxDuration),createdAt:Number.isFinite(cue.nowMs)?Math.max(0,cue.nowMs):Date.now()};
  if(queue.length>=capacity){
   let weakest=0;
   for(let i=1;i<queue.length;i++)if(queue[i].priority<queue[weakest].priority)weakest=i;
   if(queue[weakest].priority>=item.priority)return false;
   queue.splice(weakest,1);
  }
  queue.push(item);return true;
 }
 function startNext(nowMs=Date.now()){
  if(disposed||active)return null;
  const time=Number.isFinite(nowMs)?Math.max(0,nowMs):Date.now();
  for(let i=queue.length-1;i>=0;i--)if(time-queue[i].createdAt>maxAge)queue.splice(i,1);
  if(!queue.length)return null;
  queue.sort((a,b)=>b.priority-a.priority||a.id-b.id);
  const item=queue.shift();
  active={...item,startedAt:time,endsAt:time+item.durationMs};
  return Object.freeze({...active});
 }
 function finish(id){if(!active||id!==active.id)return false;active=null;return true}
 function cancel(id){if(active&&active.id===id){active=null;return true}const index=queue.findIndex(item=>item.id===id);if(index<0)return false;queue.splice(index,1);return true}
 function tick(nowMs=Date.now()){
  if(!active||!Number.isFinite(nowMs)||nowMs<active.endsAt)return false;
  active=null;return true;
 }
 function clear(){queue.length=0;active=null}
 function snapshot(){return Object.freeze({queued:queue.length,active:active?Object.freeze({...active}):null,sequence,disposed})}
 function dispose(){if(disposed)return;clear();disposed=true}
 return Object.freeze({enqueue,startNext,finish,cancel,tick,clear,snapshot,dispose});
}
