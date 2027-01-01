/**
 * Runtime capability report for imported humanoid GLTF rigs.
 * Missing optional facial targets are warnings; a missing root/head/hips is
 * reported as a hard limitation before secondary motion is enabled.
 */
const BONE_GROUPS=Object.freeze({
 root:[/hips/i,/pelvis/i],
 spine:[/spine/i,/chest/i],
 head:[/head$/i],
 leftArm:[/left.*upper.?arm/i,/mixamorig:LeftArm/i,/upperarm_l/i],
 rightArm:[/right.*upper.?arm/i,/mixamorig:RightArm/i,/upperarm_r/i],
 leftHand:[/lefthand$/i,/hand_l$/i,/left.*hand/i],
 rightHand:[/righthand$/i,/hand_r$/i,/right.*hand/i]
});
const FACE_TARGETS=Object.freeze([
 "AK_25_JawOpen","AA_VI_10_aa","AA_VI_13_O",
 "AK_09_EyeBlinkLeft","AK_10_EyeBlinkRight",
 "AK_44_MouthSmileLeft","AK_45_MouthSmileRight","AK_03_BrowInnerUp"
]);
function matches(name,patterns){return patterns.some(pattern=>pattern.test(name))}
export function inspectAvatarRig(root,clips=[]){
 if(!root||typeof root.traverse!=="function")throw new TypeError("avatar rig root must be traversable");
 const bones=[],boneCounts=new Map(),morphs=new Set(),invalidMorphTargets=[],meshes=[],materials=new Set();
 root.traverse(node=>{
  if(!node)return;
  if(node.isBone&&typeof node.name==="string"){
   bones.push(node.name);
   boneCounts.set(node.name,(boneCounts.get(node.name)||0)+1);
  }
  if(node.isMesh){
   meshes.push(node.name||"unnamed-mesh");
   if(node.morphTargetDictionary){
    const influences=node.morphTargetInfluences;
    for(const [name,index] of Object.entries(node.morphTargetDictionary)){
     if(Array.isArray(influences)&&Number.isInteger(index)&&index>=0&&index<influences.length)morphs.add(name);
     else invalidMorphTargets.push(Object.freeze({mesh:node.name||"unnamed-mesh",name,index:Number.isInteger(index)?index:null}));
    }
   }
   const list=Array.isArray(node.material)?node.material:[node.material];
   for(const material of list)if(material)materials.add(material.type||material.name||"unknown");
  }
 });
 const duplicateBones=Array.from(boneCounts.entries())
  .filter(([,count])=>count>1)
  .map(([name,count])=>Object.freeze({name,count}))
  .sort((a,b)=>a.name.localeCompare(b.name));
 const boneGroups={};
 for(const [group,patterns] of Object.entries(BONE_GROUPS))boneGroups[group]=bones.some(name=>matches(name,patterns));
 const missingRequired=["root","head"].filter(name=>!boneGroups[name]);
 const missingOptional=["spine","leftArm","rightArm","leftHand","rightHand"].filter(name=>!boneGroups[name]);
 const faceTargets={};
 for(const name of FACE_TARGETS)faceTargets[name]=morphs.has(name);
 const availableClips=(Array.isArray(clips)?clips:[])
  .filter(clip=>clip&&typeof clip.name==="string"&&clip.name.trim())
  .map(clip=>({name:clip.name.trim(),duration:Number.isFinite(clip.duration)?Math.max(0,clip.duration):0,tracks:Array.isArray(clip.tracks)?clip.tracks.length:0}));
 const facialAvailable=Object.values(faceTargets).filter(Boolean).length;
 const scoreParts=[
  boneGroups.root?20:0,boneGroups.head?20:0,boneGroups.spine?10:0,
  boneGroups.leftArm?10:0,boneGroups.rightArm?10:0,
  boneGroups.leftHand?5:0,boneGroups.rightHand?5:0,
  Math.round(facialAvailable/FACE_TARGETS.length*20)
 ];
 const score=scoreParts.reduce((sum,value)=>sum+value,0);
 const warnings=[];
 if(missingRequired.length)warnings.push("Required rig groups missing: "+missingRequired.join(", "));
 if(duplicateBones.length)warnings.push("Duplicate bone names found: "+duplicateBones.map(item=>item.name).join(", "));
 if(missingOptional.length)warnings.push("Optional motion groups missing: "+missingOptional.join(", "));
 if(facialAvailable===0)warnings.push("No supported facial morph targets found");
 if(invalidMorphTargets.length)warnings.push("Invalid morph target indices found: "+invalidMorphTargets.length);
 if(!availableClips.length)warnings.push("No animation clips found");
 return Object.freeze({
  ok:missingRequired.length===0,
  score,
  bones:Object.freeze(bones.slice()),
  duplicateBones:Object.freeze(duplicateBones),
  boneGroups:Object.freeze(boneGroups),
  missingRequired:Object.freeze(missingRequired),
  missingOptional:Object.freeze(missingOptional),
  meshes:Object.freeze(meshes),
  materials:Object.freeze(Array.from(materials)),
  morphTargets:Object.freeze(Array.from(morphs).sort()),
  invalidMorphTargets:Object.freeze(invalidMorphTargets.slice(0,64)),
  invalidMorphTargetCount:invalidMorphTargets.length,
  faceTargets:Object.freeze(faceTargets),
  availableClips:Object.freeze(availableClips),
  warnings:Object.freeze(warnings)
 });
}
export function formatAvatarRigReport(report){
 if(!report||typeof report!=="object")return "Avatar rig report unavailable";
 const state=report.ok?"compatible":"incomplete";
 const groups=Object.entries(report.boneGroups||{}).filter(([,available])=>available).map(([name])=>name);
 return "Avatar rig "+state+" ("+Math.max(0,Math.min(100,Number(report.score)||0))+"%); bones: "+groups.join(", ");
}
