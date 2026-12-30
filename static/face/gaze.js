/** Smooth, bounded gaze target for the in-frame companion. */
export function createGaze(man, poseLayer = null) {
 let targetX=0,targetY=0,currentX=0,currentY=0,lastPointer=performance.now(),baseX=0,baseY=0,baseCaptured=false,listening=false,phase=0,disposed=false;
 let head=null;
 man.traverse(n=>{if(!head&&n.isBone&&/head/i.test(n.name))head=n});
 const onPointer=e=>{if(disposed||!e||!Number.isFinite(e.clientX)||!Number.isFinite(e.clientY))return;lastPointer=performance.now();const width=Math.max(1,Number(innerWidth)||1),height=Math.max(1,Number(innerHeight)||1);targetX=Math.max(-1,Math.min(1,(e.clientX/width-.5)*2));targetY=Math.max(-1,Math.min(1,(e.clientY/height-.5)*2))};
 const onBlur=()=>{targetX=0;targetY=0};
 const onVisibility=()=>{if(document.hidden)onBlur()};
 addEventListener('pointermove',onPointer,{passive:true});addEventListener('blur',onBlur);document.addEventListener('visibilitychange',onVisibility);
 return {setListening(value){listening=!!value},recenter(){targetX=targetY=currentX=currentY=0;lastPointer=performance.now()},update(dt){if(disposed)return;phase+=Math.min(.05,Math.max(0,Number(dt)||0));const k=1-Math.exp(-Math.min(.05,Math.max(0,dt))*3.5);if(performance.now()-lastPointer>2200){targetX=0;targetY=0}currentX+=(targetX-currentX)*k;currentY+=(targetY-currentY)*k;if(head){if(!baseCaptured){baseX=head.rotation.x;baseY=head.rotation.y;baseCaptured=true}const idle=performance.now()-lastPointer>1800?Math.sin(performance.now()/2600)*.025:0;head.rotation.y=baseY+currentX*.065+idle;head.rotation.x=baseX-currentY*.04+Math.sin(performance.now()/3400)*.008+(listening?Math.sin(phase*2.4)*.014:0)}},dispose(){if(disposed)return;disposed=true;targetX=targetY=currentX=currentY=0;removeEventListener('pointermove',onPointer);removeEventListener('blur',onBlur);document.removeEventListener('visibilitychange',onVisibility)}};
}
