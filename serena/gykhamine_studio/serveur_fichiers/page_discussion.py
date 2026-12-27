"""Habillage « conversation » du Notebook : ce qu'on écrit est une bulle à droite, le retour une bulle de Serena à gauche.

Visuel seulement : les cellules, leurs boutons et leurs retours sont ceux de page_nocode (classes nb-cel, nb-moi, nb-ret)."""

SCRIPT = r"""<style>
/* le Notebook prend toute la largeur ; l'en-tête et les autres onglets ne changent pas */
body:has(#nbk:not([hidden])){max-width:none;padding-left:.6em;padding-right:.6em}
#nbk{border:0;padding:0;--nbl:min(15em,58vw)}
/* barre latérale du Notebook */
/* écran large : la barre pousse les cellules ; téléphone : elle passe par-dessus, les cellules gardent leur largeur */
@media(min-width:56em){#nbk.nb-cote{padding-left:var(--nbl)}}
@media(max-width:55.99em){#nbcote{box-shadow:.3em 0 1em #0004}}
#nbk:not(.nb-cote) #nbcote{display:none}
#nbcote{position:fixed;left:0;top:var(--nbhaut,0px);bottom:0;width:var(--nbl);box-sizing:border-box;overflow:auto;padding:.6em .6em 4.5em;display:flex;flex-direction:column;gap:.6em;background:Canvas;border-right:1px solid rgba(88,128,184,.45);z-index:3}
#nbcote>:not([popover]){flex:none;width:100%!important;max-width:100%;margin:0!important;box-sizing:border-box}
#nbvolet{position:fixed;left:.6em;bottom:.8em;z-index:4;width:auto}
#nbk .nb-cel{display:flex;flex-direction:column;gap:.5em;border:0!important;padding:0!important;margin:1.4em 0!important}
#nbk .nb-moi{align-self:flex-end;box-sizing:border-box;width:92%;min-width:0;padding:.6em .8em;border:1px solid rgba(88,128,184,.45);border-radius:1.2em .3em 1.2em 1.2em;background:rgba(88,128,184,.18)}
#nbk .nb-ret:not(:empty){align-self:flex-start;box-sizing:border-box;width:fit-content;min-width:min(16em,92%);max-width:92%;padding:.5em .8em;border:1px solid #8884;border-radius:.3em 1.2em 1.2em 1.2em;background:#8881}
#nbk .nb-ret:not(:empty)::before{content:"Serena";display:block;margin-bottom:.3em;padding-left:1.8em;font-size:.85em;font-weight:700;background:url(/icone.png) left center/1.4em no-repeat}
/* question posée par la cellule (input) : c'est Serena qui parle */
#nbk .nb-cel>dialog.integre{align-self:flex-start;width:min(92%,40em)!important;margin:0!important;border-radius:.3em 1.2em 1.2em 1.2em}
/* onglet Notebook seulement : le logo quitte la page et se place en haut de la barre latérale */
body:has(#nbk:not([hidden]))>:is(img.serena,.nom.serena){display:none}
#nblogo .nom{margin:.2em 0 0}
/* la page est dédiée aux cellules : pas de titre « Notebook » au-dessus, la carte reste ouverte */
#nbk>summary{display:none}
</style>
<script>(()=>{const cote=document.getElementById("nbcote");if(!cote)return;
 const boite=document.createElement("div");boite.id="nblogo";
 for(const e of document.querySelectorAll("body>img.serena,body>.nom.serena"))boite.append(e.cloneNode(true));
 cote.prepend(boite);document.getElementById("nbk").open=true})();</script>"""
