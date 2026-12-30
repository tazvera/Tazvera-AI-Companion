/** Time-interpolated mouth aperture sampling for audio-clocked visemes. */
export function sampleViseme(frames,timeMs){
 if(!Array.isArray(frames)||!frames.length)return 0;
 const t=Math.max(0,Number(timeMs)||0);
 if(t<=Number(frames[0].time_ms)||frames.length===1)return clamp(frames[0].mouth_open);
 const last=frames[frames.length-1];if(t>=Number(last.time_ms))return clamp(last.mouth_open);
 let lo=0,hi=frames.length-1;
 while(lo+1<hi){const mid=(lo+hi)>>1;if(Number(frames[mid].time_ms)<=t)lo=mid;else hi=mid}
 const a=frames[lo],b=frames[hi],span=Math.max(1,Number(b.time_ms)-Number(a.time_ms));
 const ratio=(t-Number(a.time_ms))/span;
 const part=Math.max(0,Math.min(1,ratio));
 return clamp(Number(a.mouth_open)+(Number(b.mouth_open)-Number(a.mouth_open))*part);
}
function clamp(value){const n=Number(value);return Number.isFinite(n)?Math.max(0,Math.min(1,n)):0}
