/** Conversation-aware upper-body posture with eased transitions. */
export function createPosture(man, poseLayer = null){
 let mode='neutral',amount=0,elapsed=0,spine=null,hips=null;
 man.traverse(n=>{if(!n.isBone)return;if(!spine&&/spine|chest/i.test(n.name))spine=n;if(!hips&&/hips|pelvis/i.test(n.name))hips=n});
 function setMode(value){mode=['speaking','listening'].includes(value)?value:'neutral'}
 function update(dt){const d=Math.min(.05,Math.max(0,Number(dt)||0));elapsed+=d;const target=mode==='speaking'?.018:mode==='listening'?.028:0;amount+=(target-amount)*(1-Math.exp(-d*2.2));if(spine){const offset=amount*.08;if(poseLayer)poseLayer.addChannel('posture',spine,'x',offset,1,5);else spine.rotation.x+=offset;}if(hips){const offset=Math.sin(elapsed/1.8)*amount*.012;if(poseLayer)poseLayer.addChannel('posture',hips,'z',offset,1,5);else hips.rotation.z+=offset;}}
 return {setMode,update};
}