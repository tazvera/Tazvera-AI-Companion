/** Conversation-aware upper-body posture with eased transitions. */
export function createPosture(man){
 let mode='neutral',amount=0,elapsed=0,spine=null,hips=null,spineBase=0,hipsBase=0;
 man.traverse(n=>{if(!n.isBone)return;if(!spine&&/spine|chest/i.test(n.name))spine=n;if(!hips&&/hips|pelvis/i.test(n.name))hips=n});
 if(spine)spineBase=spine.rotation.x;if(hips)hipsBase=hips.rotation.z;
 function setMode(value){mode=['speaking','listening'].includes(value)?value:'neutral'}
 function update(dt){const d=Math.min(.05,Math.max(0,Number(dt)||0));elapsed+=d;const target=mode==='speaking'?.018:mode==='listening'?.028:0;amount+=(target-amount)*(1-Math.exp(-d*2.2));if(spine)spine.rotation.x=spineBase+amount*.08;if(hips)hips.rotation.z=hipsBase+Math.sin(elapsed/1.8)*amount*.012}
 return {setMode,update};
}