"""page_hub — l'onglet « Serena Hub » du serveur de fichiers : mêmes fonctions que widgets/serena_hub_dialog.py, sans GTK.

Sources, cartes, README en texte brut, captures, installation, vérification et mise à jour. La mise à jour de Serena
elle-même (type « serena ») reste à l'onglet « Serena ». Tests : tests/test_page_hub.py
"""
from __future__ import annotations

import base64
import html
import json
import shutil
import tempfile
import threading
import unicodedata
from pathlib import Path
from types import SimpleNamespace

from . import github_source, hub_cache as cache, hub_installes as hi, serena_hub as hub

ACTIONS = ("sources", "ajouter", "retirer", "cartes", "lire", "installer", "verifier", "maj")


def _image(octets) -> str:
    """Image en adresse data: ; « » si absente, trop grosse ou d'un format inconnu."""
    if not octets or len(octets) > 3 * 1024 * 1024:
        return ""
    for debut, genre in ((b"\x89PNG", "png"), (b"\xff\xd8", "jpeg"), (b"GIF8", "gif"), (b"RIFF", "webp")):
        if octets.startswith(debut):
            return f"data:image/{genre};base64," + base64.b64encode(octets).decode()
    return ""


def _normer(texte) -> str:
    """Sans accents ni majuscules, pour la recherche."""
    return "".join(c for c in unicodedata.normalize("NFKD", str(texte)) if not unicodedata.combining(c)).casefold()


