/** Listening cues: restrained nods and a slight forward attentive lean. */
export function createListening(man){
 let active=false,phase=0,head=null,spine=null;
 man.traverse(n=>{if(!n.isBone)return;if(!head&&/head/i.test(n.name))head=n;if(!spine&&/spine|chest/i.test(n.name))spine=n});
 function setListening(value){active=!!value}
 function update(dt){const d=Math.min(.05,Math.max(0,dt));phase+=d;const k=1-Math.exp(-d*2.8);const nod=active?Math.sin(phase*2.4)*.014:0;const lean=active?0.012:0;if(head)head.rotation.x+=(nod-head.rotation.x*.04)*k;if(spine)spine.rotation.x+=(lean-spine.rotation.x*.04)*k}
 return {setListening,update};
}