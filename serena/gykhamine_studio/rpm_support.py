"""rpm_support — ouvrir un paquet RPM comme un projet : en-tête, extraction, spec, dépendances, recompilation.

Module pur (ni GTK, ni import du projet), partagé par app/projects.py (ouverture) et widgets/rpm_dialog.py (maintenance).
L'en-tête RPM et le contenu (cpio) sont lus en Python (gzip/xz/bz2/zstd) : ni rpm2cpio ni cpio requis. rpm, dnf et rpmbuild ne servent
qu'aux dépendances et à la recompilation. Disposition d'un projet RPM = arborescence rpmbuild (_topdir = dossier du projet) :
  SPECS/<nom>.spec      spec d'origine (paquet source .src.rpm) ou spec RECONSTRUIT depuis l'en-tête (paquet binaire)
  SOURCES/              sources du .src.rpm ; paquet binaire : SOURCES/payload/ = contenu installé par le paquet
  .gscode_rpm.json      marqueur : paquet d'origine, nom/version/release/arch, parent (projet enfant), spec"""
from __future__ import annotations
import bz2, gzip, json, lzma, os, re, shutil, stat, struct, subprocess, time, zlib
from pathlib import Path

MARQUEUR = ".gscode_rpm.json"


class RpmErreur(ValueError):
    """Erreur de lecture/édition d'un paquet : `cle` = clé i18n (rpm_support.py:err:<code>), traduite par l'appelant via libelle()."""
    def __init__(self, code, *args):
        super().__init__(code)
        self.cle, self.args_ = "rpm_support.py:err:" + code, args


def libelle(exc, tf) -> str:
    """Texte de `exc` pour l'utilisateur : traduit si c'est une RpmErreur (tf = i18n.tf), sinon son message."""
    return tf(exc.cle, *exc.args_) if isinstance(exc, RpmErreur) else str(exc)
_T = dict(nom=1000, version=1001, release=1002, epoch=1003, resume=1004, description=1005, licence=1014, url=1020, arch=1022,
          source_rpm=1044, compresseur=1125, src_flag=1106, dirindex=1116, basenames=1117, dirnames=1118, fsizes=1028, fmodes=1030,
          fflags=1037, fuser=1039, fgroup=1040, flink=1036, req=1049, reqf=1048, reqv=1050, prov=1047, provf=1112, provv=1113,
          conf=1054, conff=1053, confv=1055, obs=1090, obsf=1114, obsv=1115, ctime=1080, cname=1081, ctext=1082)
_SCRIPTS = {"pre": (1023, 1085), "post": (1024, 1086), "preun": (1025, 1087), "postun": (1026, 1088),
            "pretrans": (1151, 1153), "posttrans": (1152, 1154)}
_OPS = {0x02: "<", 0x04: ">", 0x08: "=", 0x0A: "<=", 0x0C: ">="}   # RPMSENSE_LESS | GREATER | EQUAL
_AUTO = re.compile(r"^rpmlib\(|\.so[.\d]*(\(|$)|^/|^config\(|^(perl|python3?dist|pkgconfig|font|application|metainfo|mimehandler|bundled)\(")   # dépendances ajoutées par rpmbuild


def _lire_bloc(f):
    """Lit un en-tête RPM (signature ou principal) : {tag: valeur}. Les valeurs suivent le type du tag (str, int, liste, bytes)."""
    magic = f.read(16)
    if len(magic) < 16 or magic[:3] != b"\x8e\xad\xe8":
        raise RpmErreur("entete")
    n, taille = struct.unpack(">II", magic[8:16])
    index, data = f.read(16 * n), f.read(taille)
    out = {}
    for i in range(n):
        tag, typ, off, cnt = struct.unpack(">IIII", index[16 * i:16 * i + 16])
        if typ in (6, 9, 8):      # STRING, I18NSTRING, STRING_ARRAY
            vals = []
            for _ in range(1 if typ == 6 else cnt):
                fin = data.index(b"\0", off)
                vals.append(data[off:fin].decode("utf-8", "replace")); off = fin + 1
            out[tag] = vals[0] if typ in (6, 9) and cnt == 1 else vals
        elif typ in (2, 3, 4, 5):
            sz, fmt = {2: (1, "B"), 3: (2, "H"), 4: (4, "I"), 5: (8, "Q")}[typ]
            out[tag] = list(struct.unpack(">" + fmt * cnt, data[off:off + sz * cnt]))
        elif typ == 7:
            out[tag] = data[off:off + cnt]
    return out


def _liste(v):
    return v if isinstance(v, list) else ([] if v is None else [v])


