/** Allocation-free interpolation over already normalized, time-sorted frames. */
const clamp=value=>Math.max(0,Math.min(1,Number.isFinite(value)?value:0));
const readTime=frame=>Number(frame&&frame.time_ms);
const readValue=frame=>Number(frame&&(frame.mouth_open??frame.value??frame.weight));

export function sampleViseme(frames,timeMs){
 if(!Array.isArray(frames)||frames.length===0)return 0;
 const time=Number(timeMs),t=Number.isFinite(time)?Math.max(0,time):0;
 const first=frames[0],firstTime=readTime(first),firstValue=readValue(first);
 if(!Number.isFinite(firstTime)||!Number.isFinite(firstValue))return 0;
 if(t<=firstTime||frames.length===1)return clamp(firstValue);
 const last=frames[frames.length-1],lastTime=readTime(last),lastValue=readValue(last);
 if(!Number.isFinite(lastTime)||!Number.isFinite(lastValue))return 0;
 if(t>=lastTime)return clamp(lastValue);
 let low=0,high=frames.length-1;
 while(low+1<high){const mid=(low+high)>>1;const midTime=readTime(frames[mid]);if(Number.isFinite(midTime)&&midTime<=t)low=mid;else high=mid;}
 const a=frames[low],b=frames[high],at=readTime(a),bt=readTime(b),av=readValue(a),bv=readValue(b);
 if(![at,bt,av,bv].every(Number.isFinite))return clamp(av);
 const span=bt-at;if(span<=0)return clamp(bv);
 const ratio=clamp((t-at)/span);
 return clamp(av+(bv-av)*ratio);
}
export function getVisemeDuration(frames){
 if(!Array.isArray(frames)||!frames.length)return 0;
 const duration=readTime(frames[frames.length-1]);
 return Number.isFinite(duration)?Math.max(0,duration):0;
}
export function isVisemeTimelineComplete(frames,timeMs){
 const duration=getVisemeDuration(frames),time=Number(timeMs);
 return duration>0&&Number.isFinite(time)&&time>=duration;
}
