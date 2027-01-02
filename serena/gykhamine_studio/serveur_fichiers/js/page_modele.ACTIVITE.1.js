(()=>{let dernier=0;
const dire=async geste=>{try{const r=await fetch("/actif"+(geste?"?geste=1":""),{method:"POST"});if(r.status==401&&!window.envois?.())location.reload()}catch(e){}};
const geste=e=>{if(e.isTrusted&&Date.now()-dernier>60000){dernier=Date.now();dire(true)}};
for(const t of ["pointerdown","keydown","input","wheel","touchmove"])addEventListener(t,geste,{capture:true,passive:true});
setInterval(()=>dire(false),60000);document.addEventListener("visibilitychange",()=>{if(!document.hidden)dire(false)})})();