def lire_entete(chemin) -> dict:
    """Métadonnées d'un .rpm / .src.rpm (sans rien extraire)."""
    with open(chemin, "rb") as f:
        lead = f.read(96)
        if lead[:4] != b"\xed\xab\xee\xdb":
            raise RpmErreur("pas_rpm")
        _lire_bloc(f)                                  # signature : ignorée
        f.seek((f.tell() + 7) & ~7)                    # signature complétée à 8 octets
        h = _lire_bloc(f)
        debut = f.tell()
    g = lambda cle, d="": h.get(_T[cle], d)
    col = lambda cle: _liste(g(cle, []))
    def deps(n, fl, v):
        fl, v = col(fl), col(v)
        return [(a, _OPS.get((fl[i] if i < len(fl) else 0) & 0x0E, ""), v[i] if i < len(v) else "") for i, a in enumerate(col(n))]
    dirs, bases, idx = col("dirnames"), col("basenames"), col("dirindex")
    cols = {k: col(k) for k in ("fmodes", "fsizes", "fflags", "fuser", "fgroup", "flink")}
    pick = lambda k, i, d: cols[k][i] if i < len(cols[k]) else d
    fich = [dict(chemin=dirs[idx[i]] + b, mode=pick("fmodes", i, 0), taille=pick("fsizes", i, 0), flags=pick("fflags", i, 0),
                 user=pick("fuser", i, "root"), groupe=pick("fgroup", i, "root"), lien=pick("flink", i, "")) for i, b in enumerate(bases)]
    scripts = {k: (h[a], " ".join(_liste(h.get(b)))) for k, (a, b) in _SCRIPTS.items() if h.get(a)}
    source = struct.unpack(">H", lead[6:8])[0] == 1      # lead : type 1 = paquet source
    ep = col("epoch")
    return dict(nom=g("nom"), version=g("version"), release=g("release"), epoch=ep[0] if ep else None, arch="src" if source else g("arch", "noarch"),
                resume=g("resume"), description=g("description"), licence=g("licence"), url=g("url"), source_rpm=g("source_rpm"),
                est_source=source, compresseur=g("compresseur") or "gzip", requires=deps("req", "reqf", "reqv"),
                provides=deps("prov", "provf", "provv"), conflicts=deps("conf", "conff", "confv"), obsoletes=deps("obs", "obsf", "obsv"),
                scripts=scripts, fichiers=fich, debut_contenu=debut, changelog=list(zip(col("ctime"), col("cname"), col("ctext"))))


class _Flux:
    """Lecture séquentielle d'un contenu compressé (read(n) exact), sans tout charger en mémoire."""
    def __init__(self, f, algo):
        self.f, self.tampon, self.proc = f, bytearray(), None
        if algo in ("zstd", "zst"):
            try:
                from compression.zstd import ZstdDecompressor      # Python 3.14+
                self.dec = ZstdDecompressor()
            except ImportError:                                    # repli : l'outil zstd du système
                self.proc = subprocess.Popen(["zstd", "-dc"], stdin=f, stdout=subprocess.PIPE); self.dec = None
        else:
            self.dec = {"gzip": lambda: zlib.decompressobj(31), "xz": lzma.LZMADecompressor, "lzma": lzma.LZMADecompressor,
                        "bzip2": bz2.BZ2Decompressor}.get(algo, lambda: None)()
            if self.dec is None:
                raise RpmErreur("compression", algo)

    def read(self, n):
        while len(self.tampon) < n:
            brut = self.proc.stdout.read(1 << 20) if self.proc else self.f.read(1 << 20)
            if not brut:
                break
            self.tampon += brut if self.proc else self.dec.decompress(brut)
        sortie = bytes(self.tampon[:n]); del self.tampon[:n]
        return sortie

    def fermer(self):
        if self.proc:
            self.proc.stdout.close(); self.proc.wait()


def _sous(dest: Path, nom: str) -> Path | None:
    """Chemin d'un membre du cpio, JAMAIS en dehors de dest (.., absolu) ni à travers un lien symbolique."""
    parts = [p for p in nom.split("/") if p not in ("", ".")]
    if not parts or ".." in parts:
        return None
    p, base = dest.joinpath(*parts), os.path.realpath(dest)
    reel = os.path.realpath(p.parent)
    return p if reel == base or reel.startswith(base + os.sep) else None


def _ecrire(flux, cible: Path, taille: int):
    with open(cible, "wb") as o:
        while taille:
            b = flux.read(min(taille, 1 << 20))
            if not b:
                raise RpmErreur("tronque")
            o.write(b); taille -= len(b)


