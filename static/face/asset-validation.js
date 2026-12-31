/**
 * Preflight validation for avatar GLTF metadata before renderer allocation.
 * This validates descriptors only; it never fetches or executes asset content.
 */
const LIMITS=Object.freeze({bytes:80*1024*1024,nodes:20000,meshes:4000,clips:300,tracks:12000,duration:3600});
const finite=v=>v===null||v===undefined||typeof v==='boolean'||typeof v==='string'&&!v.trim()?null:Number.isFinite(Number(v))?Number(v):null;
function issue(code,field,actual,limit){return Object.freeze({code,field,actual,limit})}
export function validateAvatarAssetDescriptor(input,options={}){
 const limits={...LIMITS,...options.limits};
 const errors=[],warnings=[];
 if(!input||typeof input!=="object"||Array.isArray(input))return Object.freeze({ok:false,errors:Object.freeze([issue("invalid-descriptor","descriptor",null,null)]),warnings:Object.freeze([]),metrics:Object.freeze({})});
 const has=key=>Object.prototype.hasOwnProperty.call(input,key);
 const metric=key=>has(key)?finite(input[key]):null;
 const bytes=metric('bytes'),nodes=metric('nodes'),meshes=metric('meshes'),clips=metric('clips'),tracks=metric('tracks'),duration=metric('durationSeconds');
 const metrics={bytes,nodes,meshes,clips,tracks,durationSeconds:duration};
 for(const [field,value] of Object.entries({bytes,nodes,meshes,clips,tracks,durationSeconds:duration})){
  if(value===null&&has(field==='durationSeconds'?'durationSeconds':field)||value!==null&&value<0)errors.push(issue("invalid-metric",field,value,"finite non-negative number"));
 }
 const checks=[["bytes",bytes,limits.bytes],["nodes",nodes,limits.nodes],["meshes",meshes,limits.meshes],["clips",clips,limits.clips],["tracks",tracks,limits.tracks],["durationSeconds",duration,limits.duration]];
 for(const [field,value,limit] of checks)if(value!==null&&value>limit)errors.push(issue("limit-exceeded",field,value,limit));
 if(input.format!=="glb"&&input.format!=="gltf")errors.push(issue("unsupported-format","format",input.format,"glb or gltf"));
 if(input.hasScene===false)errors.push(issue("missing-scene","hasScene",false,true));
 if(input.hasRoot===false)errors.push(issue("missing-root","hasRoot",false,true));
 if(input.hasAnimations===false||clips===0)warnings.push(issue("no-animation-clips","clips",clips,"> 0"));
 if(meshes===0)warnings.push(issue("no-meshes","meshes",meshes,"> 0"));
 if(input.externalResources===true)warnings.push(issue("external-resources","externalResources",true,false));
 return Object.freeze({ok:errors.length===0,errors:Object.freeze(errors),warnings:Object.freeze(warnings),metrics:Object.freeze(metrics)});
}
export function summarizeAvatarAssetValidation(result){
 if(!result||typeof result!=="object")return "Avatar asset descriptor unavailable";
 const errorCount=Array.isArray(result.errors)?result.errors.length:0;
 const warningCount=Array.isArray(result.warnings)?result.warnings.length:0;
 return (result.ok?"valid":"invalid")+" avatar descriptor; "+errorCount+" errors, "+warningCount+" warnings";
}
