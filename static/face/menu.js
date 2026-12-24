// The long technical lists sit under one closed "उन्नत" heading.
(function(){
 var panels=document.querySelectorAll("#drawer details.panel");
 if(!panels.length)return;
 var more=document.createElement("details"),title=document.createElement("summary");
 more.id="advanced";title.textContent="उन्नत";more.appendChild(title);
 panels[0].parentNode.insertBefore(more,panels[0]);
 panels.forEach(function(p){more.appendChild(p)});
})();
// Technical status lines belong under "उन्नत" too.
(function(){
 var more=document.getElementById("advanced");
 if(!more)return;
 ["brain","caps","nextStep","machineWarn"].forEach(function(id){
  var line=document.getElementById(id);
  if(line)more.appendChild(line);
 });
 var head=document.getElementById("brain");
 var titles=document.querySelectorAll("#drawer h2.drawer__title");
 if(head&&titles.length)titles[0].hidden=true;
})();