def extraire(chemin, dest, info: dict | None = None) -> int:
    """Extrait le contenu du paquet dans `dest` (cpio newc). Retourne le nombre de fichiers. Droits recalés pour l'utilisateur
    (jamais setuid/setgid) : le dossier extrait reste modifiable et supprimable."""
    info = info or lire_entete(chemin)
    dest = Path(dest); dest.mkdir(parents=True, exist_ok=True)
    nb, attente = 0, {}                       # attente : liens physiques dont les données arrivent avec le DERNIER lien du cpio
    with open(chemin, "rb") as f:
        f.seek(info["debut_contenu"])
        flux = _Flux(f, info["compresseur"])
        try:
            while True:
                ent = flux.read(110)
                if len(ent) < 110 or ent[:5] != b"07070" or ent[5:6] not in (b"1", b"2"):
                    raise RpmErreur("cpio")
                ino, mode, nlink, taille, nomlen = (int(ent[6 + 8 * i:14 + 8 * i], 16) for i in (0, 1, 4, 6, 11))
                nom = flux.read(nomlen).rstrip(b"\0").decode("utf-8", "replace")
                flux.read(-(110 + nomlen) % 4)
                cible = None if nom == "TRAILER!!!" else _sous(dest, nom)
                if nom == "TRAILER!!!":
                    break
                reste = -taille % 4
                if cible is None or not (stat.S_ISDIR(mode) or stat.S_ISLNK(mode) or stat.S_ISREG(mode)):
                    flux.read(taille + reste); continue
                if cible.is_symlink() or (cible.exists() and not stat.S_ISDIR(mode)):
                    cible.unlink()
                if stat.S_ISDIR(mode):
                    cible.mkdir(parents=True, exist_ok=True); cible.chmod((mode & 0o777) | 0o700)
                elif stat.S_ISLNK(mode):
                    cible.parent.mkdir(parents=True, exist_ok=True); os.symlink(flux.read(taille).decode("utf-8", "replace"), cible)
                else:
                    cible.parent.mkdir(parents=True, exist_ok=True)
                    if taille or nlink == 1:
                        _ecrire(flux, cible, taille); cible.chmod((mode & 0o777) | 0o600)
                        for c in attente.pop(ino, []):
                            if c.is_symlink() or c.exists(): c.unlink()
                            shutil.copyfile(cible, c); c.chmod(cible.stat().st_mode)
                    else:
                        attente.setdefault(ino, []).append(cible)
                    nb += 1
                flux.read(reste)
        finally:
            flux.fermer()
    for restants in attente.values():         # liens physiques de fichiers vides : créés vides
        for c in restants: c.touch()
    return nb


def _date(t=None) -> str:
    """Date au format %changelog (« Mon Jan 02 2006 »), toujours en anglais : rpmbuild refuse les noms de jour/mois localisés."""
    g = time.gmtime(t if t is not None else time.time())
    return f"{'Mon Tue Wed Thu Fri Sat Sun'.split()[g.tm_wday]} {'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[g.tm_mon - 1]} {g.tm_mday:02d} {g.tm_year}"


