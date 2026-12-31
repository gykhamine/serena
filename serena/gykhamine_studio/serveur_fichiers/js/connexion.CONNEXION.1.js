const T=__JS__,$=i=>document.getElementById(i);try{localStorage.removeItem("code");sessionStorage.removeItem("onglet");sessionStorage.removeItem("admin")}catch(e){}
$("v").onclick=()=>{const v=$("c").type=="password";$("c").type=v?"text":"password";$("v").textContent=v?"__masquer_code__":"__voir_code__"};
const post=(u,corps)=>fetch(u,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
$("f").onsubmit=async e=>{e.preventDefault();$("b").disabled=true;$("m").textContent="";
try{if(!$("o").hidden){const r=await post("/otp",$("o").value.trim());if(!r.ok)throw T.otp_faux}
const r=await post("/connexion");if(r.status==428){$("o").hidden=false;$("o").required=true;$("b").textContent="__otp_valider__";$("o").focus()}
else if(r.ok){const u=await r.text();try{u&&sessionStorage.setItem("adr",u)}catch(x){}return location.reload()}else throw await r.text()||T.refus}catch(x){$("m").textContent=typeof x=="string"?x:T.echec+" : "+(x?.name=="TypeError"?T.err_reseau.replace("{0}",location.host):x)}$("b").disabled=false};
const scan=decodeURIComponent(location.hash.slice(1));if(scan){history.replaceState(null,"",location.pathname);$("c").value=scan;$("f").requestSubmit()}