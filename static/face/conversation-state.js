/**
 * Explicit, validated conversation state for the avatar runtime.
 * Speech, listening, emotion and viseme events are reduced into one immutable
 * snapshot so independent message handlers cannot leave contradictory states.
 */
const EMOTIONS=new Set(["neutral","warm","curious","concerned","celebrating"]);
const clamp=(value,min,max)=>Math.max(min,Math.min(max,value));
const initial=()=>({
 speaking:false,listening:false,emotion:"neutral",
 visemes:null,audioTimeMs:0,mouthOpen:0,browRaise:0,revision:0
});
function finiteRange(value,min,max,fallback){
 if(value===null||value===undefined||typeof value==="boolean"||typeof value==="string"&&!value.trim())return fallback;
 const number=Number(value);
 return Number.isFinite(number)?clamp(number,min,max):fallback;
}
export function reduceAvatarConversation(previous,message){
 const state={...initial(),...(previous||{})};
 if(!message||typeof message!=="object"||Array.isArray(message)||typeof message.type!=="string")return state;
 switch(message.type){
  case "tazvera-visemes":
   state.visemes=Array.isArray(message.frames)?message.frames:null;
   state.audioTimeMs=0;
   state.speaking=!!(state.visemes&&state.visemes.length);
   break;
  case "tazvera-audio-clock":
   state.audioTimeMs=finiteRange(message.time_ms,0,600000,state.audioTimeMs);
   break;
  case "tazvera-talk":
   state.speaking=message.on===true;
   state.visemes=null;state.audioTimeMs=0;
   break;
  case "tazvera-listening":
   state.listening=message.on===true;
   break;
  case "tazvera-emotion":
   state.emotion=typeof message.emotion==="string"&&EMOTIONS.has(message.emotion.trim().toLowerCase())
    ?message.emotion.trim().toLowerCase():"neutral";
   break;
  case "tazvera-visemes-stop":
   state.speaking=false;state.visemes=null;state.audioTimeMs=0;state.mouthOpen=0;
   break;
  case "tazvera-state":
   if(message.state&&typeof message.state==="object"&&!Array.isArray(message.state)){
    state.mouthOpen=finiteRange(message.state.mouth_open,0,1,0);
    state.browRaise=finiteRange(message.state.brow_raise,0,1,0);
   }
   break;
  case "tazvera-reset":
   return {...initial(),revision:state.revision+1};
  default:return state;
 }
 state.revision=(Number.isInteger(state.revision)?state.revision:0)+1;
 return state;
}
export function createAvatarConversationState(onChange){
 let state=initial(),disposed=false;
 function dispatch(message){
  if(disposed)return state;
  const next=reduceAvatarConversation(state,message);
  if(next===state)return state;
  if(next.revision===state.revision)return state;
  state=Object.freeze(next);
  if(typeof onChange==="function")onChange(state,message);
  return state;
 }
 function reset(){return dispatch({type:"tazvera-reset"})}
 function dispose(){if(disposed)return;disposed=true;state=initial()}
 return Object.freeze({
  dispatch,reset,dispose,
  get snapshot(){return state},
  get disposed(){return disposed}
 });
}
