"""Relit le JavaScript sorti des pages (dossier js/)."""
from pathlib import Path

_DOSSIER = Path(__file__).resolve().parent / "js"


def js(nom: str) -> str:
    return (_DOSSIER / nom).read_bytes().decode("utf-8")
