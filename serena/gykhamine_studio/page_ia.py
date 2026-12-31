"""page_ia — onglet « IA Serena » : générer un nouveau fichier d'un projet (la modification est dans les fichiers du projet) avec l'IA de Serena (serveur local ou jeton).

L'IA ne fait que proposer le texte ; la page l'enregistre par /ecrire (le chemin d'un import classique : jamais d'écrasement
pour un nouveau fichier, contrôle de conflit et de syntaxe Python pour un fichier existant). Tests : tests/test_page_ia.py"""
from __future__ import annotations

import textwrap
import re
import html
import json
import socket
import threading
from pathlib import Path

MAX_TEXTE = 200_000


def _appel(cfg, payload):
    from .ai_engine.inference import _moteur_inference_appel
    return _moteur_inference_appel(cfg, payload)


def extraire(reponse: str, ext: str, original: str | None) -> str:
    """Le fichier contenu dans la réponse, sans rien retirer à l'intérieur : seules les balises ``` qui l'entourent partent.
    Le nettoyage des bulles de chat (répétitions, premier bloc seulement) abîmerait un fichier."""
    brut = reponse.strip()
    lignes = brut.split("\n")
    balises = [i for i, ligne in enumerate(lignes) if ligne.startswith("```")]
    entoure = len(balises) >= 2 and balises[0] == 0 and balises[-1] == len(lignes) - 1
    if ext.lower() in ("md", "markdown"):      # un Markdown a ses propres blocs
        entoure = entoure and lignes[0].strip().lower() in ("```", "```md", "```markdown")
        return "\n".join(lignes[1:-1]) if entoure else brut
    if any(ligne.startswith("```") for ligne in (original or "").split("\n")):
        return "\n".join(lignes[1:-1]) if entoure else brut
    if len(balises) < 2:
        return brut
    return "\n".join(lignes[balises[0] + 1:balises[1]])      # explications autour : le premier bloc

CONTEXTE = 12_000     # caractères de contexte envoyés au modèle local


