/**
 * Responsive renderer sizing with bounded device-pixel-ratio and observer cleanup.
 */
const clamp=(value,min,max)=>Math.max(min,Math.min(max,value));
export function getRendererSize(element,environment=globalThis){
 const width=Number(element&&element.clientWidth),height=Number(element&&element.clientHeight);
 const viewportWidth=Number(environment.innerWidth),viewportHeight=Number(environment.innerHeight);
 const w=Number.isFinite(width)&&width>0?width:viewportWidth;
 const h=Number.isFinite(height)&&height>0?height:viewportHeight;
 if(!Number.isFinite(w)||!Number.isFinite(h)||w<=0||h<=0)return null;
 return {width:Math.round(w),height:Math.round(h)};
}
export function getSafePixelRatio(devicePixelRatio,maximum=1.5){
 const dpr=Number(devicePixelRatio),limit=Number(maximum);
 const safeLimit=Number.isFinite(limit)?clamp(limit,1,2):1.5;
 return Number.isFinite(dpr)?clamp(dpr,1,safeLimit):1;
}
export function createRendererSizer(renderer,camera,element,environment=globalThis,options={}){
 if(!renderer||typeof renderer.setSize!=="function"||!camera||!element)throw new TypeError("renderer, camera and element are required");
 let disposed=false,lastWidth=0,lastHeight=0,lastRatio=0,observer=null;
 const maxPixelRatio=options.maxPixelRatio??1.5;
 function resize(){
  if(disposed)return false;
  const size=getRendererSize(element,environment);
  if(!size)return false;
  const ratio=getSafePixelRatio(environment.devicePixelRatio,maxPixelRatio);
  if(size.width===lastWidth&&size.height===lastHeight&&ratio===lastRatio)return false;
  try{
   renderer.setPixelRatio(ratio);
   renderer.setSize(size.width,size.height,false);
   camera.aspect=size.width/size.height;
   camera.updateProjectionMatrix();
  }catch(_){return false}
  lastWidth=size.width;lastHeight=size.height;lastRatio=ratio;
  return true;
 }
 if(typeof environment.ResizeObserver==="function"){
  observer=new environment.ResizeObserver(resize);
  observer.observe(element);
 }else if(typeof environment.addEventListener==="function"){
  environment.addEventListener("resize",resize,{passive:true});
 }
 resize();
 function dispose(){
  if(disposed)return;
  disposed=true;
  if(observer)observer.disconnect();
  else if(typeof environment.removeEventListener==="function")environment.removeEventListener("resize",resize);
  observer=null;
 }
 return Object.freeze({resize,dispose,get disposed(){return disposed}});
}