def spec_reconstruit(info: dict) -> str:
    """Spec reconstruit depuis l'en-tête d'un paquet BINAIRE (le spec d'origine n'existe que dans le .src.rpm) : permet de relire,
    modifier puis RECONSTRUIRE le paquet à partir du contenu extrait (SOURCES/payload)."""
    def dep(t):
        n, op, v = t
        return f"{n} {op} {v}" if op and v else n
    L = ["# Spec RECONSTRUIT depuis l'en-tête du paquet binaire — ce n'est pas le spec d'origine (celui-ci est dans le .src.rpm).",
         "# Les dépendances ajoutées automatiquement par rpmbuild (bibliothèques .so, rpmlib, chemins) sont retirées : rpmbuild les recalcule.",
         "%global debug_package %{nil}", "%global __os_install_post %{nil}", "%global _build_id_links none", "%global _missing_build_ids_terminate_build 0", "",
         f"Name:           {info['nom']}", f"Version:        {info['version']}", f"Release:        {info['release']}"]
    if info.get("epoch") is not None: L.append(f"Epoch:          {info['epoch']}")
    L += [f"Summary:        {info['resume']}", f"License:        {info['licence'] or 'Unspecified'}"]
    if info["url"]: L.append(f"URL:            {info['url']}")
    if info["arch"] == "noarch": L.append("BuildArch:      noarch")
    for etiq, cle in (("Requires", "requires"), ("Provides", "provides"), ("Conflicts", "conflicts"), ("Obsoletes", "obsoletes")):
        for d in info[cle]:
            if not _AUTO.search(d[0]) and not (cle == "provides" and d[0] == info["nom"]):
                L.append(f"{etiq + ':':<16}{dep(d)}")
    L += ["", "%description", (info["description"] or info["resume"]).replace("%", "%%"), "", "%prep", "%build", "", "%install",
          "mkdir -p %{buildroot}", "cp -a %{_sourcedir}/payload/. %{buildroot}/", ""]
    for nom, (corps, prog) in info["scripts"].items():
        L += [f"%{nom}" + (f" -p {prog}" if prog and prog.strip() not in ("/bin/sh", "<lua>") else ""), corps.rstrip().replace("%", "%%"), ""]
    L += ["%files", "%defattr(-,root,root,-)"]
    for f in info["fichiers"]:
        marque = "%config(noreplace) " if f["flags"] & 1 else "%doc " if f["flags"] & 2 else "%license " if f["flags"] & 0x80 else "%ghost " if f["flags"] & 0x40 else ""
        if stat.S_ISDIR(f["mode"]): marque = "%dir "
        L.append(f'{marque}%attr({f["mode"] & 0o7777:04o},{f["user"]},{f["groupe"]}) "{f["chemin"].replace("%", "%%")}"')
    L += ["", "%changelog"]
    for t, n, txt in info["changelog"]:
        L += [f"* {_date(t)} {n}", txt.rstrip().replace("%", "%%"), ""]
    return "\n".join(L) + "\n"


def nom_projet(info: dict) -> str:
    return f"{info['nom']}-{info['version']}-{info['release']}.{'src' if info['est_source'] else info['arch']}"


