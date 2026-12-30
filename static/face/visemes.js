/** Safe time interpolation for untrusted audio-clock viseme frames. */
export function sampleViseme(frames,timeMs){
<<<<<<< HEAD
 if(!Array.isArray(frames))return 0;
 const valid=frames.filter(f=>f&&Number.isFinite(Number(f.time_ms))&&Number.isFinite(Number(f.mouth_open)))
  .map(f=>({time_ms:Number(f.time_ms),mouth_open:clamp(f.mouth_open)}))
  .sort((a,b)=>a.time_ms-b.time_ms);
 if(!valid.length)return 0;
 const t=Number.isFinite(Number(timeMs))?Math.max(0,Number(timeMs)):0;
 if(t<=valid[0].time_ms||valid.length===1)return valid[0].mouth_open;
 const last=valid[valid.length-1];if(t>=last.time_ms)return last.mouth_open;
 let lo=0,hi=valid.length-1;
 while(lo+1<hi){const mid=(lo+hi)>>1;if(valid[mid].time_ms<=t)lo=mid;else hi=mid}
 const a=valid[lo],b=valid[hi],span=Math.max(1,b.time_ms-a.time_ms);
 const ratio=(t-Number(a.time_ms))/span;
 const part=Math.max(0,Math.min(1,ratio));
 return clamp(a.mouth_open+(b.mouth_open-a.mouth_open)*part);
=======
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
>>>>>>> pr484
}
function clamp(value){return Math.max(0,Math.min(1,Number(value)))}
