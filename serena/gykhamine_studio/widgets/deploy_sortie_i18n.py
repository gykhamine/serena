"""Traduction (i18n) des lignes brutes émises par Nuitka / gcc / Python dans le journal de déploiement.
Une ligne inconnue (code, chemin, sortie libre) est rendue telle quelle ; jamais d'exception."""
from __future__ import annotations
from ..erreurs import signaler_erreur
import re
from ..i18n import tf

_K = "widgets/deploy_compile_dialog.py:out:"
_REGLES = [
    (re.compile('^Nuitka-Options:INFO: (.*)$'), 'opt_info'),
    (re.compile('^Nuitka-Options:WARNING: (.*)$'), 'opt_warn'),
    (re.compile('^Nuitka:INFO: (.*)$'), 'nk_info'),
    (re.compile('^Nuitka:WARNING: (.*)$'), 'nk_warn'),
    (re.compile('^Nuitka-Scons:INFO: (.*)$'), 'sc_info'),
    (re.compile('^Nuitka-Scons:WARNING: (.*)$'), 'sc_warn'),
    (re.compile('^Nuitka-Plugins:WARNING: (.*)$'), 'pl_warn'),
    (re.compile('^Nuitka-Plugins:INFO: (.*)$'), 'pl_info'),
    (re.compile('^FATAL: (.*)$'), 'fatal'),
    (re.compile('^Nuitka:ERROR: (.*)$'), 'nk_err'),
    (re.compile('^Traceback \\(most recent call last\\):$'), 'tb'),
    (re.compile('^(\\s*)File "(.*)", line (\\d+), in (.*)$'), 'tb_file'),
    (re.compile('^(\\s*)In file included from (.*)$'), 'gcc_incl'),
    (re.compile('^(.*?): In function ‘(.*)’:$'), 'gcc_func'),
    (re.compile('^collect2: error: ld returned (\\d+) exit status$'), 'ld_exit'),
    (re.compile('^(.*?): (fatal error): (.*)$'), 'gcc_fatal'),
    (re.compile('^(.*?): error: (.*)$'), 'gcc_err'),
    (re.compile('^(.*?): warning: (.*)$'), 'gcc_warn'),
    (re.compile('^(.*?): note: (.*)$'), 'gcc_note'),
    (re.compile('^(.*): undefined reference to (.*)$'), 'ld_undef'),
    (re.compile('^(\\w+Error|\\w*Exception): (.*)$'), 'py_exc'),
    (re.compile('^Error, (.*)$'), 'err_comma'),
    (re.compile('^Starting Python compilation with:$'), 'start'),
    (re.compile('^Completed Python level compilation and optimization\\.$'), 'py_done'),
    (re.compile('^Generating source code for C backend compiler\\.$'), 'gen_c'),
    (re.compile('^Running data composer tool for optimization of constants\\.$'), 'composer'),
    (re.compile('^Running C compilation via Scons\\.$'), 'scons'),
    (re.compile('^Backend C compiler: (.*)\\.?$'), 'backend'),
    (re.compile('^Backend linking program with (\\d+) files \\(in parallel\\)\\.$'), 'linking'),
    (re.compile('^Backend C compiler: (.*)$'), 'backend2'),
    (re.compile("^Successfully created '(.*)'\\.$"), 'created'),
    (re.compile("^Keeping build directory '(.*)'\\.$"), 'keep_build'),
]


def traduire_ligne(ligne: str) -> str:
    try:
        for motif, cle in _REGLES:
            m = motif.match(ligne)
            if m:
                return tf(_K + cle, *m.groups())
    except Exception:  # noqa: BLE001 — l'affichage brut vaut mieux qu'un journal cassé
        signaler_erreur()
    return ligne
