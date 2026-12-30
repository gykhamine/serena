"""page_modeles — onglet « IA Serena » : démarrer / arrêter Llama, Whisper et CrispASR avec un modèle du dossier « models » du dossier
de travail. Aucun moteur ici : le lancement et l'arrêt sont ceux du Control Panel (AiServicesMixin)."""
from __future__ import annotations

from pathlib import Path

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


def traiter(app, d: dict) -> dict:
    """d : {serveur: etat | demarrer | arreter, nom, modele}. ValueError ou RuntimeError : message pour la page."""
    if str(d.get("serveur")).startswith("hf_"):
        from . import modeles_hf
        return modeles_hf.traiter(dossier_modeles(), d["serveur"], d)
    from . import automation as auto
    ia = auto._instance(app, *auto._IA)
    cfg, dossier, action = ia.get_config(), dossier_modeles(), d.get("serveur")
    liste = modeles(dossier)
    if action in ("periode", "raz", "port", "adresse", "retablir"):
        _compteur(cfg, action, str(d.get("valeur") or ""))
    elif action == "source":
        _source(cfg, d, dossier, liste)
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
            auto.call_method(app, *auto._IA, "_ai_launch", {"name": nom, "p": p})
            if nom == "whisper":      # après le lancement : le port a pu changer s'il était occupé
                save_config(cfg)
        else:
            raise ValueError(str(action))
    services = []
    for nom, titre in NOMS.items():
        _bin, cle_mod, _hote, cle_port, port0, _sonde = auto._MODELES[nom]
        port, courant = str(cfg.get(cle_port) or port0), Path(str(cfg.get(cle_mod) or ""))
        auto.call_method(app, *auto._IA, "_ai_scan", {"names": [nom]})
        instances = [{"port": str(i.port), "modele": Path(str(i.model or "")).name, "actif": bool(i.alive)} for i in ia._ai_reg().list(nom)]
        services.append({"modeles": modeles_de(liste, nom), "instances": instances, "hote": str(cfg.get(_hote) or "127.0.0.1"), "nom": nom, "titre": titre, "port": port, "actif": bool(ia._ai_service_alive(nom, port)),
                         "modele": courant.relative_to(dossier).as_posix() if courant.is_relative_to(dossier) else ""})
    from . import model_rotation as rot
    from .database import TOKEN_RESET_PERIOD_LABELS, get_token_usage
    crisp = {k: str(cfg.get("crispasr_" + k) or "") for k in ("backend", "voice")}
    return {"dossier": str(dossier), "modeles": liste, "services": services, "tokens": get_token_usage(cfg), "crispasr": crisp,
            "stt": _etat_source(cfg), "periodes": TOKEN_RESET_PERIOD_LABELS, "cible": rot.describe_target(cfg), "bascule": rot.endpoint_active()}


ONGLET = r"""<details id="iam"><summary>__titre__</summary></details>
<script>(()=>{const h=i=>document.getElementById(i),el=(t,p,...e)=>{const x=Object.assign(document.createElement(t),p||{});x.append(...e);return x};
const nb=n=>Number(n).toLocaleString();
// même panneau dans « IA Serena » et dans « État du serveur »
window.panneauIA=racine=>{const zone=el("div"),adm=()=>h("cp_admin");
 async function env(d,ok){const a=adm();if(d.serveur!="etat"&&a&&!a.value.trim()){noter(T.ia_srv_code_requis,false,8000);if(!racine.closest("dialog"))viser(a,a);return}
  const w=attente(T.attente);try{const r=await fetch("/ia",{method:"POST",headers:{"X-Code":h("c").value.trim(),"X-Admin":encodeURIComponent(a?.value.trim()||"")},body:JSON.stringify(d)});
  if(!r.ok){noter(await r.text()||T.echec,false,12000);return}dessiner(await r.json());if(ok)noter(ok)}catch(e){noter(T.echec,false)}finally{w.fin()}}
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
  const titres={llama:T.ia_srv_llama,whisper:T.ia_srv_whisper,crispasr_tts:T.ia_srv_crispasr};
  zone.replaceChildren(el("small",{textContent:T.ia_srv_dossier+j.dossier+(j.modeles.length?"":T.ia_srv_aucun_modele)}),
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
  if(!r.ok){if(!muet)noter(await r.text()||T.echec,false,12000);return null}return await r.json()}catch(e){if(!muet)noter(T.echec,false);return null}finally{w?.fin()}}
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
 racine.append(zone,installateur(),b(T.ia_srv_actualiser,()=>env({serveur:"etat"})));env({serveur:"etat"})};
let monte=false;h("iam").ontoggle=()=>{if(h("iam").open&&!monte){monte=true;panneauIA(h("iam"))}}})()</script>"""
