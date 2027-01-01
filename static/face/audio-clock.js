/**
 * Monotonic audio-clock synchronizer for streamed avatar lip-sync.
 * Smooths small jitter, rejects stale samples, and bounds recovery after seeks.
 */
const finite=(value)=>value===null||value===undefined||typeof value==='boolean'||typeof value==='string'&&!value.trim()?null:Number.isFinite(Number(value))?Number(value):null;
const clamp=(value,min,max)=>Math.max(min,Math.min(max,value));
const MAX_CLOCK_MS=10*60*1000;
export function createAudioClock(options={}){
 const maxStep=clamp(finite(options.maxStepMs)??120,1,1000);
 const maxDrift=clamp(finite(options.maxDriftMs)??180,1,5000);
 const smoothing=clamp(finite(options.smoothing)??0.32,0.01,1);
 const staleAfter=clamp(finite(options.staleAfterMs)??1800,100,30000);
 let media=0,wall=0,lastSample=-Infinity,initialized=false,paused=false,disposed=false;
 let rate=1,offset=0,rejected=0;
 function reset(mediaMs=0,wallMs=0){
  const m=finite(mediaMs),w=finite(wallMs);
  if(m===null||w===null||m<0||m>MAX_CLOCK_MS||w<0)return false;
  media=m;wall=w;lastSample=w;offset=0;rate=1;initialized=true;return true;
 }
 function sample(mediaMs,wallMs){
  if(disposed)return false;
  const m=finite(mediaMs),w=finite(wallMs);
  if(m===null||w===null||m<0||m>MAX_CLOCK_MS||w<0||w<lastSample){rejected++;return false}
  if(!initialized){reset(m,w);return true}
  const elapsed=w-lastSample;
  if(elapsed>staleAfter){media=m;wall=w;lastSample=w;offset=0;rate=1;return true}
  if(elapsed===0){rejected++;return false}
  const predicted=read(w),drift=m-predicted;
  if(Math.abs(drift)>maxDrift){rejected++;return false}
  const bounded=clamp(drift,-maxStep,maxStep);
  offset+=bounded*smoothing;
  const observedRate=clamp((m-media)/elapsed,0.85,1.15);
  rate=clamp(rate+(observedRate-rate)*smoothing,0.9,1.1);
  media=m;wall=w;lastSample=w;return true;
 }
 function read(wallMs=wall){
  if(!initialized||disposed)return 0;
  const w=finite(wallMs);
  if(w===null||w<wall||paused)return clamp(media+offset,0,MAX_CLOCK_MS);
  return clamp(media+(w-wall)*rate+offset,0,MAX_CLOCK_MS);
 }
 function setPaused(value){paused=!!value}
 function seek(mediaMs,wallMs=wall){return reset(mediaMs,wallMs)}
 function snapshot(){return Object.freeze({mediaMs:media,wallMs:wall,rate,offsetMs:offset,paused,rejected,initialized,disposed})}
 function dispose(){disposed=true;initialized=false;paused=true;offset=0}
 return Object.freeze({sample,read,reset,seek,setPaused,snapshot,dispose});
}
