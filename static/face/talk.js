(function(){
 function face(on){var f=document.getElementById('faceFrame');if(f&&f.contentWindow)f.contentWindow.postMessage({type:'tazvera-talk',on:on},'*')}
 window.tazveraDeviceSpeak=function(text){
  if(!window.speechSynthesis)return false;
  speechSynthesis.cancel();
  var u=new SpeechSynthesisUtterance(text);
  u.lang=/[\u0900-\u097F]/.test(text)?(document.getElementById('lang').value==='mr'?'mr-IN':'hi-IN'):'en-IN';
  u.onstart=function(){document.body.classList.add("saying");face(true)};u.onend=u.onerror=function(){document.body.classList.remove("saying");face(false)};
  speechSynthesis.speak(u);return true;
 };
 var R=window.SpeechRecognition||window.webkitSpeechRecognition;var mic=document.getElementById("mic");
 if(!R){mic.style.display='none';return}
 mic.addEventListener("click",function(){
  var r=new R(),l=document.getElementById('lang').value;
  r.lang=l==='mr'?'mr-IN':l==='en'?'en-IN':'hi-IN';
  r.onstart=function(){mic.classList.add("on")};
  r.onend=function(){mic.classList.remove("on")};
  r.onresult=function(e){document.getElementById('m').value=e.results[0][0].transcript;document.getElementById('send').click()};
  r.start();
 });
})();
