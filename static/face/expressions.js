/** Emotion-to-morph mapping with clamped values and eased transitions. */
const PRESETS=Object.freeze({
 neutral:Object.freeze({smile:.08,brow:0}),
 warm:Object.freeze({smile:.22,brow:.08}),
 curious:Object.freeze({smile:.04,brow:.32}),
 concerned:Object.freeze({smile:0,brow:.12}),
 celebrating:Object.freeze({smile:.38,brow:.2})
});
const MORPHS=Object.freeze({
 smile:Object.freeze(["AK_44_MouthSmileLeft","AK_45_MouthSmileRight"]),
 brow:Object.freeze(["AK_03_BrowInnerUp"])
});
const clamp=(value,min,max)=>Math.max(min,Math.min(max,value));

export function normalizeEmotionName(value) {
 if(typeof value!=="string")return "neutral";
 const name=value.trim().toLowerCase();
 return Object.prototype.hasOwnProperty.call(PRESETS,name)?name:"neutral";
}

export function createExpressions(man,morphController=null){
 if(!man||typeof man.traverse!=="function")throw new TypeError("expressions require a model root");
 const meshes=[];
 man.traverse(node=>{if(node&&node.isMesh&&node.morphTargetDictionary&&node.morphTargetInfluences)meshes.push(node)});
 const values={smile:PRESETS.neutral.smile,brow:PRESETS.neutral.brow};
 let target={...PRESETS.neutral},disposed=false;
 function setEmotion(name){if(disposed)return false;target={...PRESETS[normalizeEmotionName(name)]};return true}
 function update(deltaSeconds){
  if(disposed)return;
  const dt=Number(deltaSeconds);
  const safeDt=Number.isFinite(dt)?clamp(dt,0,.05):0;
  const k=1-Math.exp(-safeDt*4);
  for(const key of Object.keys(values)){
   values[key]+=(target[key]-values[key])*k;
   const normalized=clamp(values[key],0,1);
   for(const mesh of meshes)for(const morph of MORPHS[key]){
    const index=mesh.morphTargetDictionary[morph];
    if(Number.isInteger(index)&&index>=0&&index<mesh.morphTargetInfluences.length){
     if(morphController)morphController.set('emotion',morph,normalized);else mesh.morphTargetInfluences[index]=normalized;
    }
   }
  }
 }
 function dispose(){if(disposed)return;disposed=true;if(morphController)morphController.clear('emotion');meshes.length=0;target={...PRESETS.neutral}}
 return Object.freeze({setEmotion,update,dispose});
}
