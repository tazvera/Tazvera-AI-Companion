/** Listening cues: restrained nods and a slight forward attentive lean. */
export function createListening(man){
 let active=false,phase=0,head=null,spine=null,headBase=0,spineBase=0;
 man.traverse(n=>{if(!n.isBone)return;if(!head&&/head/i.test(n.name))head=n;if(!spine&&/spine|chest/i.test(n.name))spine=n});
 if(head)headBase=head.rotation.x;if(spine)spineBase=spine.rotation.x;
 function setListening(value){active=!!value}
 function update(dt){const d=Math.min(.05,Math.max(0,dt));phase+=d;const k=1-Math.exp(-d*2.8);const nod=active?Math.sin(phase*2.4)*.014:0;const lean=active?0.012:0;if(head)head.rotation.x=headBase+nod;if(spine)spine.rotation.x=spineBase+lean}
 return {setListening,update};
}