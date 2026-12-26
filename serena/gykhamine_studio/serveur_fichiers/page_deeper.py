"""Onglet « Deeper » du serveur de fichiers : l'interface de connexion seule, en pop-up (choix de l'IA, adresse, iframe)."""
import html

try:
    from ..config import WEB_AI_LINKS
except ImportError:   # module chargé hors du paquet : la saisie d'adresse reste disponible
    WEB_AI_LINKS = {}

_SCRIPT = r"""<style>#dpd{box-sizing:border-box;width:96vw;max-width:60em;height:90vh;max-height:90vh;padding:.5em;border:1px solid #8886;border-radius:.8em;background:Canvas;color:CanvasText}
#dpd[open]{display:flex;flex-direction:column;gap:.4em}#dpd::backdrop{background:#0008}
#dpd select,#dpd input,#dpd button{box-sizing:border-box;margin:0}#dpd select,#dpd input{width:100%}
#dpd .dpl{display:flex;gap:.4em}#dpd .dpl>button{flex:1;width:auto}
#dpf{flex:1;min-height:0;width:100%;border:1px solid #8886;border-radius:.5em;background:#fff}</style>
<script>(()=>{const $=i=>document.getElementById(i),carte=$("dp"),d=$("dpd"),ia=$("dps"),u=$("dpu"),cadre=$("dpf");
// seules les adresses web : « claude.ai » est complété, « javascript: » est refusé
const adresse=()=>{let v=u.value.trim();if(!v)return"";if(!/^https?:\/\//i.test(v))v="https://"+v;try{return new URL(v).href}catch(e){return""}};
const charger=()=>{const a=adresse();if(!a)return;u.value=a;cadre.src=a;try{localStorage.setItem("deeper",a)}catch(e){}};
const ouvrir=()=>{if(d.open)return;d.showModal();if(!cadre.getAttribute("src"))charger()};
try{u.value=localStorage.getItem("deeper")||""}catch(e){}
if(!u.value)u.value=ia.value;
ia.value=[...ia.options].some(o=>o.value==u.value.replace(/\/$/,""))?u.value.replace(/\/$/,""):"";
ia.onchange=()=>{if(ia.value){u.value=ia.value;charger()}};
u.onkeydown=e=>{if(e.key=="Enter"){e.preventDefault();charger()}};
$("dpg").onclick=charger;$("dpx").onclick=()=>d.close();$("dpo").onclick=ouvrir;
// fenêtre séparée : pour les sites qui refusent d'être affichés dans un cadre
$("dpw").onclick=()=>{const a=adresse();if(a)open(a,"_blank","popup,noopener,width=480,height=760")};
// le pop-up s'ouvre quand on choisit l'onglet
let cachee=carte.hidden;new MutationObserver(()=>{if(cachee&&!carte.hidden)ouvrir();if(carte.hidden)d.close();cachee=carte.hidden}).observe(carte,{attributes:true,attributeFilter:["hidden"]})})();
</script>"""


def onglet(textes: dict) -> str:
    t = {c: html.escape(textes["deeper_" + c]) for c in ("ouvrir", "ia", "adresse", "fenetre", "note")}
    fermer = html.escape(textes["fermer"])
    choix = "".join(f'<option value="{html.escape(u)}">{html.escape(n)}</option>' for n, u in WEB_AI_LINKS.items())
    return ('<details class="carte" open id="dp" data-onglet="Deeper"><summary>Deeper</summary>'
            f'<button id="dpo" type="button">{t["ouvrir"]}</button>'
            f'<dialog id="dpd" aria-label="Deeper"><select id="dps" aria-label="{t["ia"]}" title="{t["ia"]}">{choix}<option value="">URL</option></select>'
            f'<input id="dpu" type="url" inputmode="url" autocapitalize="none" spellcheck="false" placeholder="https://…" aria-label="{t["adresse"]}">'
            f'<div class="dpl"><button id="dpg" type="button">{t["ouvrir"]}</button><button id="dpw" type="button">{t["fenetre"]}</button>'
            f'<button id="dpx" type="button">{fermer}</button></div>'
            f'<small>{t["note"]}</small>'
            '<iframe id="dpf" title="Deeper" sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox" allow="clipboard-read; clipboard-write; microphone"></iframe>'
            '</dialog></details>' + _SCRIPT)
