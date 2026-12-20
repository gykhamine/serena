"""Rendu du journal : texte court (notification) et Markdown complet (export). Pur Python ; `t` = fonction de traduction."""
from __future__ import annotations

import time

from .model import KINDS


def format_duration(sec: float) -> str:
    sec = max(0, int(sec))
    h, reste = divmod(sec, 3600)
    m, s = divmod(reste, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def _heure(ts: float, fmt: str = "%H:%M:%S") -> str:
    return time.strftime(fmt, time.localtime(ts))


def _chemin(p: str) -> str:
    return "`" + p.replace("`", "'") + "`" if p else "—"


def label(session, t) -> str:
    return session.name or t("session.untitled")


def short_text(journal, t, now: float | None = None) -> str:
    s = journal.current
    now = journal.clock() if now is None else now
    duree = format_duration(s.duration(now))
    if s.total == 0:
        return t("summary.empty", label(s, t), duree)
    return t("summary.line", label(s, t), s.total, duree, s.counts.get("saved", 0))


def render_markdown(journal, t, now: float | None = None, timeline: int = 50, top: int = 10) -> str:
    s = journal.current
    now = journal.clock() if now is None else now
    L = [f"# {t('md.title', label(s, t))}", "",
         f"_{t('md.started', _heure(s.started, '%Y-%m-%d %H:%M'), format_duration(s.duration(now)))}_", ""]
    L += [f"## {t('md.counts')}", ""]
    if s.total:
        L += [f"| {t('md.col_event')} | {t('md.col_count')} |", "|---|---:|"]
        L += [f"| {t('kind.' + k)} | {s.counts[k]} |" for k in KINDS if s.counts.get(k)]
    else:
        L += [t("md.no_events")]
    if s.per_file:
        L += ["", f"## {t('md.top_files')}", ""]
        L += [f"{i}. {_chemin(p)} — {n}" for i, (p, n) in enumerate(s.top_files(top), 1)]
    if s.entries:
        recent = s.entries[-timeline:]
        L += ["", f"## {t('md.timeline', len(recent))}", ""]
        L += [f"- {_heure(e['ts'])} · {t('kind.' + e['kind'])} · {_chemin(e.get('path', ''))}" for e in recent]
    if journal.history:
        L += ["", f"## {t('md.history')}", "",
              f"| {t('md.col_project')} | {t('md.col_start')} | {t('md.col_duration')} | {t('md.col_total')} |", "|---|---|---|---:|"]
        for h in reversed(journal.history):
            fin = h.get("ended") or h["started"]
            L.append(f"| {h.get('name') or t('session.untitled')} | {_heure(h['started'], '%Y-%m-%d %H:%M')} "
                     f"| {format_duration(fin - h['started'])} | {h.get('total', 0)} |")
    return "\n".join(L) + "\n"
