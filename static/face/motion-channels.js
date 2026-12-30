/**
 * Named motion-channel arbiter for procedural avatar pose contributions.
 * Multiple controllers can submit bounded values without overwriting one another.
 */
const AXES=new Set(["x","y","z"]);
const clamp=(v,a,b)=>Math.max(a,Math.min(b,Number.isFinite(Number(v))?Number(v):0));
export function createMotionChannels(options={}){
 const limit=Math.floor(clamp(options.maxChannels??24,1,128));
 const channels=new Map();let frame=0,disposed=false;
 function beginFrame(){if(disposed)return;frame++;for(const entry of channels.values())entry.values.clear()}
 function set(channel,bone,axis,value,weight=1,priority=0){
  if(disposed||typeof channel!=="string"||!channel.trim()||!bone||!AXES.has(axis))return false;
  if(!channels.has(channel)&&channels.size>=limit)return false;
  const v=Number(value);if(!Number.isFinite(v))return false;
  let entry=channels.get(channel);
  if(!entry){entry={values:new Map(),priority:clamp(priority,-100,100)};channels.set(channel,entry)}
  entry.priority=clamp(priority,-100,100);
  const key=bone.uuid||bone.name||String(bone);
  const old=entry.values.get(key)||{bone,axes:{}};
  old.axes[axis]={value:clamp(v,-Math.PI,Math.PI),weight:clamp(weight,0,1)};
  entry.values.set(key,old);return true;
 }
 function compose(){
  if(disposed)return Object.freeze([]);
  const bones=new Map();
  for(const [name,entry] of channels){
   for(const [key,item] of entry.values){
    let target=bones.get(key);if(!target){target={bone:item.bone,axes:{}};bones.set(key,target)}
    for(const axis of Object.keys(item.axes)){
     const part=item.axes[axis],existing=target.axes[axis];
     if(!existing||entry.priority>existing.priority){
      target.axes[axis]={value:part.value*part.weight,priority:entry.priority,weight:part.weight,source:name};
     }else if(entry.priority===existing.priority){
      const total=existing.weight+part.weight;
      existing.value=total?((existing.value*existing.weight+part.value*part.weight)/total):0;
      existing.weight=Math.min(1,total);
     }
    }
   }
  }
  return Object.freeze(Array.from(bones.values(),item=>Object.freeze({bone:item.bone,axes:Object.freeze({...item.axes})})));
 }
 function remove(channel){return channels.delete(channel)}
 function clear(){channels.clear()}
 function snapshot(){return Object.freeze({frame,channelCount:channels.size,channelNames:Object.freeze(Array.from(channels.keys())),disposed})}
 function dispose(){if(disposed)return;clear();disposed=true}
 return Object.freeze({beginFrame,set,compose,remove,clear,snapshot,dispose});
}