class PageHub:
    def __init__(self, app, fichier_sources, apres_maj=lambda dossier: None):
        self.app, self.fichier, self.apres_maj = app, Path(fichier_sources), apres_maj
        self.noms, self.mises, self.proposes = {}, {}, {}
        self.verrou = threading.Lock()     # une installation ou mise à jour à la fois

    @property
    def cfg(self):
        return self.app.config or {}

    def action(self, nom: str, d: dict, textes: dict) -> dict:
        if nom not in ACTIONS:
            raise ValueError(nom)
        liste, choisie = hub.sources_charger(self.fichier)
        if nom == "sources":
            return self._sources(liste, choisie)
        if nom == "ajouter":
            s = hub.source(str(d.get("genre")), str(d.get("hote") or ""), str(d.get("compte") or ""))
            if s not in liste:
                liste.append(s)
            hub.sources_enregistrer(self.fichier, liste, liste.index(s))
            return self._sources(liste, liste.index(s))
        i = int(d.get("s", choisie))
        if not 0 <= i < len(liste):
            raise ValueError("source")
        src, tor = liste[i], bool(d.get("tor"))
        if nom == "retirer":
            if i:
                del liste[i]
                hub.sources_enregistrer(self.fichier, liste, 0)
            return self._sources(liste, 0 if i else choisie)
        if nom == "cartes":
            if i != choisie:
                hub.sources_enregistrer(self.fichier, liste, i)
            force = bool(d.get("actualiser"))
            if force:
                hub.oublier_clones()
            noms = self.noms[src] = cache.depots(tor, src, force)
            mots = _normer(d.get("q") or "").split()
            if mots:     # toutes les pages : nom du dépôt, plus la fiche si elle a déjà été lue (aucune requête de plus)
                noms = [n for n in noms if all(m in self._texte_recherche(src, n) for m in mots)]
            pages = max(1, -(-len(noms) // hub.PAR_PAGE))
            page = max(0, min(int(d.get("page", 0)), pages - 1))
            cartes = [self._carte(f) for f in cache.fiches(noms[page * hub.PAR_PAGE:(page + 1) * hub.PAR_PAGE], tor, src, force)]
            return {"cartes": cartes, "page": page, "pages": pages, "total": len(noms)}
        depot = str(d.get("depot"))
        if depot not in self.noms.get(src, ()):      # seuls les dépôts listés : jamais un nom libre venu de la page
            raise ValueError(textes["hub_recharger"])
        f = cache.fiche(depot, tor, src)
        if nom == "lire":
            return {"texte": cache.readme(depot, tor, src) or textes["hub_sans_readme"],
                    "captures": [x for x in map(_image, cache.captures(depot, f["captures"], tor, src)) if x]}
        if f["type"] == "serena":
            raise ValueError(textes["hub_serena"])
        if not src.officielle and nom != "verifier" and not d.get("tiers"):
            return {"confirmer": "tiers", "texte": textes["hub_tiers"].format(hub.adresse(depot, src))}
        if not self.verrou.acquire(blocking=False):
            raise ValueError(textes["serena_occupe"])
        try:
            if nom == "installer":
                return self._installer(f, tor, str(d.get("meme") or ""), textes)
            return self._verifier(f, tor, textes) if nom == "verifier" else self._appliquer(f, textes)
        finally:
            self.verrou.release()

    # ── sources et cartes ───────────────────────────────────────────────────────────────────────────────────
    @staticmethod
    def _sources(liste, choisie):
        return {"sources": [s.libelle() for s in liste], "choisie": choisie}

    def _texte_recherche(self, src, depot):
        f = cache.fiche_en_cache(src, depot) or {}
        return _normer(" ".join([depot, *(str(f.get(k) or "") for k in ("nom", "type", "developpeur", "compte", "description"))]))

    def _carte(self, f):
        return {**{k: f[k] for k in ("depot", "nom", "type", "version", "date", "developpeur", "compte", "description")}, "etat": f.get("etat", ""),
                "logo": _image(f["logo"]), "installe": f["type"] != "serena" and self._local(f) is not None}

    # ── ce qui est déjà là (mêmes règles que la fenêtre du Hub) ─────────────────────────────────────────────
    def _addons(self, genre):
        from .widgets import addon_update
        from .widgets.plugin_loader import get_plugins_dir
        return [a for a in addon_update.lister(get_plugins_dir(self.cfg), self.app.extensions.root()) if a.kind == genre]

    def _projets(self) -> Path:
        from .config import get_projects_root
        return Path(get_projects_root(self.cfg.get("work_dir")))

    def _local(self, f):
        d, ty, src = f["depot"], f["type"], f["source"]
        m = hi.memorise(hub.cle(d, src), hi.chemin_cache())
        if ty in ("plugin", "extension"):
            adr = hub.adresse(d, src)
            return next((a for a in self._addons(ty) if (a.origine and a.origine.get("genre") == "git" and hi.meme_depot(a.origine.get("valeur", ""), adr))
                         or (m and a.dossier.resolve() == m.resolve())), None)
        if m:
            return m
        if ty == "blackops":
            from . import blackops
            c = blackops.dossier(self.cfg)
            return c if blackops.trouver_manage(c) else None
        return hi.projet_par_nom(self._projets(), d) if src.officielle else None

    def _candidats(self, f):
        ty = f["type"]
        if ty in ("plugin", "extension"):
            return [a.dossier for a in self._addons(ty)]
        if ty == "blackops":
            from . import blackops
            c = blackops.dossier(self.cfg)
            return [c] if c.is_dir() else []
        return hi.sous_dossiers(self._projets())

    # ── installer ───────────────────────────────────────────────────────────────────────────────────────────
    def _installer(self, f, tor, meme, textes):
        d, ty, src = f["depot"], f["type"], f["source"]
        k, cache = hub.cle(d, src), hi.chemin_cache()
        if self._local(f) is not None:
            return {"installe": True, "texte": textes["hub_installe"]}
        propose = self.proposes.pop(k, None)
        if meme == "oui" and propose:
            hi.associer(k, ty, propose, cache)
            if ty in ("plugin", "extension"):
                from .widgets import addon_update
                addon_update.lire_origine(propose) or addon_update.ecrire_origine(propose, "git", hub.adresse(d, src))
            return {"installe": True, "texte": textes["hub_installe"]}
        if meme == "non" and propose:
            hi.refuser(k, propose, cache)
        cands, ecarte = self._candidats(f), hi.refuses(k, cache)
        if any(str(Path(c).resolve()) not in ecarte for c in cands):
            r = hi.plus_ressemblant(hi.empreintes_depot(d, tor, src), cands, ecarte)
            if r:
                self.proposes[k] = r[0]
                return {"confirmer": "meme", "texte": textes["hub_meme"].format(r[0], r[1])}
        adr = hub.adresse(d, src)
        if ty == "plugin":
            from .widgets.plugin_install import install_from_github
            from .widgets.plugin_loader import get_plugins_dir
            noms = install_from_github(get_plugins_dir(self.cfg), adr, via_tor=tor, ask_credentials=False)
        elif ty == "extension":
            from .widgets import extension_install
            noms = extension_install.install_from_github(self.app.extensions.root(), adr, via_tor=tor, ask_credentials=False)[0]
        else:
            noms = [str(self._dossier(f, adr, tor, textes))]
        if not noms:
            raise ValueError(textes["hub_rien"])
        return {"installe": True, "texte": textes["hub_installe"] + " : " + ", ".join(noms), "projet": ty not in ("plugin", "extension", "blackops")}

    def _dossier(self, f, adr, tor, textes) -> Path:
        """Projet (ou Black Ops) : un nouveau dossier ; un dossier occupé n'est jamais écrasé."""
        d, ty, src = f["depot"], f["type"], f["source"]
        if ty == "blackops":
            from . import blackops
            dest = Path(blackops.dossier(self.cfg))
        else:
            dest = self._projets() / d
            if not src.officielle and dest.is_dir() and any(dest.iterdir()):
                dest = dest.with_name(f"{d}-{'git' if src.genre == 'git' else src.compte.replace('/', '-')}")
        if dest.exists() and any(dest.iterdir()):
            raise ValueError(textes["hub_existe"].format(dest))
        dest.parent.mkdir(parents=True, exist_ok=True)
        got = github_source.fetch(adr, dest.parent, via_tor=tor, ask_credentials=False)
        try:
            if dest.exists():
                dest.rmdir()
            shutil.move(str(got.path), str(dest))
        finally:
            got.cleanup()
        hi.associer(hub.cle(d, src), ty, dest, hi.chemin_cache())
        return dest

    # ── vérifier puis mettre à jour : rien n'est supprimé ───────────────────────────────────────────────────
    def _plan(self, f, loc, tor):
        if f["type"] in ("plugin", "extension"):
            from .widgets import addon_update
            m = addon_update.analyser(loc, via_tor=tor, ask_credentials=False)
            m.plan.supprimes.clear()
            return SimpleNamespace(plan=m.plan, cible=loc.dossier, nettoyer=m.nettoyer, addon=m)
        from . import serena_update as maj
        tmp = Path(tempfile.mkdtemp(prefix=".__hub_maj_"))
        try:
            got = github_source.fetch(hub.adresse(f["depot"], f["source"]), tmp, via_tor=tor, ask_credentials=False)
            plan = maj.analyser("dossier", str(got.path), "", loc, projet=True)
            plan.supprimes.clear()
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        return SimpleNamespace(plan=plan, cible=loc, nettoyer=lambda: (plan.nettoyer(), shutil.rmtree(tmp, ignore_errors=True)), addon=None)

    def _verifier(self, f, tor, textes):
        k, loc = hub.cle(f["depot"], f["source"]), self._local(f)
        if loc is None:
            return {"installe": False, "texte": textes["hub_absent"]}
        ancienne = self.mises.pop(k, None)
        ancienne and ancienne.nettoyer()
        mise = self._plan(f, loc, tor)
        p = mise.plan
        if p.vide:
            mise.nettoyer()
            return {"installe": True, "texte": textes["hub_a_jour"]}
        self.mises[k] = mise
        return {"installe": True, "maj": True, "texte": textes["hub_dispo"].format(len(p.nouveaux), len(p.modifies)),
                "fichiers": sorted([*p.nouveaux, *p.modifies])}

    def _appliquer(self, f, textes):
        mise = self.mises.pop(hub.cle(f["depot"], f["source"]), None)
        if mise is None:
            raise ValueError(textes["hub_recharger"])
        if mise.addon:
            from .widgets import addon_update
            addon_update.appliquer(mise.addon)
        else:
            from . import serena_update as maj
            try:
                maj.appliquer(mise.plan, mise.cible)
            finally:
                mise.nettoyer()
        if f["type"] == "blackops":
            from . import blackops
            blackops.en_marche() and blackops.redemarrer(self.app.config)
        self.apres_maj(mise.cible)
        return {"installe": True, "texte": textes["hub_maj_ok"]}


# ── l'onglet ────────────────────────────────────────────────────────────────────────────────────────────────
_ONGLET = r"""<details class="carte" open id="hb" data-onglet="Serena Hub"><summary>Serena Hub</summary>
<label for="hbs">__source__</label><select id="hbs"></select>
<details><summary>__ajouter__</summary><select id="hbg"><option value="github">GitHub</option><option value="gitlab">GitLab</option><option value="gitea">Gitea / Forgejo</option><option value="git">Git</option></select>
<input id="hbh" placeholder="__serveur__" autocapitalize="none"><input id="hbc" placeholder="__compte__" autocapitalize="none"><button id="hba" type="button">__ouvrir__</button><button id="hbr" type="button">__retirer__</button></details>
<label><input id="hbt" type="checkbox" style="display:inline;width:auto"> Tor</label><button id="hbv" type="button">__actualiser__</button>
<input id="hbq" type="search" placeholder="__chercher__" aria-label="__chercher__" autocomplete="off" autocapitalize="none">
<div id="hbl"></div><div><button id="hbp" type="button" hidden>◀</button> <span id="hbn"></span> <button id="hbx" type="button" hidden>▶</button></div></details>
<script>(()=>{const L=__JSON__,h=i=>document.getElementById(i),el=(n,p={})=>Object.assign(document.createElement(n),p);let page=0,charge=false,tour=0,delai;
let vu="";
async function appel(action,d={},muet=false){const w=muet?{fin(){}}:attente(L.cours);try{const r=await fetch("/hub?action="+action,{method:"POST",headers:{"X-Code":h("c").value.trim()},body:JSON.stringify({s:+h("hbs").value||0,tor:h("hbt").checked,...d})});
const j=await r.json().catch(()=>({}));if(!r.ok||r.status==202){muet||noter(j.texte||L.echec+" ("+r.status+")",false);return null}return j}catch(e){muet||noter(motifErreur(e),false);return null}finally{w.fin()}}
function sources(j){h("hbs").replaceChildren(...j.sources.map((t,i)=>new Option(t,i)));h("hbs").value=j.choisie;h("hbr").disabled=!j.choisie}
async function cartes(n=0,actualiser=false){const t=++tour,j=await appel("cartes",{page:n,actualiser,q:h("hbq").value.trim()});if(!j||t!=tour)return;charge=true;page=j.page;vu=JSON.stringify(j);dessiner(j)}
function dessiner(j){h("hbl").replaceChildren(...j.cartes.map(carte));
h("hbn").textContent=(page+1)+" / "+j.pages+" · "+j.total;h("hbp").hidden=!page;h("hbx").hidden=page+1>=j.pages}
function carte(f){const c=el("div",{className:"carte t-"+f.type});if(f.logo)c.append(el("img",{src:f.logo,alt:"",style:"width:6em;height:6em;object-fit:contain"}));
c.append(el("h3",{textContent:f.nom}),el("p",{textContent:[f.type,f.etat,f.version,f.date,f.developpeur,f.compte].filter(Boolean).join(" · ")}),el("p",{textContent:f.description}));
const lire=el("button",{type:"button",textContent:L.explorer}),zone=el("dialog",{style:"width:min(40em,94vw);max-height:85vh;box-sizing:border-box;overflow:auto;padding:0 1em 1em;border:1px solid #8886;border-radius:.8em;background:Canvas;color:CanvasText"}),etat=el("p",{style:"white-space:pre-wrap;overflow-wrap:anywhere"});
lire.onclick=async()=>{if(zone.childNodes.length){zone.showModal();return}lire.disabled=true;const j=await appel("lire",{depot:f.depot});lire.disabled=false;if(!j||zone.childNodes.length)return;
const g=el("div",{style:"display:flex;gap:.5em;overflow-x:auto"});g.append(...j.captures.map(src=>el("img",{src,alt:"",style:"height:14em"})));
const tete=el("div",{style:"position:sticky;top:0;display:flex;justify-content:space-between;align-items:center;gap:.5em;background:Canvas;padding:.6em 0"});
tete.append(el("b",{textContent:f.nom}),el("button",{type:"button",textContent:T.fermer,style:"width:auto;flex:none;margin:0",onclick:()=>zone.close()}));
zone.append(tete,el("p",{textContent:f.description}),g,el("pre",{textContent:j.texte,style:"white-space:pre-wrap;overflow-wrap:anywhere"}));zone.showModal()};
c.append(lire);
if(f.type=="serena")c.append(el("p",{textContent:L.serena}));else{const b=el("button",{type:"button"});let mode=f.installe?"verifier":"installer";const nommer=()=>b.textContent=L[mode];nommer();
b.onclick=async()=>{if(mode=="maj"&&!await demander(L.maj+" ?"))return;b.disabled=true;const d={depot:f.depot};let j=await appel(mode,d);
while(j&&j.confirmer){const oui=await demander(j.texte);if(j.confirmer=="tiers"){if(!oui){j=null;break}d.tiers=true}else d.meme=oui?"oui":"non";j=await appel(mode,d)}
if(j){etat.textContent=[j.texte,...(j.fichiers||[])].join("\n");noter(j.texte);mode=j.maj?"maj":j.installe?"verifier":"installer";nommer();if(j.projet)liste()}b.disabled=false};c.append(b)}
c.append(etat,zone);return c}
setInterval(async()=>{if(!charge||document.hidden||h("hbl").querySelector("dialog[open],button:disabled"))return;const t=tour,j=await appel("cartes",{page,q:h("hbq").value.trim()},true);
if(j&&t==tour&&JSON.stringify(j)!=vu){vu=JSON.stringify(j);page=j.page;dessiner(j)}},60000);
h("hbq").oninput=()=>{clearTimeout(delai);delai=setTimeout(async()=>{if(!h("hbs").options.length){const j=await appel("sources");if(!j)return;sources(j)}cartes()},400)};
h("hbs").onchange=()=>{h("hbr").disabled=!+h("hbs").value;cartes()};
h("hbv").onclick=async()=>{if(!h("hbs").options.length){const j=await appel("sources");if(!j)return;sources(j)}cartes(page,charge)};
h("hbp").onclick=()=>cartes(page-1);h("hbx").onclick=()=>cartes(page+1);
h("hba").onclick=async()=>{const j=await appel("ajouter",{genre:h("hbg").value,hote:h("hbh").value,compte:h("hbc").value});if(j){sources(j);cartes()}};
h("hbr").onclick=async()=>{const j=await appel("retirer");if(j){sources(j);cartes()}};
})()</script>"""


def onglet(textes: dict) -> str:
    t = {k[4:]: v for k, v in textes.items() if k.startswith("hub_")}
    page = _ONGLET
    for k in ("source", "ajouter", "serveur", "compte", "ouvrir", "retirer", "actualiser"):
        page = page.replace(f"__{k}__", html.escape(t[k]))
    page = page.replace("__chercher__", html.escape(textes["fp_chercher"]))
    return page.replace("__JSON__", json.dumps(t).replace("<", "\\u003c"))
