// "देखिए": one picture, described aloud. The camera is closed right after.
(function(){
 var look=document.getElementById("look"),says=document.getElementById("says");
 function tell(t){says.textContent=t;if(window.tazveraDeviceSpeak)window.tazveraDeviceSpeak(t)}
 // A button that cannot work on this computer is not shown.
 look.hidden=true;
 fetch("/capabilities").then(function(r){return r.json()}).then(function(c){
  look.hidden=!(c.vision&&c.vision.can_describe);
 }).catch(function(){});
 look.addEventListener("click",function(){
  if(!navigator.mediaDevices){says.textContent="इस ब्राउज़र में कैमरा नहीं चलता।";return}
  if(!window.confirm("कैमरे से एक तस्वीर लेकर देखूँ?"))return;
  var stream,v=document.createElement("video");v.muted=true;v.playsInline=true;
  function stop(){if(stream)stream.getTracks().forEach(function(t){t.stop()})}
  look.disabled=true;says.textContent="देख रहा हूँ…";
  navigator.mediaDevices.getUserMedia({video:true}).then(function(s){
   stream=s;v.srcObject=s;return v.play();
  }).then(function(){return new Promise(function(done){setTimeout(done,700)})}).then(function(){
   var c=document.createElement("canvas");c.width=v.videoWidth||320;c.height=v.videoHeight||240;
   c.getContext("2d").drawImage(v,0,0,c.width,c.height);stop();
   var h={"Content-Type":"application/json"},k=document.getElementById("key").value;
   if(k)h["X-Tazvera-Key"]=k;
   return fetch("/vision/describe",{method:"POST",headers:h,body:JSON.stringify({
    frame_base64:c.toDataURL("image/jpeg",0.7).split(",")[1],camera_consent:true,
    question:"सामने क्या दिख रहा है? सरल हिंदी में दो छोटे वाक्यों में बताइए।"})});
  }).then(function(r){
   return r.json().then(function(b){
    if(r.ok)tell(b.text);
    else says.textContent="देख नहीं पाया। कंप्यूटर पर कैमरा सेटिंग और llava मॉडल जाँचिए।";
   });
  }).catch(function(){says.textContent="कैमरा चालू नहीं हो पाया।"})
   .then(function(){stop();look.disabled=false});
 });
})();
