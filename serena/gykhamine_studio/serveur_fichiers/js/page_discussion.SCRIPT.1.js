(()=>{const cote=document.getElementById("nbcote");if(!cote)return;
 const boite=document.createElement("div");boite.id="nblogo";
 for(const e of document.querySelectorAll("body>img.serena,body>.nom.serena"))boite.append(e.cloneNode(true));
 cote.prepend(boite);document.getElementById("nbk").open=true})();