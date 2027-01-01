/**
 * Owns GLTF animation actions and cross-fades without leaking stale listeners.
 */
export function createAnimationController(mixer,clips,THREE,options={}){
 if(!mixer||typeof mixer.clipAction!=="function")throw new TypeError("animation controller requires an AnimationMixer");
 if(!THREE||typeof THREE.LoopRepeat!=="number")throw new TypeError("animation controller requires THREE loop constants");
 const actions=new Map(),durations=new Map();
 let current=null,currentName="",disposed=false,transition=0;
 function onFinished(event){
  if(disposed||!event||event.action!==current)return;
  const finishedName=currentName;
  current=null;currentName="";
  if(typeof options.onFinished==="function"){
   try{options.onFinished(finishedName,event)}catch(_){}
  }
 }
 if(typeof mixer.addEventListener==="function")mixer.addEventListener("finished",onFinished);
 const fade=Number.isFinite(options.fadeSeconds)?Math.max(0,Math.min(2,options.fadeSeconds)):.35;
 const defaultName=typeof options.defaultName==="string"?options.defaultName:"idle_breathe";
 for(const clip of Array.isArray(clips)?clips:[]){
  if(!clip||typeof clip.name!=="string"||!clip.name||actions.has(clip.name))continue;
  const action=mixer.clipAction(clip);
  if(!action)continue;
  actions.set(clip.name,action);
  durations.set(clip.name,Number.isFinite(clip.duration)?Math.max(0,clip.duration):0);
 }
 function has(name){return !disposed&&actions.has(name)}
 function play(name,settings={}){
  if(disposed)return false;
  const next=actions.get(name);
  if(!next)return false;
  if(current===next&&current.isRunning())return true;
  const once=settings.once===true;
  const duration=Number.isFinite(settings.fadeSeconds)?Math.max(0,Math.min(2,settings.fadeSeconds)):fade;
  next.reset();
  next.enabled=true;
  next.setEffectiveTimeScale(Number.isFinite(settings.timeScale)?Math.max(.1,Math.min(3,settings.timeScale)):1);
  next.setLoop(once?THREE.LoopOnce:THREE.LoopRepeat,once?1:Infinity);
  next.clampWhenFinished=once;
  if(current&&current!==next){
   current.fadeOut(duration);
  }
  next.fadeIn(duration).play();
  current=next;currentName=name;transition++;
  return true;
 }
 function stop(name){
  if(disposed)return false;
  const action=name?actions.get(name):current;
  if(!action)return false;
  action.stop();
  if(action===current){current=null;currentName=""}
  return true;
 }
 function pause(){if(disposed||!current)return false;current.paused=true;return true}
 function resume(){if(disposed||!current)return false;current.paused=false;return true}
 function update(dt){
  if(disposed)return false;
  const value=Number(dt);
  mixer.update(Number.isFinite(value)?Math.max(0,Math.min(.05,value)):0);
  return true;
 }
 function dispose(){
  if(disposed)return;
  if(typeof mixer.removeEventListener==="function")mixer.removeEventListener("finished",onFinished);
  for(const action of actions.values())action.stop();
  actions.clear();durations.clear();current=null;currentName="";disposed=true;
 }
 return Object.freeze({
  play,stop,pause,resume,update,dispose,has,
  get currentName(){return currentName},
  get currentDuration(){return durations.get(currentName)||0},
  get transition(){return transition},
  get disposed(){return disposed},
  get size(){return actions.size}
 });
}
