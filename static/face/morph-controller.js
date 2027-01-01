/**
 * Central morph-target arbitration for the Tazvera avatar.
 *
 * Controllers publish named channel values instead of writing directly to
 * mesh.morphTargetInfluences. The controller resolves all channels once per
 * frame, making mouth, blink, expression and external-state updates predictable.
 */
const clamp=(value,min=0,max=1)=>Math.max(min,Math.min(max,value));
const finite=value=>Number.isFinite(value)?value:0;
const DEFAULT_PRIORITY=Object.freeze({
  base:10,emotion:20,external:30,speech:40,blink:50
});

export function createMorphController(root, options={}) {
  if(!root||typeof root.traverse!=="function")throw new TypeError("morph controller requires a model root");
  const meshes=[];
  const names=new Set();
  root.traverse(node=>{
    if(!node||!node.isMesh||!node.morphTargetDictionary||!node.morphTargetInfluences)return;
    const entries=Object.entries(node.morphTargetDictionary)
      .filter(([,index])=>Number.isInteger(index)&&index>=0&&index<node.morphTargetInfluences.length);
    if(!entries.length)return;
    meshes.push({node,entries});
    for(const [name] of entries)names.add(name);
  });
  const priorities={...DEFAULT_PRIORITY,...(options.priorities||{})};
  const channels=new Map();
  const current=new Map();
  let disposed=false,frame=0;
  const smoothing=Number.isFinite(options.smoothing)?clamp(options.smoothing,0,40):18;

  function validName(name){return typeof name==="string"&&names.has(name)}
  function channel(name){
    if(typeof name!=="string"||!name.trim())return null;
    if(!channels.has(name))channels.set(name,new Map());
    return channels.get(name);
  }
  function set(channelName,morphName,value,weight=1){
    if(disposed||!validName(morphName))return false;
    const target=channel(channelName);
    if(!target)return false;
    target.set(morphName,{value:clamp(finite(value)),weight:clamp(finite(weight))});
    return true;
  }
  function setMany(channelName,values){
    if(!values||typeof values!=="object"||Array.isArray(values))return 0;
    let accepted=0;
    for(const [name,value] of Object.entries(values))if(set(channelName,name,value))accepted++;
    return accepted;
  }
  function clear(channelName,morphName){
    if(disposed)return false;
    const target=channels.get(channelName);
    if(!target)return false;
    if(morphName===undefined){target.clear();return true}
    return target.delete(morphName);
  }
  function resolve(name){
    const candidates=[];
    for(const [channelName,values] of channels){
      const entry=values.get(name);
      if(!entry||entry.weight<=0)continue;
      const priority=Number.isFinite(priorities[channelName])?priorities[channelName]:15;
      candidates.push({priority,value:entry.value,weight:entry.weight});
    }
    if(!candidates.length)return 0;
    candidates.sort((a,b)=>b.priority-a.priority);
    const highest=candidates[0].priority;
    const active=candidates.filter(item=>item.priority===highest);
    let weighted=0,total=0;
    for(const item of active){weighted+=item.value*item.weight;total+=item.weight}
    return total>0?clamp(weighted/total):0;
  }
  function update(deltaSeconds){
    if(disposed)return false;
    if(typeof deltaSeconds!=="number"||!Number.isFinite(deltaSeconds))return false;
    const safeDt=clamp(deltaSeconds,0,.05);
    const alpha=smoothing===0?1:1-Math.exp(-smoothing*safeDt);
    for(const name of names){
      const target=resolve(name),previous=current.has(name)?current.get(name):0;
      const value=clamp(previous+(target-previous)*alpha);
      current.set(name,value);
    }
    for(const {node,entries} of meshes){
      for(const [name,index] of entries)node.morphTargetInfluences[index]=current.get(name)||0;
    }
    frame++;
    return true;
  }
  function reset(){
    if(disposed)return false;
    channels.clear();
    for(const name of names)current.set(name,0);
    for(const {node,entries} of meshes)for(const [,index] of entries)node.morphTargetInfluences[index]=0;
    return true;
  }
  function dispose(){
    if(disposed)return;
    reset();disposed=true;meshes.length=0;names.clear();current.clear();
  }
  return Object.freeze({
    set,setMany,clear,update,reset,dispose,
    has:morphName=>!disposed&&validName(morphName),
    get frame(){return frame},
    get disposed(){return disposed},
    get channelCount(){return channels.size}
  });
}
