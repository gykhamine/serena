"""État de shell persistant d'un onglet du terminal.

Chaque commande tourne dans un nouveau bash (sous pty) ; pour qu'un onglet se comporte comme un vrai terminal,
on enveloppe la commande : au départ elle retrouve l'état de la précédente (dossier, variables exportées ou non,
fonctions, alias) et, à la sortie (trap EXIT, donc aussi après `exit`), elle le consigne dans un dossier temporaire
que ``collect`` relit. Aucun GTK ici : testable seul (tests/test_shell_state.py)."""
import os, shlex, shutil, tempfile

_NEVER_ENV = {"_", "SHLVL", "PWD"}                                  # variations propres à chaque bash, sans intérêt
_NEVER_VAR = r"^(__.*|D|BASH.*|FUNCNAME|PIPESTATUS|COMP.*|_|LINENO|PWD|SHLVL|OPTIND|RANDOM|SECONDS|DIRSTACK|GROUPS|IFS|REPLY)$"
_MAX_RC = 1_000_000                                                  # octets : au-delà on garde l'état précédent

_TRAP = ('__gs=$?; pwd > "$D/cwd"; env -0 > "$D/e1"; { alias -p; declare -f; printf "OLDPWD=%q\\n" "$OLDPWD"; '
         'compgen -v | sort | comm -13 "$D/v0" - | grep -Ev "' + _NEVER_VAR + '" '
         '| while read -r __v; do declare -p "$__v" 2>/dev/null; done | grep -v "^declare -[a-zA-Z-]*x"; } > "$D/rc" 2>/dev/null; exit $__gs')


def _read(path, mode="rb"):
    try:
        with open(path, mode, **({"errors": "replace", "encoding": "utf-8"} if "b" not in mode else {})) as f: return f.read()
    except OSError: return None


def _read_env(path):
    raw = _read(path)
    if raw is None: return None
    out = {}
    for item in raw.split(b"\0"):
        k, sep, v = os.fsdecode(item).partition("=")
        if sep and k: out[k] = v
    return out


class ShellState:
    def __init__(self):
        self.cwd = None; self.env = {}; self.rc = ""; self.mode = None

    def start_dir(self, root):
        for d in (self.cwd, root):
            if d and os.path.isdir(d): return str(d)
        return None

    def prepare(self, cmd, root, mode, other_user=False):
        """-> (script à passer à bash -c, dossier de travail temporaire, dossier de départ)."""
        if self.mode is not None and self.mode != mode: self.env = {}     # root <-> utilisateur : HOME, USER… ne se mélangent pas
        self.mode = mode
        wd = tempfile.mkdtemp(prefix="gscode_sh_", dir="/tmp" if other_user else None); os.chmod(wd, 0o777 if other_user else 0o700)
        lines = [f"export {k}={shlex.quote(v)}" if v is not None else f"unset {k}" for k, v in self.env.items()]
        with open(os.path.join(wd, "state.sh"), "w", encoding="utf-8") as f: f.write("\n".join(lines) + "\n" + self.rc + "\n")
        if other_user: os.chmod(os.path.join(wd, "state.sh"), 0o644)
        start = self.start_dir(root)
        script = ((f"cd -- {shlex.quote(start)} 2>/dev/null\n" if start else "")      # avant l'état : sinon OLDPWD (cd -) serait écrasé
                  + f"D={shlex.quote(wd)}\nshopt -s expand_aliases\ncompgen -v | sort > \"$D/v0\"\n"
                  f". \"$D/state.sh\" 2>/dev/null\nenv -0 > \"$D/e0\"\n"
                  + f"trap '{_TRAP}' EXIT\n{cmd}")
        return script, wd, start

    def collect(self, wd):
        """Relit l'état laissé par la commande. -> nouveau dossier courant, ou None si inchangé / non relu."""
        e0, e1 = _read_env(os.path.join(wd, "e0")), _read_env(os.path.join(wd, "e1"))
        if e0 is None or e1 is None: return None                          # commande tuée / exec : état précédent conservé
        for k, v in e1.items():
            if k not in _NEVER_ENV and not k.startswith("BASH_FUNC_") and e0.get(k) != v: self.env[k] = v
        for k in e0:
            if k not in e1 and k not in _NEVER_ENV: self.env[k] = None   # unset
        rc = _read(os.path.join(wd, "rc"), "r")
        if rc is not None and len(rc) <= _MAX_RC: self.rc = rc
        new = (_read(os.path.join(wd, "cwd"), "r") or "").strip()
        if new and os.path.isdir(new) and new != self.cwd:
            changed = new; self.cwd = new; return changed
        return None

    @staticmethod
    def cleanup(wd): shutil.rmtree(wd, ignore_errors=True)
