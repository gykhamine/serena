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


def traiter(app, d: dict) -> dict:
    """d : {serveur: etat | demarrer | arreter, nom, modele}. ValueError ou RuntimeError : message pour la page."""
    from . import automation as auto
    ia = auto._instance(app, *auto._IA)
    cfg, dossier, action = ia.get_config(), dossier_modeles(), d.get("serveur")
    liste = modeles(dossier)
    if action in ("periode", "raz", "port", "adresse", "retablir"):
        _compteur(cfg, action, str(d.get("valeur") or ""))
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
            auto.call_method(app, *auto._IA, "_ai_launch", {"name": nom, "p": p})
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
            "periodes": TOKEN_RESET_PERIOD_LABELS, "cible": rot.describe_target(cfg), "bascule": rot.endpoint_active()}


ONGLET = r"""<details id="iam"><summary>__titre__</summary></details>
<script>(()=>{const h=i=>document.getElementById(i),el=(t,p,...e)=>{const x=Object.assign(document.createElement(t),p||{});x.append(...e);return x};
const nb=n=>Number(n).toLocaleString();
// même panneau dans « IA Serena » et dans « État du serveur »
window.panneauIA=racine=>{const zone=el("div"),adm=()=>h("cp_admin");
 async function env(d){const a=adm();if(d.serveur!="etat"&&a&&!a.value.trim()){noter(T.ia_srv_code_requis,false,8000);if(!racine.closest("dialog"))viser(a,a);return}
  const w=attente(T.attente);try{const r=await fetch("/ia",{method:"POST",headers:{"X-Code":h("c").value.trim(),"X-Admin":encodeURIComponent(a?.value.trim()||"")},body:JSON.stringify(d)});
  if(!r.ok){noter(await r.text()||T.echec,false,12000);return}dessiner(await r.json())}catch(e){noter(T.echec,false)}finally{w.fin()}}
 const b=(t,f)=>el("button",{type:"button",textContent:t,onclick:f}),
  champ=(v,p)=>el("input",{value:v,placeholder:p,title:p}),
  choix=(noms,v)=>{const s=el("select");s.style.width="100%";s.append(...noms.map(([k,n])=>new Option(n,k,false,k==v)));return s},
  carte=(...e)=>{const c=el("div",0,...e);c.style.cssText="border:1px solid #8886;border-radius:.6em;padding:.4em;margin:.4em 0;min-width:0;overflow-wrap:anywhere";return c};
 function dessiner(j){const k=j.tokens,per=choix(Object.entries(j.periodes).map(([c,n])=>[c,T["ia_srv_per_"+c]||n]),k.reset_period),port=champ("",T.ia_srv_port),adr=champ("",T.ia_srv_adresse);
  per.onchange=()=>env({serveur:"periode",valeur:per.value});
  zone.replaceChildren(carte(el("b",{textContent:T.ia_srv_compteur+nb(k.total_tokens)}),
    ...[T.ia_srv_envoyes+nb(k.prompt_tokens),T.ia_srv_recus+nb(k.completion_tokens),T.ia_srv_depuis+k.period_start_display,T.ia_srv_cumul+nb(k.lifetime_total)].map(t=>el("div",{textContent:t})),
    per,b(T.ia_srv_raz,()=>env({serveur:"raz"}))),
   carte(el("b",{textContent:T.ia_srv_inference}),el("div",{textContent:j.cible}),port,b(T.ia_srv_port_appliquer,()=>env({serveur:"port",valeur:port.value})),
    adr,b(T.ia_srv_adresse_appliquer,()=>env({serveur:"adresse",valeur:adr.value})),...(j.bascule?[b(T.ia_srv_retablir,()=>env({serveur:"retablir"}))]:[])),
   el("small",{textContent:T.ia_srv_dossier+j.dossier+(j.modeles.length?"":T.ia_srv_aucun_modele)}),
   ...j.services.map(s=>{const m=choix(s.modeles.map(n=>[n,n]),s.modele),ho=champ(s.hote,T.ia_srv_hote),po=champ(s.port,T.ia_srv_port),plus={};
    if(s.nom=="crispasr_tts"){plus.backend=champ(j.crispasr.backend,T.ia_srv_moteur);plus.voix=champ(j.crispasr.voice,T.ia_srv_voix);plus.codec=choix([["",T.ia_srv_codec],...s.modeles.map(n=>[n,n])],"")}
    return carte(el("b",{textContent:(s.actif?"🟢 ":"⚪ ")+s.titre}),m,ho,po,...Object.values(plus),
     b(T.ia_srv_demarrer,()=>env({serveur:"demarrer",nom:s.nom,modele:m.value,hote:ho.value,port:po.value,...Object.fromEntries(Object.entries(plus).map(([c,v])=>[c,v.value]))})),
     b(T.ia_srv_arreter,()=>env({serveur:"arreter",nom:s.nom})),
     ...s.instances.map(i=>el("div",0,(i.actif?"🟢 ":"⚪ ")+"port "+i.port+" : "+i.modele+" ",b("■",()=>env({serveur:"arreter",nom:s.nom,port:i.port})))))}))}
 racine.append(zone,b(T.ia_srv_actualiser,()=>env({serveur:"etat"})));env({serveur:"etat"})};
let monte=false;h("iam").ontoggle=()=>{if(h("iam").open&&!monte){monte=true;panneauIA(h("iam"))}}})()</script>"""
