/**
 * Deterministic idle-behaviour scheduler for subtle companion micro-actions.
 * Randomness and time are injected so tests and recordings remain reproducible.
 */
const clamp=(v,a,b)=>Math.max(a,Math.min(b,Number.isFinite(Number(v))?Number(v):a));
const DEFAULTS=Object.freeze([
 {id:"soft-blink",weight:5,minGap:1800,maxGap:4200,duration:180},
 {id:"look-away",weight:2,minGap:4200,maxGap:9000,duration:850},
 {id:"breath-accent",weight:4,minGap:2500,maxGap:6000,duration:700},
 {id:"micro-nod",weight:1,minGap:6500,maxGap:12000,duration:500}
]);
export function createIdleScheduler(options={}){
 const random=typeof options.random==="function"?options.random:Math.random;
 const actions=(Array.isArray(options.actions)?options.actions:DEFAULTS).filter(a=>a&&typeof a.id==="string"&&a.id.trim()).map(a=>({
  id:a.id,weight:clamp(a.weight,0,100),minGap:clamp(a.minGap,250,60000),maxGap:clamp(a.maxGap,250,60000),duration:clamp(a.duration,50,10000)
 })).filter(a=>a.weight>0);
 let nextAt=0,lastAt=0,active=null,paused=false,disposed=false,sequence=0;
 const history=new Map();
 function schedule(now=0){
  if(disposed)return null;
  const time=Number.isFinite(now)?Math.max(0,now):0;
  if(paused||!actions.length)return null;
  if(active&&time<active.endsAt)return null;
  if(active){history.set(active.id,time);active=null}
  if(time<nextAt)return null;
  const eligible=actions.filter(a=>time-(history.get(a.id)??-Infinity)>=a.minGap);
  if(!eligible.length){nextAt=time+Math.min(...actions.map(a=>a.minGap));return null}
  const total=eligible.reduce((sum,a)=>sum+a.weight,0);
  let pick=clamp(random(),0,0.999999)*total,chosen=eligible[eligible.length-1];
  for(const item of eligible){pick-=item.weight;if(pick<0){chosen=item;break}}
  const span=Math.max(0,chosen.maxGap-chosen.minGap);
  const delay=chosen.minGap+clamp(random(),0,1)*span;
  active={id:chosen.id,startedAt:time,endsAt:time+chosen.duration,sequence:++sequence};
  lastAt=time;nextAt=time+delay;return Object.freeze({...active});
 }
 function current(now=0){if(!active)return null;if(Number.isFinite(now)&&now>=active.endsAt){history.set(active.id,active.endsAt);active=null;return null}return Object.freeze({...active})}
 function setPaused(value){paused=!!value;if(paused)active=null}
 function reset(){active=null;nextAt=0;lastAt=0;history.clear();sequence=0}
 function snapshot(){return Object.freeze({paused,disposed,nextAt,lastAt,sequence,active:active?Object.freeze({...active}):null,historySize:history.size})}
 function dispose(){if(disposed)return;reset();disposed=true;paused=true}
 return Object.freeze({schedule,current,setPaused,reset,snapshot,dispose});
}
