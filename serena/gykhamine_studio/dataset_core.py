"""Lecture seule de jeux de données tabulaires (sans GTK, sans dépendance externe) : CSV / TSV (encodage et séparateur détectés) et XLSX / XLSM
(zip + XML de la bibliothèque standard). Sert à VISUALISER un dataset avant de le traiter ; rien n'est jamais écrit."""
from __future__ import annotations
import csv, datetime as _dt, io, re, sys, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

EXTENSIONS = (".csv", ".tsv", ".xlsx", ".xlsm")
MAX_ROWS = 200_000      # lignes lues au plus (la fenêtre en affiche autant, virtualisées)
MAX_COLS = 2_000
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
       "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
_RELNS = "{http://schemas.openxmlformats.org/package/2006/relationships}"
_DATE_IDS = set(range(14, 23)) | set(range(27, 37)) | set(range(45, 48)) | set(range(50, 59))


class TableError(Exception):
    """Fichier illisible : `.code` désigne la clé de traduction à afficher (suffixe de widgets/dataset_viewer.py:err_*)."""
    def __init__(self, code, detail=""):
        super().__init__(code); self.code, self.detail = code, detail


def sheet_names(path) -> list[str]:
    """Noms des feuilles (xlsx) ; liste vide pour un CSV / TSV."""
    p = Path(path)
    if p.suffix.lower() not in (".xlsx", ".xlsm"): return []
    try:
        with zipfile.ZipFile(p) as z: return [n for n, _t in _sheets(z)]
    except (zipfile.BadZipFile, KeyError, ET.ParseError, OSError) as e:
        raise TableError("bad_xlsx", str(e))


def read_table(path, sheet=0, max_rows=MAX_ROWS):
    """-> (lignes, tronqué) ; chaque ligne est une liste de chaînes de même longueur (cellules vides = '')."""
    p = Path(path); ext = p.suffix.lower()
    if ext in (".csv", ".tsv"): rows, cut = _read_csv(p, max_rows, "\t" if ext == ".tsv" else None)
    elif ext in (".xlsx", ".xlsm"): rows, cut = _read_xlsx(p, sheet, max_rows)
    else: raise TableError("unsupported", ext)
    width = min(max((len(r) for r in rows), default=0), MAX_COLS)
    return [(r + [""] * width)[:width] for r in rows], cut


# CSV / TSV --------------------------------------------------------------------------------------------------------------------
def _decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig",):
        try: return raw.decode(enc)
        except UnicodeDecodeError: pass
    try: return raw.decode("cp1252")
    except UnicodeDecodeError: return raw.decode("latin-1", "replace")


def _read_csv(p, max_rows, delim):
    try: text = _decode(p.read_bytes())
    except OSError as e: raise TableError("read", str(e))
    if delim is None:
        head = text[:20000]
        try: delim = csv.Sniffer().sniff(head, delimiters=",;\t|").delimiter
        except csv.Error: delim = max(",;\t|", key=lambda d: head.count(d))
    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
    rows, cut = [], False
    for r in csv.reader(io.StringIO(text, newline=""), delimiter=delim):
        if len(rows) >= max_rows: cut = True; break
        rows.append(r)
    return rows, cut


# XLSX ---------------------------------------------------------------------------------------------------------------------------
def _sheets(z):
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")).iter(_RELNS + "Relationship")}
    out = []
    for s in wb.find("m:sheets", _NS):
        tgt = rels.get(s.get("{%s}id" % _NS["r"]), "")
        out.append((s.get("name"), tgt.lstrip("/") if tgt.startswith("/") else "xl/" + tgt))
    return out


def _col_index(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(): n = n * 26 + ord(ch) - 64
    return n - 1


def _fmt_num(v):
    try: f = float(v)
    except ValueError: return v
    return str(int(f)) if f == int(f) and abs(f) < 1e15 else repr(f)


def _read_xlsx(p, sheet, max_rows):
    try:
        with zipfile.ZipFile(p) as z:
            sheets = _sheets(z)
            name, target = sheets[sheet if isinstance(sheet, int) else [n for n, _t in sheets].index(sheet)]
            shared = []
            if "xl/sharedStrings.xml" in z.namelist():
                for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", _NS):
                    shared.append("".join(t.text or "" for t in si.iter("{%s}t" % _NS["m"])))
            date_xf = _date_styles(z)
            rows, cut = [], False
            with z.open(target) as f:
                for _ev, el in ET.iterparse(f):
                    if el.tag != "{%s}row" % _NS["m"]: continue
                    if len(rows) >= max_rows: cut = True; break
                    row = []
                    for c in el.findall("m:c", _NS):
                        i = _col_index(c.get("r") or "A1") if c.get("r") else len(row)
                        if i >= MAX_COLS: continue
                        row.extend([""] * (i - len(row)))
                        row.append(_cell(c, shared, date_xf))
                    rows.append(row); el.clear()
            return rows, cut
    except (zipfile.BadZipFile, KeyError, IndexError, ValueError, ET.ParseError) as e:
        raise TableError("bad_xlsx", str(e))
    except OSError as e:
        raise TableError("read", str(e))


def _date_styles(z):
    """Indices de style (attribut s des cellules) dont le format est une date."""
    if "xl/styles.xml" not in z.namelist(): return set()
    root = ET.fromstring(z.read("xl/styles.xml"))
    custom = {int(n.get("numFmtId")) for n in root.iter("{%s}numFmt" % _NS["m"])
              if re.search(r"[ymdhs]", re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", n.get("formatCode", "").lower()))}
    xfs = root.find("m:cellXfs", _NS)
    return {i for i, xf in enumerate(xfs if xfs is not None else []) if int(xf.get("numFmtId", 0)) in _DATE_IDS | custom}


def _cell(c, shared, date_xf):
    t = c.get("t", "n")
    if t == "inlineStr": return "".join(x.text or "" for x in c.iter("{%s}t" % _NS["m"]))
    v = c.find("m:v", _NS)
    if v is None or v.text is None: return ""
    if t == "s":
        try: return shared[int(v.text)]
        except (ValueError, IndexError): return ""
    if t == "b": return "TRUE" if v.text == "1" else "FALSE"
    if t in ("str", "e"): return v.text
    if int(c.get("s", 0) or 0) in date_xf:
        try:
            d = _dt.datetime(1899, 12, 30) + _dt.timedelta(days=float(v.text))
            return d.strftime("%Y-%m-%d") if d.time() == _dt.time() else d.strftime("%Y-%m-%d %H:%M:%S")
        except (ValueError, OverflowError): pass
    return _fmt_num(v.text)
