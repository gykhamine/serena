"""page_modeles — onglet « IA Serena » : démarrer / arrêter Llama, Whisper et CrispASR avec un modèle du dossier « models » du dossier
de travail. Aucun moteur ici : le lancement et l'arrêt sont ceux du Control Panel (AiServicesMixin)."""
from __future__ import annotations

import os
import tempfile
import threading
import time
from pathlib import Path

from . import ai_instances as ai
from .i18n import tf

EXTENSIONS = (".gguf", ".bin", ".onnx")
NOMS = {"llama": "Llama", "whisper": "Whisper", "crispasr_tts": "CrispASR"}


def dossier_modeles() -> Path:
    from .config import DEFAULT_CONFIG      # suit le dossier de travail (derive_work_dir_paths)
    from .model_rotation import racine_modeles
    return racine_modeles(DEFAULT_CONFIG["llama_model_path"])


def modeles(dossier: Path) -> list[str]:
    """Modèles du dossier, sous-dossiers compris (chemins relatifs)."""
    return sorted(p.relative_to(dossier).as_posix() for p in dossier.rglob("*") if p.suffix.lower() in EXTENSIONS and p.is_file())


def sous_dossier(nom: str) -> str:
    return "crispasr" if nom == "crispasr_tts" else nom


def adopter(cfg, fin: Path, dossier: str) -> None:
    """Un modèle qui arrive devient le modèle choisi de son serveur (pas les compagnons ni les morceaux suivants)."""
    cle = {"llama": "llama_model_path", "whisper": "whisper_model_path", "crispasr": "crispasr_model_path"}.get(dossier)
    bas = fin.name.lower()
    if not cle or any(x in bas for x in ("mmproj", "codec", "tokenizer", "voice")) or ("-of-" in bas and "-00001-of-" not in bas):
        return
    from .database import save_config
    cfg[cle] = str(fin)
    save_config(cfg)


def modeles_de(liste: list[str], nom: str) -> list[str]:
    """Les seuls modèles du sous-dossier de ce serveur."""
    return [m for m in liste if m.startswith(sous_dossier(nom) + "/")]


def _port(v) -> str:
    v = str(v).strip()
    if not (v.isascii() and v.isdigit() and 0 < int(v) < 65536):
        raise ValueError(tf("serveur_fichiers:page_ia_srv_port_invalide", v))
    return v


def _sur(v) -> str:
    """Valeur passée en argument à un serveur lancé avec sudo : jamais une option."""
    v = str(v).strip()
    if v.startswith("-"):
        raise ValueError(tf("serveur_fichiers:page_ia_srv_valeur_refusee", v))
    return v


def _compteur(cfg, action: str, valeur: str) -> None:
    """Les réglages du popover du compteur de tokens (widgets/token_counter.py), par les mêmes fonctions."""
    from . import model_rotation as rot
    from .database import TOKEN_RESET_PERIOD_LABELS, reset_token_usage, save_config
    if action == "raz":
        reset_token_usage(cfg)
    elif action == "periode" and valeur in TOKEN_RESET_PERIOD_LABELS:
        cfg["token_reset_period"] = valeur
        save_config(cfg)
    elif action == "port":
        rot.set_endpoint(host=rot.endpoint_override()["host"], port=rot.valid_port(valeur))
    elif action == "adresse":
        rot.set_endpoint(**rot.parse_endpoint(valeur))
    elif action == "retablir":
        rot.clear_endpoint()


MOTEURS = ("google", "sphinx", "whispercpp")


def _chemin(v, existe) -> str:
    v = _sur(v)
    if v and not existe(Path(v)):
        raise ValueError(tf("serveur_fichiers:page_ia_srv_chemin_invalide", v))
    return v


