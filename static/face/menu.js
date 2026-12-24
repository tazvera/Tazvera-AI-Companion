// The long technical lists sit under one closed "उन्नत" heading.
(function(){
 var panels=document.querySelectorAll("#drawer details.panel");
 if(!panels.length)return;
 var more=document.createElement("details"),title=document.createElement("summary");
 more.id="advanced";title.textContent="उन्नत";more.appendChild(title);
 panels[0].parentNode.insertBefore(more,panels[0]);
 panels.forEach(function(p){more.appendChild(p)});
})();
