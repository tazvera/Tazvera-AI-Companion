/**
 * Time-based emotion envelope controller.
 * Keeps facial expression transitions deterministic and independent of render FPS.
 */
const clamp=(v,min=0,max=1)=>Math.max(min,Math.min(max,Number.isFinite(v)?v:min));
const EASING=Object.freeze({
 linear:t=>t,
 smooth:t=>t*t*(3-2*t),
 cubicOut:t=>1-Math.pow(1-t,3)
});
const DEFAULTS=Object.freeze({neutral:0,warm:0,curious:0,concerned:0,celebrating:0});
export function createEmotionEnvelope(options={}){
 const names=Object.keys(DEFAULTS);
 const duration=Math.max(0,Math.min(10000,Number(options.durationMs)||420));
 const easing=EASING[options.easing]||EASING.smooth;
 let current={...DEFAULTS},from={...DEFAULTS},to={...DEFAULTS};
 let elapsed=0,transitionDuration=duration,revision=0,disposed=false;
 function normalize(input){
  const next={...DEFAULTS};
  if(!input||typeof input!=="object"||Array.isArray(input))return next;
  for(const name of names)if(Number.isFinite(Number(input[name])))next[name]=clamp(Number(input[name]));
  const sum=names.reduce((total,name)=>total+next[name],0);
  if(sum>1)for(const name of names)next[name]/=sum;
  return next;
 }
 function setEmotion(name,weight=1,customDuration=duration){
  if(disposed||!names.includes(name))return false;
  const target={...to};
  for(const key of names)target[key]=key===name?clamp(weight):0;
  return transition(target,customDuration);
 }
 function transition(target,durationMs=duration){
  if(disposed)return false;
  const normalized=normalize(target);
  from={...current};to=normalized;elapsed=0;
  transitionDuration=Math.max(0,Math.min(10000,Number(durationMs)||0));
  if(!transitionDuration){current={...to};from={...to}}
  revision++;return true;
 }
 function update(deltaMs){
  if(disposed)return snapshot();
  const delta=Number(deltaMs);
  if(!Number.isFinite(delta)||delta<=0)return snapshot();
  elapsed=Math.min(transitionDuration,elapsed+Math.min(delta,250));
  const progress=transitionDuration?easing(clamp(elapsed/transitionDuration)):1;
  for(const name of names)current[name]=clamp(from[name]+(to[name]-from[name])*progress);
  if(elapsed>=transitionDuration)current={...to};
  return snapshot();
 }
 function get(name){return names.includes(name)?current[name]:0}
 function snapshot(){return Object.freeze({weights:Object.freeze({...current}),active:names.filter(name=>current[name]>0.001),progress:transitionDuration?clamp(elapsed/transitionDuration):1,revision,disposed})}
 function reset(){if(disposed)return false;current={...DEFAULTS};from={...DEFAULTS};to={...DEFAULTS};elapsed=transitionDuration;revision++;return true}
 function dispose(){if(disposed)return;reset();disposed=true}
 return Object.freeze({setEmotion,transition,update,get,snapshot,reset,dispose});
}