def _source(cfg, d: dict, dossier: Path, liste: list) -> None:
    """Source de la dictée, les mêmes clés que « Paramètres » sur le bureau. Tout est contrôlé avant d'écrire."""
    from .database import save_config
    moteur = d.get("moteur")
    if moteur not in MOTEURS:
        raise ValueError(str(moteur))
    neuf = {"stt_engine": moteur, "stt_enabled": bool(d.get("active")), "stt_language": _sur(d.get("langue") or "")}
    if moteur == "sphinx":
        chemins = {"sphinx_model_dir": _chemin(d.get("sphinx_model_dir") or "", Path.is_dir),
                   "sphinx_lm_path": _chemin(d.get("sphinx_lm_path") or "", Path.is_file),
                   "sphinx_dict_path": _chemin(d.get("sphinx_dict_path") or "", Path.is_file)}
        if any(chemins.values()) and not all(chemins.values()):
            raise ValueError(tf("serveur_fichiers:page_ia_srv_sphinx_incomplet"))
        neuf.update(chemins)
    elif moteur == "whispercpp":
        neuf.update(whisper_server_path=_chemin(d.get("binaire") or "", Path.is_file), whisper_auto_port=bool(d.get("auto_port")),
                    whisper_host=_sur(d.get("hote") or "127.0.0.1"), whisper_port=_port(d.get("port") or "8081"))
        if d.get("modele"):
            if d["modele"] not in modeles_de(liste, "whisper"):
                raise ValueError(str(d["modele"]))
            neuf["whisper_model_path"] = str(dossier / d["modele"])
    cfg.update(neuf)
    save_config(cfg)


def _etat_source(cfg) -> dict:
    from .i18n import speech_language
    cles = ("stt_language", "whisper_server_path", "sphinx_model_dir", "sphinx_lm_path", "sphinx_dict_path")
    return {**{c: str(cfg.get(c) or "") for c in cles}, "moteur": cfg.get("stt_engine") or "google", "active": bool(cfg.get("stt_enabled", True)),
            "auto_port": bool(cfg.get("whisper_auto_port", True)), "langue_effective": speech_language({**cfg, "stt_language": ""})}


