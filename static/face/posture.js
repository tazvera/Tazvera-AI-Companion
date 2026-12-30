/** Conversation-aware upper-body posture with eased transitions. */
export function createPosture(man){
 let mode='neutral',amount=0,spine=null,hips=null;
 man.traverse(n=>{if(!n.isBone)return;if(!spine&&/spine|chest/i.test(n.name))spine=n;if(!hips&&/hips|pelvis/i.test(n.name))hips=n});
 function setMode(value){mode=['speaking','listening'].includes(value)?value:'neutral'}
 function update(dt){const d=Math.min(.05,Math.max(0,dt));const target=mode==='speaking'?.018:mode==='listening'?.028:0;amount+=(target-amount)*(1-Math.exp(-d*2.2));if(spine)spine.rotation.x+=amount*.08*d;if(hips)hips.rotation.z+=Math.sin(performance.now()/1800)*amount*.012*d}
 return {setMode,update};
}