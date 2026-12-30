/** Smooth gaze controller backed by expiring, priority-ranked gaze targets. */
import {createGazeTargets} from './gaze-targets.js';
export function createGaze(man, poseLayer = null) {
 const targets=createGazeTargets({maxTargets:8,defaultTtlMs:5000});
 let targetX=0,targetY=0,currentX=0,currentY=0,lastPointer=performance.now(),listening=false,phase=0,disposed=false;
 let head=null;
 man.traverse(n=>{if(!head&&n.isBone&&/head/i.test(n.name))head=n});
 const onPointer=e=>{if(disposed||!e||!Number.isFinite(e.clientX)||!Number.isFinite(e.clientY))return;lastPointer=performance.now();const width=Math.max(1,Number(innerWidth)||1),height=Math.max(1,Number(innerHeight)||1);targetX=Math.max(-1,Math.min(1,(e.clientX/width-.5)*2));targetY=Math.max(-1,Math.min(1,(e.clientY/height-.5)*2));targets.set('pointer',{x:targetX,y:targetY},{priority:10,ttlMs:2200,nowMs:lastPointer})};
 const onBlur=()=>{targetX=0;targetY=0;targets.remove('pointer')};
 const onVisibility=()=>{if(document.hidden)onBlur()};
 addEventListener('pointermove',onPointer,{passive:true});addEventListener('blur',onBlur);document.addEventListener('visibilitychange',onVisibility);
 return {setListening(value){listening=!!value},setTarget(id,x,y,priority=0,ttlMs=5000){if(disposed)return false;return targets.set(id,{x,y},{priority,ttlMs,nowMs:performance.now()})},removeTarget(id){return !disposed&&targets.remove(id)},recenter(){targetX=targetY=currentX=currentY=0;lastPointer=performance.now();targets.clear()},update(dt){if(disposed)return;phase+=Math.min(.05,Math.max(0,Number(dt)||0));const k=1-Math.exp(-Math.min(.05,Math.max(0,dt))*3.5);const resolved=targets.resolve(performance.now());if(resolved){targetX=resolved.x;targetY=resolved.y}else if(performance.now()-lastPointer>2200){targetX=0;targetY=0}currentX+=(targetX-currentX)*k;currentY+=(targetY-currentY)*k;if(head){const idle=performance.now()-lastPointer>1800?Math.sin(performance.now()/2600)*.025:0;const yaw=currentX*.065+idle;const pitch=-currentY*.04+Math.sin(performance.now()/3400)*.008+(listening?Math.sin(phase*2.4)*.014:0);if(poseLayer){poseLayer.addChannel('gaze',head,'y',yaw,1,20);poseLayer.addChannel('gaze',head,'x',pitch,1,20)}else{head.rotation.y+=yaw;head.rotation.x+=pitch}}},dispose(){if(disposed)return;disposed=true;targetX=targetY=currentX=currentY=0;targets.dispose();removeEventListener('pointermove',onPointer);removeEventListener('blur',onBlur);document.removeEventListener('visibilitychange',onVisibility)}};
}