# La même liste que « Paramètres » sur le bureau (widgets/settings_dialog.py) : fournisseur -> (URL, modèle).
PRESETS_IA = {
    "Local (llama.cpp)":   ("", ""),
    "OpenAI":              ("https://api.openai.com/v1", "gpt-4o-mini"),
    "Anthropic (Claude)":  ("https://api.anthropic.com/v1", "claude-sonnet-4-6"),
    "DeepSeek":            ("https://api.deepseek.com", "deepseek-v4-pro"),
    "Qwen (DashScope)":    ("https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "qwen3.8-max"),
    "GLM (Z.ai)":          ("https://api.z.ai/api/paas/v4", "glm-5.3"),
}
AUTONOMIE = {"ia_autonomie_complete": False, "ia_autonomie_interdire_installation": True,
             "ia_autonomie_demander_confirmation": True}
LOCAL = {"llama_server_path": "/bin/llama-server", "llama_model_path": "/models/qwen2.5-coder.gguf",
         "llama_host": "127.0.0.1", "llama_port": "8080"}


def _url(v) -> str:
    """URL d'API : vide (IA locale) ou http(s), sans identifiants dedans (la page la réaffiche)."""
    from urllib.parse import urlsplit
    v = str(v or "").strip()
    if not v:
        return ""
    try:
        u = urlsplit(v)
        bon = u.scheme in ("http", "https") and u.hostname and "@" not in u.netloc and not any(c.isspace() for c in v)
    except ValueError:
        bon = False
    if not bon:
        raise ValueError(tf("serveur_fichiers:page_ia_cfg_url_invalide", v))
    return v


def _configuration(cfg, d: dict) -> None:
    """Source de l'IA, les mêmes clés que sur le bureau. Tout est contrôlé avant d'écrire.
    Le jeton n'est jamais renvoyé à la page : champ vide = inchangé, sauf si l'URL change (il ne suit pas vers un autre serveur)."""
    from .database import save_config
    neuf = {}
    for cle in ("llama_server_path", "llama_model_path"):
        v = _sur(d.get(cle) or "")
        if v != str(cfg.get(cle, LOCAL[cle])):      # une valeur inchangée reste, même absente du disque
            v = _chemin(v, Path.is_file)
        neuf[cle] = v
    url, ancienne = _url(d.get("llama_url_externe")), str(cfg.get("llama_url_externe") or "").strip()
    neuf.update(llama_host=_sur(d.get("llama_host") or LOCAL["llama_host"]),
                llama_port=_port(d.get("llama_port") or LOCAL["llama_port"]),
                llama_url_externe=url, llama_modele_externe=str(d.get("llama_modele_externe") or "").strip())
    jeton = str(d.get("llama_cle_api") or "").strip()
    if jeton and not (jeton.isascii() and jeton.isprintable()):     # part dans un en-tête HTTP
        raise ValueError(tf("serveur_fichiers:page_ia_cfg_jeton_invalide"))
    if jeton:
        neuf["llama_cle_api"] = jeton
    elif d.get("effacer_jeton") or url.rstrip("/") != ancienne.rstrip("/"):
        neuf["llama_cle_api"] = ""
    neuf.update({cle: bool(d.get(cle, defaut)) for cle, defaut in AUTONOMIE.items()})
    cfg.update(neuf)
    save_config(cfg)


def _etat_configuration(cfg) -> dict:
    cles = {**LOCAL, "llama_url_externe": "", "llama_modele_externe": ""}
    return {**{c: str(cfg.get(c, defaut) or "") for c, defaut in cles.items()},
            **{c: bool(cfg.get(c, defaut)) for c, defaut in AUTONOMIE.items()},
            "jeton_defini": bool(cfg.get("llama_cle_api")), "presets": PRESETS_IA}


ATTENTE_ETAT = 15      # secondes au plus pour qu'un démarrage ou un arrêt se voie sur la machine


def _releve(app, nom) -> tuple:
    """État réel des serveurs d'un type : (trouvés sur la machine, ports des process suivis), la forme attendue par _ai_apply_scan."""
    from . import automation as auto
    suivis = auto.call_method(app, *auto._IA, "_ai_ports_suivis_vivants", {"name": nom})
    return ai.discover(nom), suivis


def _attendre(app, nom, fait) -> None:
    """Démarrer et arrêter rendent la main avant la fin : sans cette attente, la page reçoit l'ancien état et il faut toucher deux fois.
    fait(ports vivants) -> bool. Délai dépassé : la page reçoit l'état tel qu'il est."""
    fin = time.monotonic() + ATTENTE_ETAT
    while True:
        trouves, suivis = _releve(app, nom)
        if fait(set(trouves) | set(suivis)) or time.monotonic() >= fin:
            return
        time.sleep(0.3)


def traiter(app, d: dict) -> dict:
    """d : {serveur: etat | demarrer | arreter, nom, modele}. ValueError ou RuntimeError : message pour la page."""
    if str(d.get("serveur")).startswith("hf_"):
        from . import modeles_hf
        arrive = None
        if d["serveur"] == "hf_installer":
            from . import automation as auto
            cfg = auto._instance(app, *auto._IA).get_config()
            arrive = lambda fin, dossier: adopter(cfg, fin, dossier)
        return modeles_hf.traiter(dossier_modeles(), d["serveur"], d, arrive)
    from . import automation as auto
    ia = auto._instance(app, *auto._IA)
    cfg, dossier, action = ia.get_config(), dossier_modeles(), d.get("serveur")
    liste = modeles(dossier)
    if action in ("periode", "raz", "port", "adresse", "retablir"):
        _compteur(cfg, action, str(d.get("valeur") or ""))
    elif action == "source":
        _source(cfg, d, dossier, liste)
    elif action == "configuration":
        _configuration(cfg, d)
    elif action != "etat":
        nom = d.get("nom")
        if nom not in NOMS:
            raise ValueError(str(nom))
        cle_bin, _mod, cle_hote, cle_port, port0, _sonde = auto._MODELES[nom]
        if action == "arreter":
            arret = {"name": nom}
            if d.get("port"):
                arret["port"] = _port(d["port"])
            auto.call_method(app, *auto._IA, "_stop_ai_service", arret)
            _attendre(app, nom, lambda ports: arret["port"] not in ports if "port" in arret else not ports)
        elif action == "demarrer":
            if d.get("modele") not in modeles_de(liste, nom):      # seulement un fichier du dossier « models »
                raise ValueError(tf("automation.py:err:ia_modele", nom, d.get("modele") or "-"))
            binaire = str(cfg.get(cle_bin) or "")
            if not (binaire and Path(binaire).is_file()):
                raise RuntimeError(tf("automation.py:err:ia_binaire", nom, binaire or "-"))
            auto._exiger_sudo()      # personne devant l'écran pour saisir un mot de passe
            p = {"server_path": binaire, "model_path": str(dossier / d["modele"]),
                 "host": _sur(d.get("hote") or cfg.get(cle_hote) or "127.0.0.1"), "port": _port(d.get("port") or cfg.get(cle_port) or port0)}
            if nom == "crispasr_tts":
                codec = d.get("codec")
                if codec and codec not in modeles_de(liste, nom):
                    raise ValueError(str(codec))
                p.update(codec_path=str(dossier / codec) if codec else str(cfg.get("crispasr_codec_model_path") or ""),
                         voice_dir=str(cfg.get("crispasr_voice_dir") or ""),
                         backend=_sur(d.get("backend") or cfg.get("crispasr_backend") or "kokoro"),
                         voice=_sur(d.get("voix") or cfg.get("crispasr_voice") or ""))
            if nom == "whisper":      # la dictée doit viser le serveur qu'on lance
                from .database import save_config
                cfg.update(whisper_model_path=p["model_path"], whisper_host=p["host"], whisper_port=p["port"])
            trouves, suivis = _releve(app, nom)
            avant = set(trouves) | set(suivis)
            auto.call_method(app, *auto._IA, "_ai_launch", {"name": nom, "p": p})
            if p["port"] not in avant:      # déjà en marche sur ce port : changement de modèle à chaud, rien à attendre
                _attendre(app, nom, lambda ports: bool(ports - avant))      # port demandé, ou le port libre choisi à la place
            if nom == "whisper":      # après le lancement : le port a pu changer s'il était occupé
                save_config(cfg)
        else:
            raise ValueError(str(action))
    services = []
    for nom, titre in NOMS.items():
        _bin, cle_mod, _hote, cle_port, port0, _sonde = auto._MODELES[nom]
        port, courant = str(cfg.get(cle_port) or port0), Path(str(cfg.get(cle_mod) or ""))
        auto.call_method(app, *auto._IA, "_ai_apply_scan", {"res": {nom: _releve(app, nom)}})      # relevé terminé avant de lire la liste
        instances = [{"port": str(i.port), "modele": Path(str(i.model or "")).name, "actif": bool(i.alive)} for i in ia._ai_reg().list(nom)]
        services.append({"modeles": modeles_de(liste, nom), "instances": instances, "hote": str(cfg.get(_hote) or "127.0.0.1"), "nom": nom, "titre": titre, "port": port, "actif": bool(ia._ai_service_alive(nom, port)),
                         "modele": courant.relative_to(dossier).as_posix() if courant.is_relative_to(dossier) else ""})
    from . import model_rotation as rot
    from .database import TOKEN_RESET_PERIOD_LABELS, get_token_usage
    crisp = {k: str(cfg.get("crispasr_" + k) or "") for k in ("backend", "voice")}
    return {"dossier": str(dossier), "modeles": liste, "services": services, "tokens": get_token_usage(cfg), "crispasr": crisp,
            "stt": _etat_source(cfg), "configuration": _etat_configuration(cfg), "periodes": TOKEN_RESET_PERIOD_LABELS, "cible": rot.describe_target(cfg), "bascule": rot.endpoint_active()}


ONGLET = r"""<details id="iam"><summary>__titre__</summary></details>
<script>(()=>{const h=i=>document.getElementById(i),el=(t,p,...e)=>{const x=Object.assign(document.createElement(t),p||{});x.append(...e);return x};
const nb=n=>Number(n).toLocaleString();
// panneau de « IA Serena » seulement : « État du serveur » ne le recopie pas
window.panneauIA=racine=>{const zone=el("div"),adm=()=>h("cp_admin");
 async function env(d,ok){const a=adm();if(d.serveur!="etat"&&a&&!a.value.trim()){noter(T.ia_srv_code_requis,false,8000);if(!racine.closest("dialog"))viser(a,a);return}
  const w=attente(T.attente);try{const r=await fetch("/ia",{method:"POST",headers:{"X-Code":h("c").value.trim(),"X-Admin":encodeURIComponent(a?.value.trim()||"")},body:JSON.stringify(d)});
  if(!r.ok){noter(await r.text()||T.echec+" (HTTP "+r.status+")",false,12000);return}dessiner(await r.json());if(ok)noter(ok)}catch(e){noter(texteEchec(e),false,12000)}finally{w.fin()}}
 const b=(t,f)=>el("button",{type:"button",textContent:t,onclick:f}),
  champ=(v,p)=>el("input",{value:v,placeholder:p,title:p}),
  choix=(noms,v)=>{const s=el("select");s.style.width="100%";s.append(...noms.map(([k,n])=>new Option(n,k,false,k==v)));return s};
 function dessiner(j){const k=j.tokens,S=j.stt,per=choix(Object.entries(j.periodes).map(([c,n])=>[c,T["ia_srv_per_"+c]||n]),k.reset_period),port=champ("",T.ia_srv_port),adr=champ("",T.ia_srv_adresse);
  per.onchange=()=>env({serveur:"periode",valeur:per.value});
  const noms={google:T.ia_srv_src_google,sphinx:T.ia_srv_src_sphinx,whispercpp:T.ia_srv_src_whisper};
  // un serveur : modèle, adresse, démarrer / arrêter
  function serveur(s){const m=choix(s.modeles.map(n=>[n,n]),s.modele),ho=champ(s.hote,T.ia_srv_hote),po=champ(s.port,T.ia_srv_port),plus={};
   if(s.nom=="crispasr_tts"){plus.backend=champ(j.crispasr.backend,T.ia_srv_moteur);plus.voix=champ(j.crispasr.voice,T.ia_srv_voix);plus.codec=choix([["",T.ia_srv_codec],...s.modeles.map(n=>[n,n])],"")}
   return{m,ho,po,noeuds:[el("b",{textContent:(s.actif?"🟢 ":"⚪ ")+s.titre}),m,ho,po,...Object.values(plus),
    b(T.ia_srv_demarrer,()=>env({serveur:"demarrer",nom:s.nom,modele:m.value,hote:ho.value,port:po.value,...Object.fromEntries(Object.entries(plus).map(([c,v])=>[c,v.value]))})),
    b(T.ia_srv_arreter,()=>env({serveur:"arreter",nom:s.nom})),
    ...s.instances.map(i=>el("div",0,(i.actif?"🟢 ":"⚪ ")+"port "+i.port+" : "+i.modele+" ",b("■",()=>env({serveur:"arreter",nom:s.nom,port:i.port}))))]}}
  function dictee(s){const w=serveur(s),src=choix(Object.entries(noms),S.moteur),[act,lact]=coche(T.ia_srv_activer,S.active),
    lg=champ(S.stt_language,T.ia_srv_langue.replace("{0}",S.langue_effective)),bin=champ(S.whisper_server_path,T.ia_srv_binaire),[auto,lauto]=coche(T.ia_srv_auto_port,S.auto_port),
    dir=champ(S.sphinx_model_dir,T.ia_srv_sphinx_dir),lm=champ(S.sphinx_lm_path,T.ia_srv_sphinx_lm),dic=champ(S.sphinx_dict_path,T.ia_srv_sphinx_dict),
    zw=el("div",0,etape(T.ia_srv_serveur),libelle(T.ia_srv_binaire,bin),lauto,...w.noeuds),
    zs=el("div",0,libelle(T.ia_srv_sphinx_dir,dir),libelle(T.ia_srv_sphinx_lm,lm),libelle(T.ia_srv_sphinx_dict,dic)),
    voir=()=>{zw.hidden=src.value!="whispercpp"&&!s.instances.length&&!s.actif;zs.hidden=src.value!="sphinx"};
   src.onchange=voir;voir();
   const garder=async()=>{await env({serveur:"source",moteur:src.value,active:act.checked,langue:lg.value,binaire:bin.value,auto_port:auto.checked,hote:w.ho.value,port:w.po.value,modele:w.m.value,
     sphinx_model_dir:dir.value,sphinx_lm_path:lm.value,sphinx_dict_path:dic.value},T.ia_srv_enregistre)};
   return[el("div",{textContent:S.active?T.ia_srv_active.replace("{0}",noms[S.moteur]||S.moteur):T.ia_srv_inactive}),
    ...(s.actif&&S.moteur!="whispercpp"?[el("div",{textContent:"⚠️ "+T.ia_srv_pas_utilise})]:[]),
    etape(T.ia_srv_source),src,lact,libelle(T.ia_srv_langue.replace("{0}",S.langue_effective),lg),zs,zw,b(T.ia_srv_enregistrer,garder)]}
  // source de l'IA : les réglages de « Paramètres » du bureau (URL, jeton, modèle, serveur local, autonomie)
  function sourceIA(){const G=j.configuration,P=G.presets,
    fo=choix(Object.keys(P).map(n=>[n,n]),Object.keys(P).find(n=>P[n][0]===G.llama_url_externe)||Object.keys(P)[0]),
    url=champ(G.llama_url_externe,T.ia_cfg_url),mod=champ(G.llama_modele_externe,T.ia_cfg_modele),
    cle=champ("",G.jeton_defini?T.ia_cfg_jeton_defini:T.ia_cfg_jeton),[eff,leff]=coche(T.ia_cfg_jeton_effacer,false),
    bin=champ(G.llama_server_path,T.ia_cfg_binaire),gguf=champ(G.llama_model_path,T.ia_cfg_fichier),ho=champ(G.llama_host,T.ia_srv_hote),po=champ(G.llama_port,T.ia_srv_port),
    [a1,l1]=coche(T.ia_cfg_autonomie,G.ia_autonomie_complete),[a2,l2]=coche(T.ia_cfg_sans_install,G.ia_autonomie_interdire_installation),[a3,l3]=coche(T.ia_cfg_confirmer,G.ia_autonomie_demander_confirmation);
   cle.type="password";cle.autocomplete="new-password";leff.hidden=!G.jeton_defini;
   fo.onchange=()=>{[url.value,mod.value]=P[fo.value]};
   return[etape(T.ia_cfg_externe),libelle(T.ia_cfg_fournisseur,fo),libelle(T.ia_cfg_url,url),libelle(T.ia_cfg_modele,mod),libelle(T.ia_cfg_jeton,cle),leff,
    el("small",{textContent:T.ia_cfg_jeton_aide}),etape(T.ia_cfg_local),libelle(T.ia_cfg_binaire,bin),libelle(T.ia_cfg_fichier,gguf),libelle(T.ia_srv_hote,ho),libelle(T.ia_srv_port,po),
    etape(T.ia_cfg_agent),l1,l2,l3,b(T.ia_cfg_enregistrer,()=>env({serveur:"configuration",llama_url_externe:url.value,llama_modele_externe:mod.value,llama_cle_api:cle.value,effacer_jeton:eff.checked,
     llama_server_path:bin.value,llama_model_path:gguf.value,llama_host:ho.value,llama_port:po.value,ia_autonomie_complete:a1.checked,ia_autonomie_interdire_installation:a2.checked,
     ia_autonomie_demander_confirmation:a3.checked},T.ia_cfg_enregistre))]}
 const titres={llama:T.ia_srv_llama,whisper:T.ia_srv_whisper,crispasr_tts:T.ia_srv_crispasr};
  zone.replaceChildren(el("small",{textContent:T.ia_srv_dossier+j.dossier+(j.modeles.length?"":T.ia_srv_aucun_modele)}),
   groupe(T.ia_cfg_titre,"#c0562f",...sourceIA()),
   ...j.services.map(s=>groupe(titres[s.nom]||s.titre,C[s.nom],...(s.nom=="whisper"?dictee(s):serveur(s).noeuds))),
   groupe(T.ia_srv_reglages,C.reglages,el("b",{textContent:T.ia_srv_compteur+nb(k.total_tokens)}),
    ...[T.ia_srv_envoyes+nb(k.prompt_tokens),T.ia_srv_recus+nb(k.completion_tokens),T.ia_srv_depuis+k.period_start_display,T.ia_srv_cumul+nb(k.lifetime_total)].map(t=>el("div",{textContent:t})),
    per,b(T.ia_srv_raz,()=>env({serveur:"raz"})),etape(T.ia_srv_inference),el("div",{textContent:j.cible}),port,b(T.ia_srv_port_appliquer,()=>env({serveur:"port",valeur:port.value})),
    adr,b(T.ia_srv_adresse_appliquer,()=>env({serveur:"adresse",valeur:adr.value})),...(j.bascule?[b(T.ia_srv_retablir,()=>env({serveur:"retablir"}))]:[])))}
 const C={llama:"#3b6ea8",whisper:"#2e8b57",crispasr_tts:"#b8860b",reglages:"#777"},
  groupe=(titre,couleur,...e)=>{const s=el("section",0,el("div",{textContent:titre}),...e);s.style.cssText="border:2px solid "+couleur+";border-radius:.8em;margin:1.2em 0;padding:0 .5em .5em;min-width:0;overflow-wrap:anywhere";
   s.firstChild.style.cssText="background:"+couleur+";color:#fff;font-weight:700;margin:0 -.5em .5em;padding:.5em .6em;border-radius:.6em .6em 0 0";return s},
  etape=t=>{const x=el("b",{textContent:t});x.style.cssText="display:block;margin:.8em 0 .2em;padding-top:.4em;border-top:1px dashed #8888";return x},
  coche=(t,v)=>{const i=el("input",{type:"checkbox",checked:v});i.style.width="auto";i.style.display="inline";return[i,el("label",0,i," "+t)]},
  libelle=(t,w)=>el("label",0,t,w);
 // installateur Hugging Face : hors de « zone », pour que les rafraîchissements n'effacent pas la saisie
 async function hf(d,muet){const a=adm();if(d.serveur!="hf_suivi"&&a&&!a.value.trim()){noter(T.ia_srv_code_requis,false,8000);if(!racine.closest("dialog"))viser(a,a);return null}
  const w=muet?null:attente(T.attente);try{const r=await fetch("/ia",{method:"POST",headers:{"X-Code":h("c").value.trim(),"X-Admin":encodeURIComponent(a?.value.trim()||"")},body:JSON.stringify(d)});
  if(!r.ok){if(!muet)noter(await r.text()||T.echec+" (HTTP "+r.status+")",false,12000);return null}return await r.json()}catch(e){if(!muet)noter(texteEchec(e),false,12000);return null}finally{w?.fin()}}
 function installateur(){const q=champ("",T.ia_hf_recherche),jeton=champ("",T.ia_hf_jeton),res=el("div"),files=el("div"),
   dest=choix([["llama","Llama"],["whisper","Whisper"],["crispasr","CrispASR"]],"llama"),taille=n=>n>=1e9?(n/1e9).toFixed(2)+" GB":(n/1e6).toFixed(0)+" MB";
  jeton.type="password";jeton.autocomplete="off";let minuteur=0,finis=-1;
  async function lister(depot){res.replaceChildren();const j=await hf({serveur:"hf_fichiers",depot,jeton:jeton.value});if(!j)return;
   if(!j.fichiers.length){res.replaceChildren(el("div",{textContent:T.ia_hf_aucun}));return}
   const f=choix(j.fichiers.map(x=>[x.chemin,x.chemin+" ("+taille(x.taille)+")"]),j.fichiers[0].chemin);
   res.replaceChildren(el("b",{textContent:j.depot}),f,el("label",0,T.ia_hf_pour,dest),b(T.ia_hf_installer,async()=>{const k=await hf({serveur:"hf_installer",depot:j.depot,fichier:f.value,dossier:dest.value,jeton:jeton.value});if(k)montrer(k)}))}
  const chercher=async()=>{const t=q.value.trim();if(!t)return q.focus();if(t.includes("/"))return lister(t);
   const j=await hf({serveur:"hf_chercher",texte:t,jeton:jeton.value});if(!j)return;
   if(!j.depots.length){res.replaceChildren(el("div",{textContent:T.ia_hf_aucun}));return}
   const s=choix(j.depots.map(x=>[x.depot,x.depot+" ("+nb(x.telechargements)+")"]),j.depots[0].depot);
   res.replaceChildren(el("div",{textContent:T.ia_hf_choisir_depot}),s,b(T.ia_hf_chercher,()=>lister(s.value)))};
  function montrer(j){clearTimeout(minuteur);const l=j.telechargements;
   files.replaceChildren(...l.map(t=>{const p=el("progress",{max:t.taille||1,value:t.recu});p.style.width="100%";
    return el("div",0,el("div",{textContent:t.nom+" : "+(t.etat=="cours"?taille(t.recu)+" / "+taille(t.taille):t.etat=="fini"?T.ia_hf_fini:t.erreur)}),
     ...(t.etat=="cours"?[p,b(T.ia_hf_annuler,async()=>{const k=await hf({serveur:"hf_annuler",nom:t.nom});if(k)montrer(k)})]:[]))}));
   const n=l.filter(t=>t.etat=="fini").length;if(finis>=0&&n>finis)env({serveur:"etat"});finis=n;      // le nouveau modèle apparaît dans les listes
   if(l.some(t=>t.etat=="cours"))minuteur=setTimeout(suivre,2000)}
  async function suivre(){if(!racine.isConnected)return;const j=await hf({serveur:"hf_suivi"},true);if(j)montrer(j);else minuteur=setTimeout(suivre,5000)}
  q.onkeydown=e=>{if(e.key=="Enter"){e.preventDefault();chercher()}};
  suivre();return groupe(T.ia_hf_titre,"#8a4fbf",q,jeton,b(T.ia_hf_chercher,chercher),res,files)}
 addEventListener("modele-arrive",()=>{if(racine.isConnected)env({serveur:"etat"})});
 racine.append(zone,installateur(),b(T.ia_srv_actualiser,()=>env({serveur:"etat"})));env({serveur:"etat"})};
let monte=false;h("iam").ontoggle=()=>{if(h("iam").open&&!monte){monte=true;panneauIA(h("iam"))}}})()</script>"""


# ── modèle envoyé depuis l'onglet « Envoyer » de la page (case « C'est un modèle ») ─────────────────────────────
DESTINATIONS = ("llama", "whisper", "crispasr")


def destination(racine: Path, dossier: str, nom: str) -> Path:
    """Où ranger le modèle reçu : « models/<dossier>/<nom> ». Jamais hors de ces dossiers, jamais d'écrasement."""
    if dossier not in DESTINATIONS:
        raise ValueError(tf("serveur_fichiers:page_envm_destination"))
    if nom != Path(nom).name or nom.startswith((".", "-")) or "\\" in nom or "\0" in nom or not nom.lower().endswith(EXTENSIONS):
        raise ValueError(tf("serveur_fichiers:page_envm_nom", ", ".join(EXTENSIONS)))
    fin = Path(racine) / dossier / nom
    if fin.exists():
        raise ValueError(tf("serveur_fichiers:page_envm_existe", f"{dossier}/{nom}"))
    return fin


_VERROU_ENVOI = threading.Lock()
_ENVOIS: dict = {}      # fichier partiel -> requête qui l'écrit (la plus récente l'emporte)


def partiel(fin: Path, total: int, marque: str) -> Path:
    """Ce qui est déjà arrivé d'un envoi : la taille et la date du fichier d'origine évitent d'en mélanger deux."""
    return fin.parent / f".envoi-{int(total)}-{int(marque or 0)}-{fin.name}.part"


def reprendre(flux, taille: int, fin: Path, total: int, marque: str, debut: int, bloc: int = 1 << 20, actif=None) -> bool:
    """Ajoute la suite d'un envoi à partir de l'octet `debut`. Coupé, ce qui est arrivé reste pour la reprise.
    Vrai quand le modèle est complet et mis en place."""
    temp, moi = partiel(fin, total, marque), object()
    with _VERROU_ENVOI:
        recu = temp.stat().st_size if temp.exists() else 0
        if debut != recu or debut + taille != total:
            raise ValueError(tf("serveur_fichiers:page_srv_envoi_coupe"))
        _ENVOIS[temp] = moi
    with open(temp, "ab", buffering=0) as sortie:
        reste = taille
        while reste:
            morceau = flux.read(min(bloc, reste))
            if not morceau:
                raise ConnectionError(tf("serveur_fichiers:page_srv_envoi_coupe"))
            with _VERROU_ENVOI:      # une reprise a pris la suite : l'ancienne requête n'écrit plus
                if _ENVOIS.get(temp) is not moi:
                    raise ConnectionError(tf("serveur_fichiers:page_srv_envoi_coupe"))
                vue = memoryview(morceau)
                while vue:
                    vue = vue[sortie.write(vue):]
            reste -= len(morceau)
            if actif:
                actif()
    os.chmod(temp, 0o644)
    try:
        os.link(temp, fin)      # refuse un fichier apparu pendant l'envoi
    finally:
        os.unlink(temp)
        _ENVOIS.pop(temp, None)
    return True


def recevoir(flux, taille: int, fin: Path, bloc: int = 1 << 20) -> None:
    """Écrit à côté puis met en place : un envoi coupé ne laisse ni modèle tronqué ni reste."""
    fd, temp = tempfile.mkstemp(prefix=".envoi-", suffix=".part", dir=fin.parent)
    try:
        with os.fdopen(fd, "wb") as sortie:
            reste = taille
            while reste:
                morceau = flux.read(min(bloc, reste))
                if not morceau:
                    raise ConnectionError(tf("serveur_fichiers:page_srv_envoi_coupe"))
                sortie.write(morceau)
                reste -= len(morceau)
        os.chmod(temp, 0o644)
        os.link(temp, fin)      # refuse un fichier apparu pendant l'envoi
    finally:
        os.unlink(temp)
