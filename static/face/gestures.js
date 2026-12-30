/** Conversation-aware hand motion with a bounded priority gesture queue. */
import {createGestureQueue} from './gesture-queue.js';
export function createGestures(man, poseLayer = null, options = {}){
 const queue=createGestureQueue({capacity:options.capacity??12,maxDurationMs:options.maxDurationMs??2400});
 let speaking=false,phase=0,weight=0,left=null,right=null,disposed=false;
 man.traverse(n=>{if(!n.isBone)return;const name=n.name.replace(/[^a-z0-9]/gi,'').toLowerCase();if(!left&&(/lefthand$/.test(name)||/handl$/.test(name)||name==='hand_l'))left=n;if(!right&&(/righthand$/.test(name)||/handr$/.test(name)||name==='hand_r'))right=n});
 const clamp=(v,a,b)=>Math.max(a,Math.min(b,Number.isFinite(Number(v))?Number(v):a));
 function setSpeaking(value){if(disposed)return; speaking=!!value}
 function enqueue(type,settings={}){if(disposed)return false;return queue.enqueue({type,priority:settings.priority??0,durationMs:settings.durationMs??700,nowMs:performance.now()})}
 function add(bone,axis,value){if(!bone)return;if(poseLayer)poseLayer.addChannel('gesture',bone,axis,value,1,8);else bone.rotation[axis]+=value}
 function update(dt){
  if(disposed)return;
  const d=clamp(dt,0,.05);phase+=d;
  weight+=( (speaking?1:0)-weight)*(1-Math.exp(-d*2.4));
  const wave=Math.sin(phase*2.1)*weight*.035;
  if(left)add(left,'z',wave);
  if(right)add(right,'z',-Math.sin(phase*2.1+1.1)*weight*.035);
  const now=performance.now();queue.tick(now);
  let active=queue.snapshot().active;
  if(!active)active=queue.startNext(now);
  if(!active)return;
  const progress=clamp((now-active.startedAt)/Math.max(1,active.durationMs),0,1);
  const envelope=Math.sin(Math.PI*progress);
  switch(active.type){
   case 'small-wave':if(right){add(right,'z',envelope*.22);add(right,'x',envelope*.035)}break;
   case 'open-palm':if(right){add(right,'x',envelope*.12);add(right,'z',-envelope*.08)}break;
   case 'thinking-pose':if(left){add(left,'z',-envelope*.1);add(left,'x',envelope*.06)}break;
   case 'welcome':if(left)add(left,'z',envelope*.12);if(right)add(right,'z',-envelope*.12);break;
   case 'nod':if(left)add(left,'x',envelope*.015);break;
  }
 }
 function dispose(){if(disposed)return;disposed=true;queue.dispose();speaking=false;weight=0}
 return Object.freeze({setSpeaking,enqueue,update,dispose,get speaking(){return speaking},get queued(){return queue.snapshot().queued}});
}
