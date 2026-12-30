/** Smooth, bounded gaze target for the in-frame companion. */
export function createGaze(man) {
 let targetX=0,targetY=0,currentX=0,currentY=0;
 let head=null;
 man.traverse(n=>{if(!head&&n.isBone&&/head/i.test(n.name))head=n});
 const onPointer=e=>{targetX=Math.max(-1,Math.min(1,(e.clientX/Math.max(1,innerWidth)-.5)*2));targetY=Math.max(-1,Math.min(1,(e.clientY/Math.max(1,innerHeight)-.5)*2))};
 const onBlur=()=>{targetX=0;targetY=0};
 addEventListener('pointermove',onPointer,{passive:true});addEventListener('blur',onBlur);
 return {update(dt){const k=1-Math.exp(-Math.min(.05,Math.max(0,dt))*3.5);currentX+=(targetX-currentX)*k;currentY+=(targetY-currentY)*k;if(head){head.rotation.y+=currentX*.0025;head.rotation.x-=currentY*.0015}},dispose(){removeEventListener('pointermove',onPointer);removeEventListener('blur',onBlur)}};
}
