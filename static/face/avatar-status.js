/**
 * Accessible status lifecycle for the in-frame avatar.
 * Keeps announcements concise and prevents stale asynchronous callbacks from
 * replacing a newer loading/error state.
 */
const STATES=Object.freeze(["loading","ready","error"]);
const MESSAGES=Object.freeze({
 loading:"चेहरा लोड हो रहा है…",
 ready:"",
 error:"चेहरा लोड नहीं हुआ। पुन्हा प्रयत्न करा."
});
export function createAvatarStatus(element){
 if(!element||typeof element.setAttribute!=="function")throw new TypeError("status element is required");
 let state="loading",message=MESSAGES.loading,attempt=0,disposed=false,progress=null;
 function render(){
  if(disposed)return;
  element.setAttribute("role",state==="error"?"alert":"status");
  element.setAttribute("aria-live",state==="error"?"assertive":"polite");
  element.setAttribute("aria-atomic","true");
  element.dataset.state=state;
  element.textContent=message;
  if(progress!==null)element.setAttribute("aria-label",message+" "+Math.round(progress*100)+"%");
  else element.removeAttribute("aria-label");
 }
 function setState(next,detail){
  if(disposed||!STATES.includes(next))return false;
  if(next==="ready"){state=next;message="";progress=null}
  else if(next==="loading"){state=next;message=typeof detail==="string"&&detail.trim()?detail:MESSAGES.loading;progress=null;attempt++}
  else{state=next;message=typeof detail==="string"&&detail.trim()?detail:MESSAGES.error;progress=null}
  render();return true;
 }
 function setProgress(value){
  if(disposed||state!=="loading")return false;
  const number=Number(value);
  if(!Number.isFinite(number))return false;
  progress=Math.max(0,Math.min(1,number));render();return true;
 }
 function isCurrent(token){return !disposed&&state==="loading"&&token===attempt}
 function token(){return attempt}
 function complete(tokenValue,next,detail){
  if(!isCurrent(tokenValue)||!(next==="ready"||next==="error"))return false;
  return setState(next,detail);
 }
 function dispose(){if(disposed)return;disposed=true;progress=null}
 render();
 return Object.freeze({
  setState,setProgress,isCurrent,token,complete,dispose,
  get state(){return state},
  get message(){return message},
  get attempt(){return attempt},
  get disposed(){return disposed}
 });
}
