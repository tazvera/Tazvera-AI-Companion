/** Listening-state adapter; gaze controller owns the head nod to avoid bone-write conflicts. */
export function createListening(){
 let active=false;
 function setListening(value){active=!!value}
 function update(){}
 function isListening(){return active}
 return {setListening,update,isListening};
}
