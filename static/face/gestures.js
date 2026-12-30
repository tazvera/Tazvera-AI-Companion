/** Small, alternating hand gestures while the companion speaks. */
export function createGestures(man){
 let speaking=false,phase=0,weight=0,left=null,right=null,leftBase=0,rightBase=0;
 man.traverse(n=>{if(!n.isBone)return;const name=n.name.replace(/[^a-z0-9]/gi,'').toLowerCase();if(!left&&(/lefthand$/.test(name)||/handl$/.test(name)||name==='hand_l'))left=n;if(!right&&(/righthand$/.test(name)||/handr$/.test(name)||name==='hand_r'))right=n});
 if(left)leftBase=left.rotation.z;if(right)rightBase=right.rotation.z;
 if(left)leftBase=left.rotation.z;if(right)rightBase=right.rotation.z;\n function setSpeaking(value){speaking=!!value}
 function update(dt){const d=Math.min(.05,Math.max(0,dt));phase+=d;weight+=( (speaking?1:0)-weight)*(1-Math.exp(-d*2.4));const wave=Math.sin(phase*2.1)*weight*.035;if(left)left.rotation.z=leftBase+wave;if(right)right.rotation.z=rightBase-Math.sin(phase*2.1+1.1)*weight*.035}
 return {setSpeaking,update};
}