/**
 * Viseme envelope compositor for overlapping phoneme streams.
 * Inputs are normalized timestamps; output is a bounded mouth aperture.
 */
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,Number.isFinite(v)?v:a));
const timeOf=f=>Number(f&&f.time_ms);
const valueOf=f=>Number(f&&(f.mouth_open??f.value??f.weight));
const ease=t=>{const x=clamp(t);return x*x*(3-2*x)};
function cleanFrames(frames){
 if(!Array.isArray(frames))return [];
 const out=[];
 for(const f of frames){
  if(!f||typeof f!=="object")continue;
  const time=timeOf(f),value=valueOf(f);
  if(!Number.isFinite(time)||time<0||!Number.isFinite(value))continue;
  out.push({time_ms:time,mouth_open:clamp(value)});
 }
 out.sort((a,b)=>a.time_ms-b.time_ms);
 const unique=[];
 for(const f of out){if(unique.length&&unique[unique.length-1].time_ms===f.time_ms)unique[unique.length-1]=f;else unique.push(f)}
 return unique;
}
function sample(frames,time){
 if(!frames.length)return 0;
 const t=Math.max(0,Number(time)||0);
 if(t<=frames[0].time_ms)return frames[0].mouth_open;
 const last=frames[frames.length-1];
 if(t>=last.time_ms)return last.mouth_open;
 let lo=0,hi=frames.length-1;
 while(lo+1<hi){const mid=(lo+hi)>>1;if(frames[mid].time_ms<=t)lo=mid;else hi=mid}
 const a=frames[lo],b=frames[hi],span=b.time_ms-a.time_ms;
 return span<=0?b.mouth_open:a.mouth_open+(b.mouth_open-a.mouth_open)*ease((t-a.time_ms)/span);
}
export function createVisemeEnvelope(options={}){
 const attack=Math.max(0,Math.min(250,Number(options.attackMs)||35));
 const release=Math.max(0,Math.min(500,Number(options.releaseMs)||75));
 const maxSources=Math.max(1,Math.min(16,Math.floor(Number(options.maxSources)||4)));
 const sources=new Map();let lastTime=0,lastValue=0,disposed=false;
 function setSource(id,frames,weight=1){
  if(disposed||typeof id!=="string"||!id.trim())return false;
  if(!sources.has(id)&&sources.size>=maxSources)return false;
  const normalized=cleanFrames(frames);
  if(!normalized.length){sources.delete(id);return false}
  sources.set(id,{frames:normalized,weight:clamp(Number(weight))});return true;
 }
 function removeSource(id){return sources.delete(id)}
 function setWeight(id,weight){
  const entry=sources.get(id);if(!entry||!Number.isFinite(Number(weight)))return false;
  entry.weight=clamp(Number(weight));return true;
 }
 function evaluate(timeMs){
  if(disposed)return 0;
  const t=Number.isFinite(Number(timeMs))?Math.max(lastTime,Number(timeMs)):lastTime;
  let total=0,weights=0;
  for(const entry of sources.values()){
   const w=entry.weight;if(w<=0)continue;
   total+=sample(entry.frames,t)*w;weights+=w;
  }
  const target=weights?clamp(total/Math.max(1,weights)):0;
  const duration=target>lastValue?attack:release;
  const alpha=duration?clamp((t-lastTime)/duration):1;
  const value=lastValue+(target-lastValue)*ease(alpha);
  lastTime=t;lastValue=clamp(value);return lastValue;
 }
 function clear(){sources.clear();lastValue=0;lastTime=0}
 function snapshot(){return Object.freeze({sourceCount:sources.size,lastTimeMs:lastTime,lastValue,sourceIds:Object.freeze(Array.from(sources.keys()))})}
 function dispose(){if(disposed)return;clear();disposed=true}
 return Object.freeze({setSource,removeSource,setWeight,evaluate,clear,snapshot,dispose});
}
export {cleanFrames as normalizeVisemeEnvelopeFrames};
