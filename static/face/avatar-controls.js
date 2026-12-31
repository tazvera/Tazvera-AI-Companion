/**
 * Small keyboard-accessible controls for the embedded avatar.
 * Callbacks are injected by the renderer host; this module never owns model state.
 */
const STYLE=`
.tazvera-avatar-controls{position:fixed;right:12px;bottom:12px;z-index:20;display:flex;gap:8px;align-items:center;padding:7px;border:1px solid rgba(255,255,255,.22);border-radius:999px;background:rgba(7,25,20,.78);backdrop-filter:blur(12px);font:500 13px/1.2 system-ui,sans-serif;color:#fff}
.tazvera-avatar-controls button{min-width:40px;min-height:40px;padding:8px 12px;border:1px solid rgba(255,255,255,.24);border-radius:999px;background:rgba(255,255,255,.1);color:inherit;font:inherit;cursor:pointer}
.tazvera-avatar-controls button:hover{background:rgba(255,255,255,.2)}
.tazvera-avatar-controls button:focus-visible{outline:3px solid #b8f3d5;outline-offset:3px}
.tazvera-avatar-controls button[aria-pressed=true]{background:#b8f3d5;color:#103b2d}
.tazvera-avatar-controls [data-control=hide]{min-width:34px;padding-inline:9px}
@media(prefers-reduced-motion:reduce){.tazvera-avatar-controls button{transition:none;scroll-behavior:auto}}
@media(max-width:480px){.tazvera-avatar-controls{right:8px;bottom:8px;gap:5px;padding:5px}.tazvera-avatar-controls button{min-width:38px;min-height:38px;padding:7px 10px}}
`;
export function createAvatarControls(options={}){
 const documentRef=options.document||globalThis.document;
 if(!documentRef||typeof documentRef.createElement!=="function")return Object.freeze({dispose(){},setPaused(){},setVisible(){}});
 const host=options.container||documentRef.body;
 if(!host||typeof host.appendChild!=="function")return Object.freeze({dispose(){},setPaused(){},setVisible(){}});
 let disposed=false,paused=false,visible=true;
 const root=documentRef.createElement("div");
 root.className="tazvera-avatar-controls";
 root.setAttribute("role","group");
 root.setAttribute("aria-label","Avatar controls");
 const style=documentRef.createElement("style");style.textContent=STYLE;
 const pauseButton=documentRef.createElement("button");
 pauseButton.type="button";pauseButton.dataset.control="pause";
 pauseButton.setAttribute("aria-label","Pause avatar animation");
 pauseButton.setAttribute("aria-pressed","false");pauseButton.textContent="Ⅱ";
 const recenterButton=documentRef.createElement("button");
 recenterButton.type="button";recenterButton.dataset.control="recenter";
 recenterButton.setAttribute("aria-label","Recenter avatar gaze");recenterButton.textContent="◎";
 const hideButton=documentRef.createElement("button");
 hideButton.type="button";hideButton.dataset.control="hide";
 hideButton.setAttribute("aria-label","Hide avatar controls");hideButton.setAttribute("aria-expanded","true");hideButton.textContent="−";
 function setPaused(value){
  if(disposed)return;
  paused=!!value;
  pauseButton.setAttribute("aria-pressed",String(paused));
  pauseButton.setAttribute("aria-label",paused?"Resume avatar animation":"Pause avatar animation");
  pauseButton.textContent=paused?"▶":"Ⅱ";
 }
 function onPause(){if(disposed)return;setPaused(!paused);if(typeof options.onPauseChange==="function")options.onPauseChange(paused)}
 function onRecenter(){if(!disposed&&typeof options.onRecenter==="function")options.onRecenter()}
 function onHide(){if(disposed)return;setVisible(!visible)}
 function setVisible(value){
  if(disposed)return;
  visible=!!value;
  pauseButton.hidden=!visible;
  recenterButton.hidden=!visible;
  root.hidden=false;
  hideButton.setAttribute("aria-label",visible?"Hide avatar controls":"Show avatar controls");
  hideButton.setAttribute("aria-expanded",String(visible));
  hideButton.textContent=visible?"−":"+";
 }
 pauseButton.addEventListener("click",onPause);
 recenterButton.addEventListener("click",onRecenter);
 hideButton.addEventListener("click",onHide);
 root.append(pauseButton,recenterButton,hideButton);
 host.append(style,root);
 function dispose(){
  if(disposed)return;
  disposed=true;
  pauseButton.removeEventListener("click",onPause);
  recenterButton.removeEventListener("click",onRecenter);
  hideButton.removeEventListener("click",onHide);
  root.remove();style.remove();
 }
 return Object.freeze({dispose,setPaused,setVisible,get paused(){return paused},get visible(){return visible},get element(){return root}});
}
