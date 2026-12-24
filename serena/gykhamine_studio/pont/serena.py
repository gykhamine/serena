"""Pont vers Serena en marche, pour les scripts lancés par Serena :  import serena

    serena.panneau._run_pg_rundb()                   # Control Panel : comme le clic sur le bouton
    serena.fichiers.load_project(serena.app.project_root.lire(), serena.app.config.lire())  # gestionnaire de fichiers
    serena.serena_hub.readme("depot")                # n'importe quel module de Serena
    print(serena.panneau.liste())                    # ce qui est disponible
    serena.app.config.lire()                         # lire une valeur (sans l'appeler)

Chaque appel s'exécute DANS Serena, sur sa boucle GTK. Ce qui n'est pas une valeur simple revient comme un nouveau
pont (utilisable de même, et en argument). Les fonctions Python (rappels) ne peuvent pas être passées en argument.
"""
import json
import os
import urllib.error
import urllib.request


def _envoyer(demande):
    try:
        url, jeton = os.environ["SERENA_API_URL"], os.environ["SERENA_API_TOKEN"]
    except KeyError:
        raise RuntimeError("Lancez ce script depuis Serena : le pont n'est pas ouvert") from None
    requete = urllib.request.Request(url + "/pont", json.dumps(demande, default=_encoder).encode(),
                                     {"X-GY-Plugin-Token": jeton, "Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(requete, timeout=330) as r:
            return _decoder(json.load(r).get("data"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(json.load(e).get("error", str(e))) from None


def _encoder(objet):
    if isinstance(objet, Pont) and objet._ref is not None and not objet._chemin:
        return {"__ref__": objet._ref}
    if isinstance(objet, os.PathLike):
        return os.fspath(objet)
    raise TypeError(f"Argument non transmissible : {type(objet).__name__}")


def _decoder(v):
    if isinstance(v, list):
        return [_decoder(x) for x in v]
    if isinstance(v, dict):
        if "__ref__" in v:
            return Pont(None, (), v["__ref__"], v.get("type", ""))
        return {k: _decoder(x) for k, x in v.items()}
    return v


class Pont:
    def __init__(self, racine, chemin=(), ref=None, type_=""):
        self._racine, self._chemin, self._ref, self._type = racine, tuple(chemin), ref, type_

    def __getattr__(self, nom):
        if nom.startswith("__"):
            raise AttributeError(nom)
        return Pont(self._racine, (*self._chemin, nom), self._ref)

    def _demande(self, action, **plus):
        return _envoyer({"action": action, "racine": self._racine, "ref": self._ref, "chemin": self._chemin, **plus})

    def __call__(self, *args, **kwargs):
        return self._demande("appeler", args=args, kwargs=kwargs)

    def lire(self):
        return self._demande("lire")

    def liste(self):
        return self._demande("liste")

    def __repr__(self):
        return f"<pont {self._type or self._racine or self._ref} {'.'.join(self._chemin)}>"


app = Pont("app")
panneau = Pont("panneau")        # Control Panel
fichiers = Pont("fichiers")      # gestionnaire de fichiers


def __getattr__(nom):            # serena.<module> : un module de Serena
    if nom.startswith("_"):
        raise AttributeError(nom)
    return Pont("module:" + nom)