class PageIA:
    def __init__(self, app, appel=_appel):
        self.app, self.appel = app, appel
        self.verrou = threading.Lock()     # une génération à la fois : un seul modèle

    def _config(self) -> dict:
        """La configuration, complétée par Black Ops quand il tourne et qu'aucune autre source d'IA ne répond."""
        from .model_rotation import inference_target
        cfg = self.app.config or {}
        if str(cfg.get("llama_url_externe") or "").strip() or inference_target(cfg)[0]:
            return cfg
        hote = cfg.get("llama_host") or "127.0.0.1"
        try:
            with socket.create_connection(("127.0.0.1" if hote == "0.0.0.0" else hote, int(cfg.get("llama_port") or 8080)), 1):
                return cfg
        except (OSError, ValueError):
            pass
        try:
            from . import blackops
            if blackops.en_marche():
                return {**cfg, "llama_url_externe": blackops.url_api(blackops.port(cfg))}
        except (ImportError, ValueError):
            pass
        return cfg

    def etat(self) -> dict:
        """Ce qui est activé : serveur local à l'écoute, moteur externe réglé (jeton)."""
        from .model_rotation import inference_target
        cfg = self._config()
        hote = cfg.get("llama_host") or "127.0.0.1"
        try:
            with socket.create_connection(("127.0.0.1" if hote == "0.0.0.0" else hote, int(cfg.get("llama_port") or 8080)), 1):
                serveur = True
        except (OSError, ValueError):
            serveur = False
        return {"serveur": serveur, "jeton": bool(str(cfg.get("llama_url_externe") or "").strip() or inference_target(cfg)[1] in ("externe", "libre"))}

    def disponible(self) -> bool:
        """Moteur externe réglé (jeton), aiguillage à chaud, ou serveur local qui écoute."""
        from .model_rotation import inference_target
        cfg = self._config()
        if str(cfg.get("llama_url_externe") or "").strip() or inference_target(cfg)[0]:
            return True
        hote = cfg.get("llama_host") or "127.0.0.1"
        try:
            with socket.create_connection(("127.0.0.1" if hote == "0.0.0.0" else hote, int(cfg.get("llama_port") or 8080)), 2):
                return True
        except (OSError, ValueError):
            return False

    def generer(self, nom: str, contenu: str | None, instruction: str, textes: dict, bloc: int | None = None, vue: str = "") -> str:
        """Texte complet du fichier `nom` ; contenu=None : nouveau fichier. ValueError (message pour la page) sinon.
        bloc : seul ce bloc du découpage est régénéré (même consigne que l'IA par bloc de Serena), et lui seul est rendu."""
        from . import authors
        from .database import prompt_systeme
        from .i18n import t_prompt
        if not instruction.strip():
            raise ValueError(textes["ia_consigne_vide"])
        if contenu and len(contenu) > MAX_TEXTE:
            raise ValueError(textes["ia_trop_gros"])
        if not self.disponible():
            raise ValueError(textes["ia_absente"])
        ext = Path(nom).suffix.lstrip(".") or "txt"
        avant = t_prompt("ai_engine/file_generator.py:prompt:contenu_actuel", nom, ext, contenu) if contenu else ""
        payload = {"model": "qwen2.5-coder", "messages": [
            {"role": "system", "content": prompt_systeme("Système: génération de fichier", fichier=nom) + authors.contexte_ia()},
            {"role": "user", "content": t_prompt("ai_engine/file_generator.py:prompt:instruction", avant, instruction.strip())}],
            "temperature": 0.2, "repeat_penalty": 1.15, "frequency_penalty": 0.3, "presence_penalty": 0.2, "top_p": 0.9,
            "max_tokens": 8192, "stream": False}
        if bloc is not None:
            from .ai_engine.block_engine import BlockAIEngine
            from .parser import parse_blocks
            from .serveur_fichiers.edition import decouper
            blocs = decouper(contenu.replace("\r\n", "\n"), nom, vue)
            if not 0 <= bloc < len(blocs):
                raise ValueError(textes["fp_conflit"])
            avant_bloc = "\n".join(b["code"] for b in blocs[:bloc])[-CONTEXTE:]
            contenu = blocs[bloc]["code"]
            retrait = contenu[:len(contenu) - len(contenu.lstrip(" \t"))]
            moteur = BlockAIEngine(lambda: self.app.config, lambda _m: None)
            payload["messages"] = [{"role": "system", "content": prompt_systeme("Système: génération de code")},
                                   {"role": "user", "content": moteur._build_prompt(blocs[bloc]["type"], contenu, instruction.strip())}]
            if avant_bloc:
                payload["messages"].insert(1, {"role": "user", "content": t_prompt("page_ia.py:prompt:bloc_contexte", avant_bloc)})
                payload["messages"].insert(2, {"role": "assistant", "content": t_prompt("page_ia.py:prompt:compris")})
        if not self.verrou.acquire(blocking=False):
            raise ValueError(textes["serena_occupe"])
        try:
            r = self.appel(self._config(), payload)
        finally:
            self.verrou.release()
        if r.status_code != 200:
            raise ValueError(f"{textes['echec']} ({r.status_code})")
        choix = r.json()["choices"][0]
        if choix.get("finish_reason") == "length":      # fichier coupé : l'enregistrer détruirait la fin
            raise ValueError(textes["ia_coupe"])
        code = extraire(choix["message"]["content"], ext, contenu)
        if not code.strip():
            raise ValueError(textes["echec"])
        if bloc is not None:
            code = textwrap.indent(textwrap.dedent(code.strip("\n")), retrait)
        return code.rstrip("\n") + "\n"

    def _demander(self, systeme: str, demande: str, textes: dict, jetons: int) -> str:
        if not self.disponible():
            raise ValueError(textes["ia_absente"])
        payload = {"model": "qwen2.5-coder", "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": demande}],
                   "temperature": 0.2, "top_p": 0.9, "max_tokens": jetons, "stream": False}
        if not self.verrou.acquire(blocking=False):
            raise ValueError(textes["serena_occupe"])
        try:
            r = self.appel(self._config(), payload)
        finally:
            self.verrou.release()
        if r.status_code != 200:
            raise ValueError(f"{textes['echec']} ({r.status_code})")
        choix = r.json()["choices"][0]
        if choix.get("finish_reason") == "length":
            raise ValueError(textes["ia_coupe"])
        texte = choix["message"]["content"].strip()
        if not texte:
            raise ValueError(textes["echec"])
        return texte

    def cellule(self, code: str, avant: str, instruction: str, textes: dict) -> str:
        """Code d'UNE cellule de notebook ; les cellules précédentes sont données comme un fichier de contexte."""
        if not instruction.strip():
            raise ValueError(textes["ia_consigne_vide"])
        from .i18n import t_prompt
        demande = ((t_prompt("page_ia.py:prompt:cellule_avant", avant[-CONTEXTE:]) if avant.strip() else "")
                   + (t_prompt("page_ia.py:prompt:cellule_actuelle", code[:CONTEXTE]) if code.strip() else "")
                   + t_prompt("page_ia.py:prompt:cellule_demande", instruction.strip()))
        systeme = t_prompt("page_ia.py:prompt:cellule_systeme")
        rep_ = self._demander(systeme, demande, textes, 4096)
        bloc_ = re.search(r"```[\w+-]*[ \t]*\n(.*?)```", rep_, re.S)
        code = textwrap.dedent((bloc_[1] if bloc_ else rep_).strip("\n").expandtabs(4)).rstrip()
        if not code:
            raise ValueError(textes["echec"])
        return code

    def formateur(self, cours: str, question: str, textes: dict) -> str:
        """Une question courte sur le cours ouvert, une réponse courte : aucun historique."""
        if not question.strip():
            raise ValueError(textes["ia_consigne_vide"])
        from .i18n import t_prompt
        systeme = t_prompt("page_ia.py:prompt:formateur", cours[:CONTEXTE])
        return self._demander(systeme, question.strip()[:500], textes, 600)


