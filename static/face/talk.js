(function(){
 function face(on){var f=document.getElementById('faceFrame');if(f&&f.contentWindow)f.contentWindow.postMessage({type:'tazvera-talk',on:on},'*')}
 function listen(on){var f=document.getElementById('faceFrame');if(f&&f.contentWindow)f.contentWindow.postMessage({type:'tazvera-listening',on:on},'*')}
 function tell(t){var s=document.getElementById("says");if(s)s.textContent=t}
 function quiet(){document.body.classList.remove("saying");face(false)}
 window.tazveraDeviceSpeak=function(text){
  if(!window.speechSynthesis){tell("इस ब्राउज़र में आवाज़ नहीं है। Chrome में खोलिए।");return false}
  speechSynthesis.cancel();
  var u=new SpeechSynthesisUtterance(text);
  u.lang=/[\u0900-\u097F]/.test(text)?(document.getElementById('lang').value==='mr'?'mr-IN':'hi-IN'):'en-IN';
  var voices=speechSynthesis.getVoices(),two=u.lang.slice(0,2);
  if(voices.length&&two!=='en'){
   // A Marathi reply can be read by a Hindi voice: both are Devanagari.
   var found=voices.filter(function(v){return v.lang.indexOf(two)===0})[0]||voices.filter(function(v){return v.lang.indexOf('hi')===0})[0];
   if(found){u.voice=found;u.lang=found.lang}
   else{tell("इस कंप्यूटर में हिंदी आवाज़ नहीं है। Windows की Settings में Time & Language, फिर Speech से Hindi जोड़िए।");return false}
  }
  u.onstart=function(){tell("");document.body.classList.add("saying");face(true)};
  u.onend=u.onerror=quiet;
  speechSynthesis.speak(u);return true;
 };
 var R=window.SpeechRecognition||window.webkitSpeechRecognition;
 var mic=document.getElementById("mic");
 var WHY={"not-allowed":"माइक की इजाज़त नहीं मिली। ऊपर पते के पास ताले के निशान से Microphone को Allow कीजिए।",
  "audio-capture":"कोई माइक नहीं मिला। माइक लगाकर दोबारा दबाइए।",
  "network":"आवाज़ पहचानने के लिए इंटरनेट चाहिए।",
  "no-speech":"कुछ सुनाई नहीं दिया। माइक दबाकर फिर बोलिए।"};
 var live=null;
 // An old warning should not follow the person to the other screen.
 var eye=document.getElementById("faceBtn");
 eye.addEventListener("click",function(){tell("")});
 mic.addEventListener("click",function(){
  if(!R){tell("इस ब्राउज़र में माइक से बोलना नहीं चलता। Chrome में खोलिए।");return}
  if(live){live.stop();return}
  if(window.speechSynthesis)speechSynthesis.cancel();
  quiet();tell("");
  var r=new R(),l=document.getElementById('lang').value;
  live=r;
  r.lang=l==='mr'?'mr-IN':l==='en'?'en-IN':'hi-IN';
  r.onstart=function(){mic.classList.add("on");listen(true)};
  r.onend=function(){live=null;mic.classList.remove("on");listen(false)};
  r.onerror=function(e){tell(WHY[e.error]||"माइक चालू नहीं हो पाया।")};
  r.onresult=function(e){document.getElementById('m').value=e.results[0][0].transcript;document.getElementById('send').click()};
  r.start();
 });
})();
