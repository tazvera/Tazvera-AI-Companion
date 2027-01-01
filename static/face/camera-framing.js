/**
 * Aspect-aware camera framing for the avatar's full body.
 * Uses model bounds rather than fixed head offsets, so narrow mobile screens
 * and wide desktop windows keep the same visual subject inside the viewport.
 */
const clamp=(value,min,max)=>Math.max(min,Math.min(max,value));
export function measureAvatarBounds(root,THREE){
 if(!root||!THREE||!THREE.Box3||!THREE.Vector3)return null;
 root.updateMatrixWorld(true);
 const box=new THREE.Box3().setFromObject(root);
 if(box.isEmpty())return null;
 const size=box.getSize(new THREE.Vector3());
 const center=box.getCenter(new THREE.Vector3());
 if(![size.x,size.y,size.z,center.x,center.y,center.z].every(Number.isFinite))return null;
 if(size.x<=0||size.y<=0)return null;
 return {box,size,center};
}
export function calculateCameraDistance(size,camera,options={}){
 if(!size||!camera)return null;
 const fov=Number(camera.fov),aspect=Number(camera.aspect);
 if(!Number.isFinite(fov)||fov<=0||fov>=179||!Number.isFinite(aspect)||aspect<=0)return null;
 const verticalFov=fov*Math.PI/180;
 const horizontalFov=2*Math.atan(Math.tan(verticalFov/2)*aspect);
 const padding=Number.isFinite(options.padding)?clamp(options.padding,1.05,2.5):1.18;
 const height=Math.max(size.y,size.z*.25);
 const width=Math.max(size.x,size.z*.2);
 const verticalDistance=height/(2*Math.tan(verticalFov/2));
 const horizontalDistance=width/(2*Math.tan(horizontalFov/2));
 const depthClearance=Math.max(0,Number.isFinite(size.z)?size.z/2:0);
 const distance=(Math.max(verticalDistance,horizontalDistance)+depthClearance)*padding;
 return Number.isFinite(distance)?clamp(distance,.5,15):null;
}
export function frameAvatarCamera(root,camera,THREE,options={}){
 const measured=measureAvatarBounds(root,THREE);
 if(!measured)return false;
 const distance=calculateCameraDistance(measured.size,camera,options);
 if(!distance)return false;
 const lift=Number.isFinite(options.targetLift)?clamp(options.targetLift,-.25,.5):.12;
 const target=measured.center.clone();
 target.y+=measured.size.y*lift;
 let direction=new THREE.Vector3(0,0,1);
 if(options.direction!==undefined){
  if(!options.direction||typeof options.direction.clone!=="function")return false;
  direction=options.direction.clone();
  const components=[direction.x,direction.y,direction.z];
  const lengthSq=typeof direction.lengthSq==="function"?direction.lengthSq():NaN;
  if(!components.every(Number.isFinite)||!Number.isFinite(lengthSq)||lengthSq<1e-12)return false;
  direction.normalize();
 }
 camera.position.copy(target).addScaledVector(direction,distance);
 camera.near=Math.max(.01,distance/100);
 camera.far=Math.max(20,distance*12);
 camera.lookAt(target);
 camera.updateProjectionMatrix();
 return true;
}
export function createCameraFramer(root,camera,THREE,options={}){
 let disposed=false,lastAspect=0;
 function update(){
  if(disposed)return false;
  if(camera.aspect===lastAspect)return false;
  const framed=frameAvatarCamera(root,camera,THREE,options);
  if(framed)lastAspect=camera.aspect;
  return framed;
 }
 function dispose(){disposed=true;root=null}
 return Object.freeze({update,dispose,frame:()=>!disposed&&frameAvatarCamera(root,camera,THREE,options)});
}