_ONGLET = r"""<details class="carte" open id="ia" data-onglet="__titre__"><summary>__titre__</summary>
<label for="iap">__projet__</label><select id="iap">__projets__</select><button id="iao" type="button">__ouvrir__</button>
<label for="iad">__dossier__</label><select id="iad"></select>
<div><label for="ianom">__nom__</label><input id="ianom" autocomplete="off" autocapitalize="none"></div>
<label for="iaq">__consigne__</label><textarea id="iaq" rows="4" style="width:100%;box-sizing:border-box;font:inherit"></textarea>
<button id="iag" type="button">__generer__</button>
<div id="iar" hidden><textarea id="iat" rows="18" spellcheck="false" style="width:100%;box-sizing:border-box;font-family:monospace;white-space:pre"></textarea><button id="ias" type="button">__enregistrer__</button></div></details>
<script>(()=>{const L=__JSON__,h=i=>document.getElementById(i);let cible=null;
const code=()=>({"X-Code":h("c").value.trim()});
async function post(url,body){const w=attente(L.cours);try{const r=await fetch(url,{method:"POST",headers:code(),body});const t=await r.text();
if(!r.ok||r.status==202){noter(t||L.echec+" ("+r.status+")",false,12000);return null}return JSON.parse(t)}catch(e){noter(texteEchec(e),false,12000);return null}finally{w.fin()}}
const oublier=()=>{cible=null;h("iar").hidden=true};
async function ouvrir(dossier=""){oublier();const j=await post("/fichiers?projet="+encodeURIComponent(h("iap").value)+"&chemin="+encodeURIComponent(dossier));if(!j)return;
const base=dossier?dossier+"/":"",haut=dossier.split("/").slice(0,-1).join("/");
h("iad").replaceChildren(new Option("/"+dossier,dossier),...(dossier?[new Option("..",haut)]:[]),...j.dossiers.map(n=>new Option(base+n+"/",base+n)));
}
h("iao").onclick=()=>ouvrir();h("iap").onchange=()=>ouvrir();h("iad").onchange=()=>ouvrir(h("iad").value);
h("iag").onclick=async()=>{if(!h("iad").options.length)return ouvrir();const nom=h("ianom").value.trim(),d=h("iad").options[0].value;
if(!nom||nom.includes("/"))return h("ianom").focus();
const demande={projet:h("iap").value,chemin:(d?d+"/":"")+nom,nouveau:true,instruction:h("iaq").value};
oublier();h("iag").disabled=true;const j=await post("/ia",JSON.stringify(demande));h("iag").disabled=false;
if(j){cible=demande;h("iat").value=j.texte;h("iar").hidden=false}};
h("ias").onclick=async()=>{if(!cible||!await demander(L.enregistrer+" : "+cible.chemin+" ?"))return;h("ias").disabled=true;
const q=new URLSearchParams({projet:cible.projet,chemin:cible.chemin,mode:"importer"});
const j=await post("/ecrire?"+q,h("iat").value);h("ias").disabled=false;
if(j){noter(L.ecrit+" : "+j.nom);await ouvrir(h("iad").options[0].value)}}})()</script>"""


def onglet(textes: dict, projets: list[str]) -> str:
    t = {k[3:]: v for k, v in textes.items() if k.startswith("ia_")}
    page = _ONGLET
    for k in ("titre", "projet", "ouvrir", "dossier", "nom", "consigne", "generer", "enregistrer"):
        page = page.replace(f"__{k}__", html.escape(t[k]))
    options = "".join(f'<option value="{html.escape(n)}">{html.escape(n)}</option>' for n in projets)
    return page.replace("__JSON__", json.dumps({**t, "echec": textes["echec"]}).replace("<", "\\u003c")).replace("__projets__", options)
