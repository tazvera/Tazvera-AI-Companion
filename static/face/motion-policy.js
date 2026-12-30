/** Respect reduced-motion preferences and release browser/GPU resources. */
export function createMotionPolicy(){
 const query=typeof matchMedia==='function'?matchMedia('(prefers-reduced-motion: reduce)'):null;
 let reduced=!!(query&&query.matches);
 const onChange=e=>{reduced=!!e.matches};
 if(query){if(query.addEventListener)query.addEventListener('change',onChange);else if(query.addListener)query.addListener(onChange)}
 function getDelta(raw){const dt=Number.isFinite(raw)?Math.max(0,Math.min(.05,raw)):0;return dt*(reduced?.22:1)}
 function dispose(){if(!query)return;if(query.removeEventListener)query.removeEventListener('change',onChange);else if(query.removeListener)query.removeListener(onChange)}
 return {getDelta,dispose};
}
