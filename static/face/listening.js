/** Listening-state adapter; gaze controller owns the head nod to avoid bone-write conflicts. */
export function createListening(){
 let active=false,disposed=false;
 function setListening(value){if(disposed)return false;active=!!value;return true}
 function update(){if(disposed)return}
 function isListening(){return !disposed&&active}\n function dispose(){if(disposed)return;disposed=true;active=false}
 return Object.freeze({setListening,update,isListening,dispose,get disposed(){return disposed}});
}
