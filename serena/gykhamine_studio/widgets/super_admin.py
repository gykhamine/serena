"""super_admin — gestion des super administrateurs d'un projet Django (sans GTK).

Le script SCRIPT s'exécute DANS le projet (`manage.py shell -c`) : réglages, modèle utilisateur personnalisé, champs obligatoires et
validateurs de mot de passe sont donc ceux du projet. La demande (mot de passe compris) passe par l'entrée standard, jamais par la
ligne de commande ni par l'environnement."""
import json
import subprocess

MARQUE = "@@SERENA_SA@@"

SCRIPT = r'''
import json, sys

def champ(M, nom):
    f = M._meta.get_field(nom)
    return {"nom": f.name, "libelle": str(getattr(f, "verbose_name", f.name)), "type": f.get_internal_type(),
            "choix": [[str(v), str(l)] for v, l in (getattr(f, "flatchoices", None) or [])]}

def traiter(d):
    from django.conf import settings
    from django.contrib.auth import get_user_model
    from django.contrib.auth.password_validation import validate_password, password_validators_help_texts
    from django.core.exceptions import ValidationError
    from django.db import transaction
    M = get_user_model()
    base = d.get("base") or "default"
    qs = M._default_manager.db_manager(base)
    identifiant = M.USERNAME_FIELD
    noms = {f.name for f in M._meta.get_fields()}
    action = d["action"]
    if action == "infos":
        admins = []
        if "is_superuser" in noms:
            for u in qs.filter(is_superuser=True).order_by("pk")[:200]:
                admins.append({"pk": str(u.pk), "nom": u.get_username(), "email": str(getattr(u, M.get_email_field_name(), "") or ""),
                               "actif": bool(u.is_active), "staff": bool(getattr(u, "is_staff", True))})
        return {"modele": M._meta.label, "bases": list(settings.DATABASES), "admins": admins,
                "champs": [champ(M, n) for n in [identifiant, *M.REQUIRED_FIELDS]],
                "regles": [str(x) for x in password_validators_help_texts()]}

    def verifier(mdp, u):
        if not mdp:
            raise ValidationError("password required")
        if not d.get("sans_validation"):
            validate_password(mdp, u)

    if action == "creer":
        valeurs, plusieurs = {}, {}
        for nom, v in d["valeurs"].items():
            f = M._meta.get_field(nom)
            if f.many_to_many:
                plusieurs[nom] = [x.strip() for x in v.split(",") if x.strip()]
            elif f.is_relation:
                valeurs[nom] = f.remote_field.model._default_manager.db_manager(base).get(pk=v)
            else:
                valeurs[nom] = f.to_python(v)
        verifier(d["mdp"], M(**valeurs))
        with transaction.atomic(using=base):
            u = qs.create_superuser(password=d["mdp"], **valeurs)
            for nom, v in plusieurs.items():
                getattr(u, nom).set(v)
        return {"nom": u.get_username()}

    with transaction.atomic(using=base):
        u = qs.get(pk=d["pk"])
        nom = u.get_username()
        if action == "mot_de_passe":
            verifier(d["mdp"], u)
            u.set_password(d["mdp"])
            u.save(using=base)
            return {"nom": nom}
        retire = action == "supprimer" or (action == "modifier" and not (d["actif"] and d["superuser"]))
        if retire and u.is_superuser and u.is_active:
            if not qs.filter(is_superuser=True, is_active=True).exclude(pk=u.pk).exists():
                return {"erreur": "dernier"}
        if action == "supprimer":
            u.delete()
        else:
            if "email" in d:
                setattr(u, M.get_email_field_name(), d["email"])
            for cle, attr in (("actif", "is_active"), ("staff", "is_staff"), ("superuser", "is_superuser")):
                if attr in noms:
                    setattr(u, attr, d[cle])
            u.full_clean(exclude=[x.name for x in M._meta.fields if x.name != M.get_email_field_name()])
            u.save(using=base)
        return {"nom": nom}

try:
    reponse = traiter(json.loads(sys.stdin.read()))
except Exception as e:
    reponse = {"erreur": "; ".join(getattr(e, "messages", [])) or f"{type(e).__name__}: {e}"}
print("@@SERENA_SA@@" + json.dumps(reponse))
'''


def _signaler_base(reponse: dict) -> dict:
    """Serveur de base de données arrêté ou injoignable : code « base_injoignable » traduit par l'interface."""
    texte = str(reponse.get("erreur", ""))
    if any(x in texte for x in ("Connection refused", "could not connect to server", "Can't connect to")):
        return {"erreur": "base_injoignable"}
    return reponse


def appeler(python: str, manage, demande: dict, delai: int = 120) -> dict:
    """Exécute la demande dans le projet ; renvoie toujours un dictionnaire ({"erreur": …} en cas d'échec)."""
    try:
        r = subprocess.run([python, str(manage), "shell", "-c", SCRIPT], cwd=str(manage.parent), input=json.dumps(demande),
                           capture_output=True, text=True, errors="replace", timeout=delai)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"erreur": str(e) if isinstance(e, OSError) else f"timeout {delai} s"}
    for ligne in reversed(r.stdout.splitlines()):
        if ligne.startswith(MARQUE):
            return _signaler_base(json.loads(ligne[len(MARQUE):]))
    lignes = (r.stderr or r.stdout).strip().splitlines()
    return _signaler_base({"erreur": "\n".join(lignes[-4:]) if lignes else f"code {r.returncode}"})


def migrer(python: str, manage, base: str, delai: int = 600) -> dict:
    """Applique les migrations (crée les tables des comptes) et attend la fin."""
    try:
        r = subprocess.run([python, str(manage), "migrate", "--noinput", f"--database={base}"], cwd=str(manage.parent),
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=delai)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"erreur": str(e) if isinstance(e, OSError) else f"timeout {delai} s"}
    lignes = (r.stderr or r.stdout).strip().splitlines()
    return {"nom": base} if r.returncode == 0 else _signaler_base({"erreur": "\n".join(lignes[-4:]) if lignes else f"code {r.returncode}"})