def marqueur(projet) -> dict | None:
    """Marqueur d'un projet RPM (None si le dossier n'en est pas un)."""
    try:
        return json.loads((Path(projet) / MARQUEUR).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def ouvrir(chemin, racine_projets, parent=None) -> Path:
    """Place le paquet dans <racine_projets>/<nom-version-release.arch> (extrait, spec en place, marqueur écrit) et retourne ce dossier.
    Déjà ouvert depuis le même fichier : le dossier existant est rendu tel quel (le travail fait dedans n'est jamais écrasé).
    Échec : le dossier à moitié rempli est supprimé."""
    chemin = Path(chemin).resolve(); racine = Path(racine_projets); info = lire_entete(chemin)
    base = nom_projet(info); dest, n = racine / base, 1
    while dest.exists():
        m = marqueur(dest)
        if m and m.get("rpm") == str(chemin):
            return dest
        n += 1; dest = racine / f"{base}_{n}"
    src = dest / "SOURCES" / ("" if info["est_source"] else "payload")
    try:
        extraire(chemin, src, info)
        (dest / "SPECS").mkdir(parents=True, exist_ok=True)
        if info["est_source"]:
            specs = sorted(src.glob("*.spec")); spec = dest / "SPECS" / (specs[0].name if specs else info["nom"] + ".spec")
            if specs: shutil.move(str(specs[0]), spec)
        else:
            spec = dest / "SPECS" / f"{info['nom']}.spec"; spec.write_text(spec_reconstruit(info), encoding="utf-8")
        for d in ("BUILD", "BUILDROOT", "RPMS", "SRPMS"): (dest / d).mkdir(exist_ok=True)
        (dest / MARQUEUR).write_text(json.dumps(dict(
            rpm=str(chemin), nom=info["nom"], version=info["version"], release=info["release"], arch=info["arch"], source=info["est_source"],
            source_rpm=info["source_rpm"], parent=str(parent) if parent else None, spec=str(spec.relative_to(dest))), indent=1), encoding="utf-8")
    except Exception:
        shutil.rmtree(dest, ignore_errors=True); raise
    return dest


def specs(projet) -> list[Path]:
    return sorted((Path(projet) / "SPECS").glob("*.spec"))


def enfants(projet, racine_projets) -> list[Path]:
    """Projets RPM ouverts à partir de celui-ci (sources récupérés, dépendances ouvertes)."""
    p = str(Path(projet))
    return [d for d in sorted(Path(racine_projets).glob("*")) if (m := marqueur(d)) and m.get("parent") == p]


def nouvelle_release(spec, message: str, auteur: str) -> str:
    """« Faire évoluer » : Release + 1 dans le spec et entrée %changelog en tête. Retourne la nouvelle release."""
    p = Path(spec); txt = p.read_text(encoding="utf-8")
    m = re.search(r"^(Release:\s*)(\d+)(.*)$", txt, re.M)
    if not m:
        raise RpmErreur("release")
    nv = str(int(m.group(2)) + 1)
    txt = txt[:m.start()] + m.group(1) + nv + m.group(3) + txt[m.end():]
    ver = re.search(r"^Version:\s*(\S+)", txt, re.M)
    entree = f"* {_date()} {auteur} - {ver.group(1) if ver else ''}-{nv}\n- {message}\n\n"
    txt = re.sub(r"^%changelog[ \t]*\n", lambda x: x.group(0) + entree, txt, count=1, flags=re.M) if re.search(r"^%changelog", txt, re.M) \
        else txt.rstrip("\n") + "\n\n%changelog\n" + entree
    p.write_text(txt, encoding="utf-8")
    return nv


def commandes(projet, spec=None) -> dict[str, tuple[list[str], bool]]:
    """Commandes de maintenance d'un projet RPM : {id: (argv, root)}. Tout se passe dans le dossier du projet (_topdir)."""
    projet = Path(projet); m = marqueur(projet) or {}; spec = str(spec or (specs(projet) or [""])[0])
    top = ["--define", f"_topdir {projet}"]
    c = {"prep": (["rpmbuild", "-bp", *top, spec], False), "compiler": (["rpmbuild", "-bc", *top, spec], False),
         "binaire": (["rpmbuild", "-bb", *top, spec], False), "complet": (["rpmbuild", "-ba", *top, spec], False),
         "srpm": (["rpmbuild", "-bs", *top, spec], False)}
    if (rpms := sorted(projet.glob("RPMS/*/*.rpm"))):        # lu au moment de l'appel : voit ce que la dernière recompilation a produit
        c["installer"] = (["dnf", "install", "-y", *map(str, rpms)], True)
    if not m.get("source"):
        c["source"] = (["dnf", "download", "--source", "--destdir", str(projet / "SRPMS"), f"{m.get('nom')}-{m.get('version')}-{m.get('release')}"], False)
    else:
        c["builddep"] = (["dnf", "builddep", "-y", spec], True)
    return c


def etat_dependances(requires) -> list[tuple[str, str, str]]:
    """[(dépendance, paquet installé qui la fournit ou '')] — rpm -q --whatprovides, sans réseau. Les dépendances
    automatiques (bibliothèques .so, rpmlib) sont incluses : ce sont elles qui désignent les paquets système dont dépend le projet."""
    noms = [d[0] for d in requires if not d[0].startswith("rpmlib(")]
    sortie = []
    for n in noms:
        r = subprocess.run(["rpm", "-q", "--whatprovides", "--qf", "%{NAME}\n", "--", n], capture_output=True, text=True)
        paquet = r.stdout.split("\n")[0].strip() if r.returncode == 0 else ""
        sortie.append((n, paquet))
    return sortie


def dependants(nom: str) -> list[str]:
    """Paquets installés qui dépendent de `nom` (rpm -q --whatrequires) : ce que l'évolution du projet peut casser."""
    r = subprocess.run(["rpm", "-q", "--whatrequires", "--qf", "%{NAME}\n", "--", nom], capture_output=True, text=True)
    return sorted({l.strip() for l in r.stdout.splitlines() if l.strip() and not l.startswith("no package")}) if r.returncode == 0 else []


def trouver_rpm(nom: str, dossier) -> Path | None:
    """Paquet `nom-<version>.rpm` déjà téléchargé dans `dossier` (le plus récent), sinon None."""
    tous = [p for p in Path(dossier).glob(f"{nom}-[0-9]*.rpm") if not p.name.endswith(".src.rpm") and re.match(rf"^{re.escape(nom)}-\d", p.name)]
    return max(tous, key=lambda p: p.stat().st_mtime) if tous else None


def telecharger(nom: str, dossier) -> Path | None:
    """Paquet `nom` déjà présent dans `dossier`, sinon téléchargé (dnf download) : d'abord la version INSTALLÉE sur ce système, à défaut la
    dernière du dépôt. None si introuvable."""
    if (p := trouver_rpm(nom, dossier)):
        return p
    r = subprocess.run(["rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}", "--", nom], capture_output=True, text=True)
    for cible in ([f"{nom}-{r.stdout}"] if r.returncode == 0 else []) + [nom]:
        subprocess.run(["dnf", "download", "--destdir", str(dossier), cible], capture_output=True, text=True, timeout=1800)
        if (p := trouver_rpm(nom, dossier)):
            return p
    return None
