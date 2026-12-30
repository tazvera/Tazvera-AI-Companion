/**
 * Adaptive frame-budget controller for avatar quality and render cadence.
 * Uses smoothed frame cost, hysteresis and injected time; no DOM dependencies.
 */
const clamp=(v,a,b)=>Math.max(a,Math.min(b,Number.isFinite(Number(v))?Number(v):a));
const LEVELS=Object.freeze([
 {name:"low",pixelRatio:0.75,every:2},
 {name:"balanced",pixelRatio:1,every:1},
 {name:"high",pixelRatio:1.25,every:1}
]);
export function createFrameBudget(options={}){
 const target=clamp(options.targetFrameMs??16.7,8,50);
 const alpha=clamp(options.smoothing??0.15,0.01,1);
 const downFrames=Math.floor(clamp(options.downshiftFrames??12,3,120));
 const upFrames=Math.floor(clamp(options.upshiftFrames??90,10,600));
 let level=1,average=target,slow=0,fast=0,samples=0,lastTime=0,disposed=false;
 function observe(frameMs,nowMs=0){
  if(disposed)return snapshot();
  const cost=Number(frameMs),now=Number(nowMs);
  if(!Number.isFinite(cost)||cost<0||cost>1000)return snapshot();
  average=samples?average+(clamp(cost,0,250)-average)*alpha:clamp(cost,0,250);
  samples++;
  if(average>target*1.18){slow++;fast=0}
  else if(average<target*.72){fast++;slow=0}
  else{slow=Math.max(0,slow-1);fast=Math.max(0,fast-1)}
  if(slow>=downFrames&&level>0){level--;slow=0;fast=0}
  else if(fast>=upFrames&&level<LEVELS.length-1){level++;slow=0;fast=0}
  if(Number.isFinite(now)&&now>=lastTime)lastTime=now;
  return snapshot();
 }
 function shouldRender(frameIndex){if(disposed)return false;const cadence=LEVELS[level].every;return Number.isInteger(frameIndex)&&frameIndex%cadence===0}
 function snapshot(){const preset=LEVELS[level];return Object.freeze({level:preset.name,pixelRatio:preset.pixelRatio,every:preset.every,averageFrameMs:average,slowSamples:slow,fastSamples:fast,samples,lastTime,disposed})}
 function reset(){level=1;average=target;slow=fast=samples=lastTime=0}
 function dispose(){if(disposed)return;reset();disposed=true}
 return Object.freeze({observe,shouldRender,snapshot,reset,dispose});
}
