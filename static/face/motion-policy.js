/** Respect reduced-motion preferences and release browser/GPU resources. */
export function createMotionPolicy(){
 const query=typeof matchMedia==='function'?matchMedia('(prefers-reduced-motion: reduce)'):null;
 let reduced=!!(query&&query.matches);
 const onChange=e=>{reduced=!!e.matches};
 if(query){if(query.addEventListener)query.addEventListener('change',onChange);else if(query.addListener)query.addListener(onChange)}
 function getDelta(raw){const value=Number(raw);const dt=Number.isFinite(value)?Math.max(0,Math.min(.05,value)):0;return reduced?0:dt}
 function dispose(){if(!query)return;if(query.removeEventListener)query.removeEventListener('change',onChange);else if(query.removeListener)query.removeListener(onChange)}
 return {getDelta,dispose};
}
