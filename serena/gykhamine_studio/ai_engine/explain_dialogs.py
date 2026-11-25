"""explain_dialogs — modification / explication de code par l'IA.

Extrait de `ai_engine.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import threading
from ..ui_icons import tab_label_box
import gi
from ..i18n import t, tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, GtkSource
from ..config import (
    set_margins, apply_dark_source_scheme, bind_window_close_controls, _install_failsafe_close_bar,
)
from ..database import get_cached_block, save_block_to_cache, get_cached_process, save_process_to_cache

from .inference import _moteur_inference_appel
from .chat_view import _ChatView


# --- NOUVEAU : Dialogues pour le Modificateur Contextuel (Version Simplifiée) ---
class AIModificationDialog(Gtk.Window):
    def __init__(self, parent, block, ai_engine, on_confirm_cb, project_root=None,
                 whole_file_content="", on_confirm_whole_cb=None):
        super().__init__()
        self.set_title(tf("ai_engine.py:1346:25", block['name']))
        self.set_transient_for(parent)
        self.set_default_size(1050, 750)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        self.block = block
        self.ai_engine = ai_engine
        self.on_confirm_cb = on_confirm_cb
        self.on_confirm_whole_cb = on_confirm_whole_cb
        self.whole_file_content = whole_file_content
        self.project_root = project_root
        self.modified_code = None
        self.context_deps = ""
        
        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        outer_content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        outer_content.set_vexpand(True)
        _root_box.append(outer_content)
        # Tout le contenu (diff + fil de statut + prompt) est placé dans une zone
        # défilante : sur un petit écran, le bouton d'envoi ne se retrouve plus
        # caché en dehors de la fenêtre — on peut toujours descendre jusqu'à lui.
        _scroller = Gtk.ScrolledWindow()
        _scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        _scroller.set_vexpand(True)
        _scroller.set_hexpand(True)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        content.set_spacing(10)
        set_margins(content, 16)
        _scroller.set_child(content)
        outer_content.append(_scroller)
        
        # --- Header avec Switch Auto-Apply ---
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        lbl_type = Gtk.Label(label=tf("ai_engine.py:1386:37", block['type'].upper()), css_classes=["badge-function"], margin_end=10)
        header.append(lbl_type)
        
        spacer = Gtk.Box(hexpand=True)
        header.append(spacer)
        
        self.switch_auto_apply = Gtk.Switch()
        self.switch_auto_apply.set_tooltip_text(t("ai_engine.py:1392:49"))
        lbl_auto = Gtk.Label(label=t("ai_engine.py:1393:36"), css_classes=["dim-label"])
        
        auto_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        auto_box.append(lbl_auto)
        auto_box.append(self.switch_auto_apply)
        header.append(auto_box)

        # Switch Mode Fichier Entier
        self.switch_whole_file = Gtk.Switch()
        self.switch_whole_file.set_tooltip_text(
            t("ai_engine/explain_dialogs.py:87:12")
        )
        lbl_whole = Gtk.Label(label=t("ai_engine.py:1406:37"), css_classes=["dim-label"])
        whole_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        whole_box.append(lbl_whole)
        whole_box.append(self.switch_whole_file)
        header.append(whole_box)
        
        content.append(header)
        content.append(Gtk.Separator())
        
        # ── 3 onglets : Code actuel | Proposition IA | Interface IA ──
        notebook = Gtk.Notebook()
        notebook.set_vexpand(True)
        notebook.set_hexpand(True)
        notebook.set_tab_pos(Gtk.PositionType.TOP)
        content.append(notebook)

        # Onglet 1 : Code actuel
        box_orig = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(box_orig, 8)
        scroll_orig = Gtk.ScrolledWindow()
        scroll_orig.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll_orig.set_vexpand(True)
        self.view_orig = GtkSource.View()
        self.view_orig.set_editable(False)
        self.view_orig.set_monospace(True)
        self.view_orig.set_show_line_numbers(True)
        self.view_orig.set_highlight_current_line(True)
        buf_orig = GtkSource.Buffer()
        lang_mgr = GtkSource.LanguageManager.get_default()
        lang_orig = lang_mgr.get_language(self._get_lang(block['type']))
        if lang_orig: buf_orig.set_language(lang_orig)
        apply_dark_source_scheme(buf_orig)
        buf_orig.set_text(block['code'])
        self.view_orig.set_buffer(buf_orig)
        scroll_orig.set_child(self.view_orig)
        box_orig.append(scroll_orig)
        notebook.append_page(box_orig, tab_label_box("document-open-symbolic", t("ai_engine.py:1425:41")))

        # Onglet 2 : Proposition IA
        box_new = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box_new, 8)
        scroll_new = Gtk.ScrolledWindow()
        scroll_new.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll_new.set_vexpand(True)
        self.view_new = GtkSource.View()
        self.view_new.set_editable(False)
        self.view_new.set_monospace(True)
        self.view_new.set_show_line_numbers(True)
        self.view_new.set_highlight_current_line(True)
        buf_new = GtkSource.Buffer()
        lang_new = lang_mgr.get_language(self._get_lang(self.block['type']))
        if lang_new: buf_new.set_language(lang_new)
        apply_dark_source_scheme(buf_new)
        buf_new.set_text(t("ai_engine.py:1464:26"))
        self.view_new.set_buffer(buf_new)
        scroll_new.set_child(self.view_new)
        box_new.append(scroll_new)
        bottom_action_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, halign=Gtk.Align.END)
        btn_reject = Gtk.Button(icon_name="window-close-symbolic")
        btn_reject.set_tooltip_text(t("ai_engine.py:1470:39"))
        btn_reject.connect("clicked", lambda *_: self.destroy())
        btn_accept = Gtk.Button( css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_accept.set_tooltip_text(t("ai_engine.py:1473:39"))
        btn_accept.connect("clicked", self._on_accept)
        bottom_action_box.append(btn_reject)
        bottom_action_box.append(btn_accept)
        box_new.append(bottom_action_box)
        notebook.append_page(box_new, tab_label_box("applications-development-symbolic", t("ai_engine.py:1448:40")))

        # Onglet 3 : Interface IA (chat)
        box_chat = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.chat = _ChatView(placeholder=t("ai_engine/explain_dialogs.py:r:155:42"), on_send=self._on_generate)
        self.chat.set_vexpand(True)
        self.chat.set_deeper(
            lambda: [(f"Bloc {block['name']} ({block['type']})", block['code'])]
            + ([("Fichier entier", whole_file_content)] if whole_file_content else []),
            self._on_deeper_back, ai_engine)
        box_chat.append(self.chat)
        notebook.append_page(box_chat, tab_label_box("user-available-symbolic", "Interface IA"))
        notebook.set_current_page(2)  # ouvrir sur l'interface IA par défaut
        # Basculer sur Proposition IA dès qu'une réponse arrive
        self._ai_notebook = notebook
        self.chat.add_message(t("ai_engine/explain_dialogs.py:g:166:30"), sender="ai", label=t("ai_engine.py:1496:111"))

    def _on_deeper_back(self, code: str):
        """Texte ramené depuis Deeper (IA web) : même chemin qu'une réponse de l'IA locale."""
        self._ai_notebook.set_current_page(1)
        if self.switch_whole_file.get_active() and self.whole_file_content:
            self._update_ui_whole_file(code)
        else:
            self._update_ui_with_result(code)

    def _on_generate(self, intent: str):
        intent = intent.strip()

        if len(intent.split()) > 150:
            self.ai_engine.log(t("ai_engine/explain_dialogs.py:r:180:31"))
            self.chat.add_message(t("ai_engine/explain_dialogs.py:g:181:34"), sender="ai", label=t("ai_engine.py:1503:92"))
            return
        if not intent:
            self.ai_engine.log(t("ai_engine/explain_dialogs.py:r:184:31"))
            self.chat.add_message(t("ai_engine/explain_dialogs.py:g:185:34"), sender="ai", label=t("ai_engine.py:1507:94"))
            return

        self.context_deps = ""
        self.chat.add_message(intent, sender="user")
        self.chat.set_busy(True)

        if self.switch_whole_file.get_active() and self.whole_file_content:
            # Mode Fichier Entier : on envoie tout le fichier à l'IA
            threading.Thread(target=self._thread_generate_whole_file, args=(intent,), daemon=True).start()
        else:
            threading.Thread(target=self._thread_generate, args=(self.block['type'], intent), daemon=True).start()
        # Basculer sur l'onglet Proposition IA pendant la génération
        if hasattr(self, '_ai_notebook'):
            self._ai_notebook.set_current_page(1)

    def _thread_generate(self, btype, intent):
        # 1. Vérifier le cache spécifique aux blocs de code (clé qualifiée par
        # type de bloc : sinon une même formulation sur deux blocs de types
        # différents renverrait le même contenu en cache).
        cache_key = f"[{btype}] {intent}"
        cached = get_cached_block(cache_key)
        
        if cached:
            result = cached["content"]
            GLib.idle_add(lambda: self.ai_engine.log(t("ai_engine/explain_dialogs.py:r:210:53")))
            GLib.idle_add(lambda: (self.chat.add_message(t("ai_engine/explain_dialogs.py:g:211:57"), sender="ai", label=t("ai_engine.py:1530:122")), False)[1])
        else:
            # 2. Appel IA
            result = self.ai_engine.process_modification(btype, self.block['code'], intent, self.context_deps, mode="contextual_modify")
            
            if result:
                save_block_to_cache(cache_key, result, block_type=btype)
                GLib.idle_add(lambda: self.ai_engine.log(t("ai_engine/explain_dialogs.py:r:218:57")))

        GLib.idle_add(self._update_ui_with_result, result, cache_key)

    def _thread_generate_whole_file(self, intent: str):
        """Mode Fichier Entier : envoie le fichier complet, reçoit le fichier complet."""
        cfg = self.ai_engine.get_config()
        block_name = self.block.get("name", "")
        block_code = self.block.get("code", "")

        system_prompt = (
            "Tu es un expert en modification de code. "
            "Tu reçois un fichier entier et une instruction. "
            "Tu retournes UNIQUEMENT le fichier entier modifié dans un seul bloc de code entre ``` et ```. "
            "Pas de texte avant ni après. Pas d'explication. Fichier complet uniquement."
        )
        user_message = (
            f"FICHIER ENTIER :\n```\n{self.whole_file_content}\n```\n\n"
            f"BLOC CIBLÉ : `{block_name}`\n"
            f"```\n{block_code}\n```\n\n"
            f"INSTRUCTION : {intent}"
        )

        payload = {
            "model": "qwen2.5-coder",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": 0.2,
            "repeat_penalty": 1.15,
            "frequency_penalty": 0.3,
            "presence_penalty": 0.2,
            "top_p": 0.9,
            "max_tokens": 8192,
            "stream": False,
        }
        try:
            GLib.idle_add(self.ai_engine.log, t("ai_engine/explain_dialogs.py:r:256:46"))
            resp = _moteur_inference_appel(cfg, payload)
            if resp.status_code == 200:
                raw = resp.json()["choices"][0]["message"]["content"]
                raw = self.ai_engine._collapse_repetitions(raw)
                # Extrait le code du bloc ```
                ext = ""
                if hasattr(self, 'project_root') and self.project_root:
                    pass  # extension déjà connue via block type
                code = self.ai_engine._clean_code_output(raw, ext)
                if code.startswith("FORMAT NON AUTORISÉ"):
                    code = raw.strip()
                GLib.idle_add(self._update_ui_whole_file, code)
            else:
                GLib.idle_add(self.ai_engine.log, tf("ai_engine/explain_dialogs.py:r:270:50", resp.status_code))
                GLib.idle_add(self.chat.add_message, tf("ai_engine/explain_dialogs.py:r:271:53", resp.status_code), "ai", "✨ Modificateur")
                GLib.idle_add(self.chat.set_busy, False)
        except Exception as e:
            GLib.idle_add(self.ai_engine.log, f"❌ Exception : {e}")
            GLib.idle_add(self.chat.add_message, f"❌ Exception : {e}", "ai", "✨ Modificateur")
            GLib.idle_add(self.chat.set_busy, False)

    def _update_ui_whole_file(self, full_code: str):
        self.chat.set_busy(False)
        self.modified_code = full_code
        lines = full_code.count('\n') + 1
        self.view_new.get_buffer().set_text(full_code)
        self.chat.add_message(
            tf("ai_engine/explain_dialogs.py:g:284:12", lines),
            sender="ai", label=t("ai_engine.py:1604:32"),
        )
        self.ai_engine.log(tf("ai_engine/explain_dialogs.py:r:287:27", lines))
        if self.switch_auto_apply.get_active():
            self._on_accept(None)

    def _update_ui_with_result(self, result, cache_key: str = ""):
        self.chat.set_busy(False)

        if result:
            self.modified_code = result
            self.view_new.get_buffer().set_text(result)
            self.ai_engine.log(t("ai_engine/explain_dialogs.py:r:297:31"))
            # Bulle "principale" du résultat : c'est sur celle-ci qu'on
            # veut un bouton Valider, car c'est la VRAIE réponse de l'IA
            # (les autres bulles de ce flux sont des acquittements :
            # "veuillez décrire…", "récupéré du cache…", "échec…").
            # `cache_key` est passé par _thread_generate et correspond
            # exactement à la clé utilisée pour save_block_to_cache —
            # donc mark_cache_validated touchera la bonne ligne.
            self.chat.add_message(
                t("ai_engine/explain_dialogs.py:g:306:16"),
                sender="ai", label=t("ai_engine.py:1626:36"),
                intent_key=cache_key, cache_type="block",
            )
            
            # Auto-Apply si activé
            if self.switch_auto_apply.get_active():
                self._on_accept(None)
        else:
            self.ai_engine.log(t("ai_engine/explain_dialogs.py:r:315:31"))
            self.chat.add_message(t("ai_engine/explain_dialogs.py:g:316:34"), sender="ai", label=t("ai_engine.py:1635:101"))
            self.view_new.get_buffer().set_text(t("ai_engine.py:1636:49"))

    def _on_accept(self, *_):
        if not self.modified_code:
            return
        if self.switch_whole_file.get_active() and self.on_confirm_whole_cb:
            self.on_confirm_whole_cb(self.block, self.modified_code)
        else:
            self.on_confirm_cb(self.block, self.modified_code)
        self.destroy()

    def _get_lang(self, btype):
        mapping = {
            "function": "python", "class": "python", "django_model": "python",
            "django_view": "python", "django_form": "python", "django_settings": "python",
            "django_url": "python", "template": "jinja", "javascript": "js",
            "c_block": "c", "shell": "bash", "css": "css"
        }
        return mapping.get(btype, "python")


# --- NOUVEAU : Dialogue "Expliquer" — comprendre un bloc sans le modifier ---
class LineRangeBar(Gtk.Box):
    """Plage de lignes (de/à) sur une GtkSource.View — partagée par 💡 Expliquer,
    l'Analyseur de logs et l'Explorateur système : les lignes choisies sont
    surlignées et reprises telles quelles (copier-coller automatique) pour
    l'envoi à l'IA ; 0/0 = tout le contenu."""
    def __init__(self, view, on_send=None):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.view = view
        self.sp = [Gtk.SpinButton.new_with_range(0, 10_000_000, 1) for _ in range(2)]
        for w in (Gtk.Label(label=t("ai_engine/explain_dialogs.py:354:35")), self.sp[0], Gtk.Label(label=t("ai_engine/explain_dialogs.py:354:95")), self.sp[1],
                  Gtk.Label(label=t("ai_engine/explain_dialogs.py:355:35"), css_classes=["dim-label"])):
            self.append(w)
        for sp in self.sp:
            sp.connect("value-changed", self._select)
        if on_send:
            btn = Gtk.Button( icon_name="help-about-symbolic")
            btn.set_tooltip_text(t("ai_engine/explain_dialogs.py:361:34"))
            btn.connect("clicked", lambda *_: on_send())
            self.append(btn)

    def _span(self):
        buf = self.view.get_buffer()
        a, b = (int(sp.get_value()) for sp in self.sp)
        if not (a or b):
            return buf, None, None
        n = buf.get_line_count(); a = min(max(a, 1), n); b = min(max(b or n, a), n)
        end = buf.get_iter_at_line(b - 1)[1]; end.forward_to_line_end()
        return buf, buf.get_iter_at_line(a - 1)[1], end

    def _select(self, *_):
        buf, s, e = self._span()
        if s:
            buf.select_range(s, e); self.view.scroll_to_iter(s, 0.1, False, 0, 0)

    def text(self) -> str:
        buf, s, e = self._span()
        return buf.get_text(*((s, e) if s else (buf.get_start_iter(), buf.get_end_iter())), True)

    def label(self) -> str:
        a, b = (int(sp.get_value()) for sp in self.sp)
        return f" (lignes {a or 1}–{b or '…'})" if (a or b) else ""


class AIExplainPane(Gtk.Box):
    """Corps du bouton 💡 « Expliquer » (Code + plage de lignes | Explication IA) :
    partagé par AIExplainDialog (fenêtre) et l'onglet IA de l'Explorateur système."""
    def __init__(self, block, ai_engine, initial_question: str = "", auto: bool = True):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.set_vexpand(True)
        self.ai_engine = ai_engine
        self._initial_question = initial_question
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.lbl_type = Gtk.Label(label="", css_classes=["badge-function"], margin_end=10)
        header.append(self.lbl_type)
        lbl_info = Gtk.Label(label=t("ai_engine.py:1712:36"), css_classes=["dim-label"])
        header.append(lbl_info)
        self.append(header)
        self.append(Gtk.Separator())

        # 2 onglets : Code (lecture seule) | Explication IA
        notebook = Gtk.Notebook()
        notebook.set_vexpand(True)
        notebook.set_hexpand(True)
        notebook.set_tab_pos(Gtk.PositionType.TOP)
        self._explain_notebook = notebook

        box_code = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box_code.append(Gtk.Label(label=t("ai_engine.py:1727:41"), xalign=0, css_classes=["dim-label"]))
        scroll_code = Gtk.ScrolledWindow()
        scroll_code.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll_code.set_vexpand(True)
        self.view_code = GtkSource.View()
        self.view_code.set_editable(False)
        self.view_code.set_monospace(True)
        self.view_code.set_show_line_numbers(True)
        self.view_code.set_highlight_current_line(True)
        buf_code = GtkSource.Buffer()
        apply_dark_source_scheme(buf_code)
        self.view_code.set_buffer(buf_code)
        scroll_code.set_child(self.view_code)
        box_code.append(scroll_code)
        # Plage de lignes (partagée) : n'envoie à l'IA que les lignes choisies
        self.rng = LineRangeBar(self.view_code, on_send=lambda: (self._explain_notebook.set_current_page(1), self._on_send("")))
        box_code.append(self.rng)

        # Fil de conversation : l'explication générale arrive automatiquement
        # à l'ouverture ; l'utilisateur peut ensuite poser une question
        # précise sur ce même code (toujours en mode "explique", jamais
        # "modifie") pour approfondir un point.
        self.chat = _ChatView(placeholder=t("ai_engine/explain_dialogs.py:r:428:42"), on_send=self._on_send)
        self.chat.set_vexpand(True)
        self.chat.set_deeper(lambda: [(f"{self.block['name']} ({self.block['type']})", self.block['code'])] if self.block.get('code') else [],
                             lambda text: self.chat.add_message(text, sender="ai", label=t("ai_engine/explain_dialogs.py:437:90")))

        notebook.append_page(box_code, tab_label_box("document-open-symbolic", "Code"))
        box_chat_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box_chat_wrap.append(self.chat)
        notebook.append_page(box_chat_wrap, tab_label_box("help-about-symbolic", "Explication IA"))
        notebook.set_current_page(1)
        self.append(notebook)

        # Déclenche l'explication automatiquement à l'ouverture — pas besoin
        # de taper quoi que ce soit pour la toute première demande. Question
        # personnalisée si fournie (initial_question), sinon l'explication
        # générale par défaut.
        self.set_block(block or {"name": "", "type": "other", "code": ""})
        if auto and self._initial_question:  # lancement automatique seulement pour une question précise fournie (ex. Documenter) ; sinon l'utilisateur écrit d'abord son prompt
            GLib.idle_add(self._on_send, self._initial_question)

    def set_block(self, block):
        """Charge un nouvel élément à expliquer (onglet IA de l'Explorateur système)."""
        self.block = block
        self.lbl_type.set_label(block['type'].upper())
        buf = self.view_code.get_buffer()
        lang = GtkSource.LanguageManager.get_default().get_language(block.get('lang') or self._get_lang(block['type']))
        if lang: buf.set_language(lang)
        buf.set_text(block['code'])

    def _get_lang(self, btype):
        mapping = {
            "function": "python", "class": "python", "django_model": "python",
            "django_view": "python", "django_form": "python", "django_settings": "python",
            "django_url": "python", "template": "jinja", "javascript": "js",
            "c_block": "c", "shell": "bash", "css": "css"
        }
        return mapping.get(btype, "python")

    def _on_send(self, question):
        question = (question or "").strip()
        code, rng = self.rng.text(), self.rng.label()
        if question or rng:
            self.chat.add_message((question or t("ai_engine/explain_dialogs.py:g:470:47")) + rng, sender="user")
        self.chat.set_busy(True)
        intent = (
            f"Question spécifique : {question}" if question
            else "Explique de façon générale ce que fait ce bloc, étape par étape si utile."
        )
        self.ai_engine.log(t("ai_engine/explain_dialogs.py:v:476:27"))
        threading.Thread(target=self._thread_explain, args=(intent + (f" Fichier : {self.block['path']}." if self.block.get('path') else "") + rng, code), daemon=True).start()
        return False  # utile quand appelé via GLib.idle_add : ne pas répéter

    def _thread_explain(self, intent: str, code: str):
        btype = self.block['type']
        cache_key = f"[explain:{btype}] {code[:200]}|{intent}"
        cached = get_cached_process(cache_key)
        if cached:
            result = cached["json_content"]
            GLib.idle_add(lambda: self.ai_engine.log(t("ai_engine/explain_dialogs.py:r:486:53")))
        else:
            result = self.ai_engine.process_modification(btype, code, intent, mode="explain")
            if result:
                save_process_to_cache(cache_key, result, role_type="explain")
                GLib.idle_add(lambda: self.ai_engine.log(t("ai_engine/explain_dialogs.py:r:491:57")))

        if result:
            GLib.idle_add(lambda: (self.chat.add_message(result, sender="ai", label=t("ai_engine.py:1803:85"),
                                                          intent_key=cache_key, cache_type="process"), False)[1])
            GLib.idle_add(lambda: self.ai_engine.log(t("ai_engine/explain_dialogs.py:r:496:53")))
        else:
            GLib.idle_add(lambda: (self.chat.add_message(t("ai_engine/explain_dialogs.py:g:498:57"), sender="ai", label=t("ai_engine.py:1807:109")), False)[1])
            GLib.idle_add(lambda: self.ai_engine.log(t("ai_engine/explain_dialogs.py:r:499:53")))
        GLib.idle_add(lambda: self.chat.set_busy(False))


class AIExplainDialog(Gtk.Window):
    """Bouton 💡 "Expliquer" : même famille de fenêtre que AIModificationDialog,
    mais l'IA ne génère et ne modifie AUCUN code — elle traduit uniquement le
    bloc affiché en langage courant, sans inventer, extrapoler ni recommander
    quoi que ce soit, pour que l'utilisateur comprenne ce que fait le bloc
    avant de décider comment le modifier lui-même."""
    def __init__(self, parent, block, ai_engine, initial_question: str = ""):
        super().__init__()
        # initial_question : question précise à poser dès l'ouverture au lieu
        # de la question générique par défaut (§ bouton Documenter des membres
        # de module externe — external_module_inspector.py — qui veut d'emblée
        # « que fait cette fonction, comment l'utiliser, chacun de ses
        # paramètres » plutôt que l'explication générique de _on_send("")).
        self._initial_question = initial_question
        self.set_title(tf("ai_engine.py:1684:25", block['name']))
        self.set_transient_for(parent)
        self.set_default_size(1000, 750)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        self.block = block
        self.ai_engine = ai_engine

        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_vexpand(True)
        _root_box.append(content)
        content.set_spacing(10)
        set_margins(content, 14)

        self.pane = AIExplainPane(block, ai_engine, initial_question)
        content.append(self.pane)
