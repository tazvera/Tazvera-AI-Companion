/** Emotion-to-morph mapping with clamped values and eased transitions. */
const PRESETS={neutral:{smile:.08,brow:0},warm:{smile:.22,brow:.08},curious:{smile:.04,brow:.32},concerned:{smile:-.08,brow:-.12},celebrating:{smile:.38,brow:.2}};
export function createExpressions(man){
 const meshes=[];man.traverse(n=>{if(n.isMesh&&n.morphTargetDictionary&&n.morphTargetInfluences)meshes.push(n)});
 const values={smile:0,brow:0};let target={...PRESETS.neutral};
 const names={smile:['AK_44_MouthSmileLeft','AK_45_MouthSmileRight'],brow:['AK_03_BrowInnerUp']};
 function setEmotion(name){target={...(PRESETS[name]||PRESETS.neutral)}}
 function update(dt){const k=1-Math.exp(-Math.min(.05,Math.max(0,dt))*4);for(const key of Object.keys(values)){values[key]+=(target[key]-values[key])*k;for(const mesh of meshes)for(const morph of names[key]){const i=mesh.morphTargetDictionary[morph];if(i!==undefined)mesh.morphTargetInfluences[i]=Math.max(0,Math.min(1,values[key]))}}}
 return {setEmotion,update};
}
