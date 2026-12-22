"""assist_dialogs — analyse de logs, générateur de commandes, processus métier.

Extrait de `ai_engine.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import re, threading, subprocess, os, traceback
from ..ui_icons import tab_label_box
import gi
from .. import authors
from ..i18n import t
from ..i18n import tf, t_prompt
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gdk, GtkSource
from ..config import (
    set_margins, apply_dark_source_scheme, enable_window_controls, bind_window_close_controls,
    _install_failsafe_close_bar,
)
from ..database import (
    get_cached_command, save_command_to_cache, get_cached_process, save_process_to_cache,
    get_all_prompts, save_prompt, nom_affiche, prompt_systeme,
)

from .chat_view import _ChatView
from .explain_dialogs import LineRangeBar


class LogAnalyzerDialog(Gtk.Window):
    def __init__(self, parent, ai_engine, log_callback, initial_logs: str = ""):
        super().__init__()
        self.set_title(t("ai_engine.py:2080:24"))
        self.set_transient_for(parent)
        self.set_default_size(760, 700)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        self.ai_engine = ai_engine
        self.log_callback = log_callback

        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_vexpand(True)
        _root_box.append(content)
        content.set_spacing(10)
        set_margins(content, 14)

        # 2 onglets : Logs | Analyse IA
        notebook = Gtk.Notebook()
        notebook.set_vexpand(True)
        notebook.set_hexpand(True)
        notebook.set_tab_pos(Gtk.PositionType.TOP)
        self._log_notebook = notebook

        box_logs = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box_logs.append(Gtk.Label(label=t("ai_engine.py:2111:41"), xalign=0, css_classes=["dim-label"]))
        scroll_logs = Gtk.ScrolledWindow()
        scroll_logs.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll_logs.set_vexpand(True)
        self.txt_logs = GtkSource.View()
        self.txt_logs.set_wrap_mode(Gtk.WrapMode.WORD)
        self.txt_logs.set_show_line_numbers(True)
        self.txt_logs.set_monospace(True)
        lang_mgr = GtkSource.LanguageManager.get_default()
        lang_txt = lang_mgr.get_language("txt")
        if lang_txt: self.txt_logs.get_buffer().set_language(lang_txt)
        apply_dark_source_scheme(self.txt_logs.get_buffer())
        scroll_logs.set_child(self.txt_logs)
        box_logs.append(scroll_logs)
        # Plage de lignes (partagée avec 💡 Expliquer) : n'envoie que les lignes choisies
        self.rng = LineRangeBar(self.txt_logs, on_send=lambda: (self._log_notebook.set_current_page(1), self._on_send("")))
        box_logs.append(self.rng)

        # Fil de conversation : la question posée devient un message "utilisateur",
        # la réponse de l'IA un message "assistant" — les analyses s'accumulent
        # au lieu d'écraser le résultat précédent.
        self.chat = _ChatView(placeholder=t("ai_engine/assist_dialogs.py:r:78:42"), on_send=self._on_send)
        self.chat.set_vexpand(True)
        self.chat.set_deeper(lambda: [("Logs" + self.rng.label(), self.rng.text())] if self.rng.text().strip() else [],
                             lambda text: self.chat.add_message(text, sender="ai", label=t("ai_engine/assist_dialogs.py:85:90")))

        notebook.append_page(box_logs, tab_label_box("view-list-symbolic", "Logs"))
        box_chat_log = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box_chat_log.append(self.chat)
        notebook.append_page(box_chat_log, tab_label_box("system-run-symbolic", t("ai_engine/assist_dialogs.py:r:86:80")))
        notebook.set_current_page(0)
        content.append(notebook)

        # Préremplissage : quand le dialogue est ouvert depuis le bouton
        # "📤 Ouvrir dans l'Analyseur" du Terminal Log, le contenu du terminal
        # est déjà là — plus besoin de copier/coller à la main. Le message
        # d'accueil s'adapte en conséquence.
        if initial_logs:
            self.txt_logs.get_buffer().set_text(initial_logs)
            welcome = t("ai_engine/assist_dialogs.py:100:23")
        else:
            welcome = t("ai_engine/assist_dialogs.py:102:23")

        self.chat.add_message(welcome, sender="ai", label=t("ai_engine.py:2143:32"))

    def _on_send(self, question: str):
        logs = self.rng.text().strip()
        if not logs:
            self.log_callback(t("ai_engine/assist_dialogs.py:r:105:30"))
            self.chat.add_message(t("ai_engine/assist_dialogs.py:g:105:34"), sender="ai", label=t("ai_engine.py:2150:101"))
            return

        self.chat.add_message((question if question else t("ai_engine/assist_dialogs.py:g:108:57")) + self.rng.label(), sender="user")
        self.chat.set_busy(True)
        if question:
            intent = f"Question spécifique sur ces logs: {question}"
        else:
            intent = "Analyse générale: explique les erreurs et propose une solution."
        intent += self.rng.label()
        self.log_callback(t("ai_engine/assist_dialogs.py:r:116:26"))
        rl = self.rng.label()  # la plage fait partie de la clé de cache

        def _thread():
            try:
                # Clé de cache qualifiée par les 200 premiers caractères des
                # logs : on ne veut pas hasher 10k de lignes de stacktrace, et
                # 200 chars suffisent largement à discriminer deux contextes
                # différents (le 1er frame d'erreur est presque toujours dedans).
                # Si l'utilisateur colle les mêmes logs + la même question,
                # on sert la réponse précédente — c'est exactement le but.
                cache_key = f"[log_analysis] {logs[:200]}|{question}{rl}"
                cached = get_cached_process(cache_key)
                if cached:
                    result = cached["json_content"]
                    GLib.idle_add(lambda: self.log_callback(t("ai_engine/assist_dialogs.py:r:131:60")))
                else:
                    result = self.ai_engine.process_modification("log_analysis", logs, intent, mode="log_analysis")
                    if result:
                        save_process_to_cache(cache_key, result, role_type="log_analysis")
                        GLib.idle_add(lambda: self.log_callback(t("ai_engine/assist_dialogs.py:r:136:64")))
                if result:
                    # Plus de filtre JSON : on affiche tel quel tout ce que l'IA a répondu.
                    GLib.idle_add(lambda: (self.chat.add_message(result, sender="ai", label=t("ai_engine.py:2177:89"),
                                                                  intent_key=cache_key, cache_type="process"), False)[1])
                    GLib.idle_add(lambda: self.log_callback(t("ai_engine/assist_dialogs.py:r:141:60")))
                else:
                    GLib.idle_add(lambda: (self.chat.add_message(t("ai_engine/assist_dialogs.py:g:142:65"), sender="ai", label=t("ai_engine.py:2181:109")), False)[1])
                    GLib.idle_add(lambda: self.log_callback(t("ai_engine/assist_dialogs.py:r:144:60")))
            except Exception as e:
                error_msg = tf("ai_engine/assist_dialogs.py:r:146:28", e)
                traceback.print_exc()
                GLib.idle_add(lambda: (self.chat.add_message(error_msg, sender="ai", label=t("ai_engine.py:2181:109")), False)[1])
                GLib.idle_add(lambda: self.log_callback(error_msg))
            finally:
                GLib.idle_add(lambda: self.chat.set_busy(False))

        threading.Thread(target=_thread, daemon=True).start()


class AICmdGeneratorDialog(Gtk.Window):
    def __init__(self, parent, terminal_panel):
        super().__init__()
        self.set_title(t("ai_engine.py:2190:24"))
        self.set_transient_for(parent)
        self.set_default_size(600, 450)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        self.terminal_panel = terminal_panel
        self.generated_cmd = ""
        self.is_process_mode = False
        # --- BUG #2 : protection contre les générations en double ---
        # Si l'utilisateur tape une commande, valide, et tape une autre
        # commande avant que la 1ère n'ait fini de répondre, deux _thread
        # tournent en parallèle. Quand les deux finissent, on a 2 fois
        # la même réponse dans le chat (parfois c'est la même string
        # par cache, parfois c'est 2 générations distinctes mais très
        # ressemblantes). Ce flag garantit qu'un seul _thread de
        # génération est actif à la fois. Le bouton Envoyer est aussi
        # désactivé via set_busy() de la _ChatView, mais on a un 2e
        # filet de sécurité ici au cas où le timing est bizarre (double
        # signal Entrée, etc.).
        self._generating = False
        
        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_vexpand(True)
        _root_box.append(content)
        content.set_spacing(12)
        set_margins(content, 16)
        
        # --- Header avec Switch Auto-Run ---
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        header_box.append(Gtk.Label(label=t("ai_engine.py:2227:43"), xalign=0, css_classes=["heading"]))
        
        spacer = Gtk.Box(hexpand=True)
        header_box.append(spacer)
        
        self.switch_auto_run = Gtk.Switch()
        self.switch_auto_run.set_tooltip_text(t("ai_engine.py:2233:47"))
        lbl_auto = Gtk.Label(label=t("ai_engine.py:2234:36"), css_classes=["dim-label"])
        
        auto_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        auto_box.append(lbl_auto)
        auto_box.append(self.switch_auto_run)
        header_box.append(auto_box)

        # Exécution en série : les étapes s'exécutent l'une après l'autre en
        # ATTENDANT réellement la fin de chaque commande (contrairement à
        # l'ancien comportement fire-and-forget, où toutes les étapes étaient
        # lancées quasi en parallèle). Actif par défaut dès qu'un "processus"
        # (plusieurs étapes) est détecté — voir _on_translate.
        self.switch_serial = Gtk.Switch()
        self.switch_serial.set_tooltip_text(
            t("ai_engine/assist_dialogs.py:224:12")
        )
        lbl_serial = Gtk.Label(label=t("ai_engine.py:2251:38"), css_classes=["dim-label"])
        serial_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        serial_box.append(lbl_serial)
        serial_box.append(self.switch_serial)
        header_box.append(serial_box)
        
        content.append(header_box)
        
        # Fil de conversation IA : même composant que partout ailleurs.
        self.chat = _ChatView(
            placeholder=t("ai_engine/assist_dialogs.py:r:227:24"),
            on_send=self._on_translate,
        )
        self.chat.set_vexpand(True)
        content.append(self.chat)
        def _deeper_ctx():
            r = self.terminal_panel.get_project_root()
            return [(t("ui3.dos"), str(r))] if r else []
        self.chat.set_deeper(_deeper_ctx, self._on_deeper_back, self.terminal_panel.ai_engine)
        self.chat.add_message(t("ai_engine/assist_dialogs.py:g:235:30"), sender="ai", label=t("ai_engine.py:2266:93"))
        
        # --- Actions ---
        action_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, halign=Gtk.Align.END, margin_top=12)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("ai_engine.py:2270:39"))
        btn_cancel.connect("clicked", lambda *_: self.destroy())
        
        self.btn_exec = Gtk.Button(icon_name="media-playback-start-symbolic", tooltip_text=t("ai_engine.py:2273:42"))
        self.btn_exec.add_css_class("ctrl-btn-start")
        self.btn_exec.set_sensitive(False)
        self.btn_exec.connect("clicked", self._on_execute)
        
        action_box.append(btn_cancel)
        action_box.append(self.btn_exec)
        content.append(action_box)

    def _on_deeper_back(self, cmd: str):
        """Commande ramenée depuis Deeper : même affichage et même exécution qu'une commande générée par l'IA locale."""
        cmd = cmd.strip()
        self.is_process_mode = bool(re.search(r"&&|;|\n", cmd))
        self.generated_cmd = cmd
        self.chat.add_message(f"$ {cmd}", sender="ai", label=t("ai_engine/assist_dialogs.py:268:62"))
        self.btn_exec.set_sensitive(True)

    def _on_translate(self, intent: str):
        intent = intent.strip()
        if not intent:
            self.terminal_panel._log(t("ai_engine/assist_dialogs.py:r:264:37"))
            self.chat.add_message(t("ai_engine/assist_dialogs.py:g:264:34"), sender="ai", label=t("ai_engine.py:2286:89"))
            return

        # --- BUG #2 (suite) : si une génération est déjà en cours, on
        # ignore cette demande. Ça arrive quand l'utilisateur double-
        # clique sur Envoyer ou appuie 2x vite sur Entrée. Sans ce
        # garde, on lançait 2 threads en parallèle → 2 réponses
        # affichées, parfois identiques (cache) parfois différentes.
        if self._generating:
            self.terminal_panel._log(t("ai_engine/assist_dialogs.py:r:274:37"))
            return
        self._generating = True

        self.chat.add_message(intent, sender="user")
        self.chat.set_busy(True)
        self.btn_exec.set_sensitive(False)
        
        # Détection simple de mode "Processus" (si l'utilisateur utilise des mots clés comme "liste", "puis", "et ensuite")
        process_keywords = ["liste", "processus", "étapes", "puis", "ensuite", "et"]
        self.is_process_mode = any(kw in intent.lower() for kw in process_keywords)
        # Une suite d'étapes profite presque toujours de l'exécution en
        # série (ordre garanti, cd qui persiste, arrêt propre sur échec) :
        # activée par défaut dans ce cas, sans écraser un choix déjà fait
        # manuellement par l'utilisateur sur une génération précédente.
        if self.is_process_mode and not self.switch_serial.get_active():
            self.switch_serial.set_active(True)

        def _thread():
            # 1. Vérifier le cache
            cached = get_cached_command(intent)
            
            if cached:
                cmd = cached["command"]
                source = "Cache DB ✅"
                GLib.idle_add(lambda: self.terminal_panel._log(tf("ai_engine/assist_dialogs.py:r:299:63", source)))
            else:
                # 2. Si pas dans le cache, appeler l'IA
                mode = "terminal_gen"
                # Si c'est un processus, on demande à l'IA de retourner une liste séparée par && ou ;
                if self.is_process_mode:
                    prompt_suffix = t_prompt("ai_engine/assist_dialogs.py:prompt:suffixe_processus")
                else:
                    prompt_suffix = ""
                    
                cmd = self.terminal_panel.ai_engine.process_modification(
                    "shell", "", intent + prompt_suffix, mode="terminal_gen"
                )
                
                if cmd:
                    # Sauvegarder dans le cache
                    save_command_to_cache(intent, cmd, self.is_process_mode)
                    source = "IA 🤖"
                    GLib.idle_add(lambda: self.terminal_panel._log(tf("ai_engine/assist_dialogs.py:r:317:67", source)))
                else:
                    GLib.idle_add(lambda: (
                        self.chat.add_message(t("ai_engine/assist_dialogs.py:g:319:46"), sender="ai", label=t("ai_engine.py:2341:95")),
                        self.chat.set_busy(False),
                        False,
                    )[-1])
                    return

            # Affichage du résultat
            display_cmd = cmd.replace("&&", "\n&& ").replace(";", "\n; ") if self.is_process_mode else cmd
            GLib.idle_add(lambda: (
                self.chat.add_message(f"$ {display_cmd}", sender="ai", label=t("ai_engine.py:2350:78"),
                                       intent_key=intent, cache_type="cmd"),
                self.chat.set_busy(False),
                self.btn_exec.set_sensitive(True),
                setattr(self, 'generated_cmd', cmd),
                False,
            )[-1])
            
            # Auto-Run si activé
            if self.switch_auto_run.get_active():
                GLib.idle_add(lambda: self._on_execute(None))

        def _thread_wrapper():
            try:
                _thread()
            finally:
                # Toujours relâcher le flag, même en cas d'exception,
                # sinon l'utilisateur ne peut plus jamais générer.
                self._generating = False

        threading.Thread(target=_thread_wrapper, daemon=True).start()

    def _on_execute(self, *_):
        if hasattr(self, 'generated_cmd') and self.generated_cmd:
            # --- BUG #1 : exécution correcte des suites de commandes ---
            # Avant : on passait tout le `generated_cmd` d'un coup à
            # _run_custom_command_text. Si l'IA renvoyait des commandes
            # sur plusieurs lignes SANS séparateurs `&&` / `;` (elle le
            # fait souvent quand elle formate "joli"), seule la première
            # ligne s'exécutait — le reste était ignoré par le shell.
            #
            # Maintenant : on splitte la commande en étapes en gérant
            # 3 séparateurs possibles (par ordre de robustesse) :
            #   1. `\n`       (l'IA a renvoyé une commande par ligne)
            #   2. `&&`       (succeed chain — stop on fail)
            #   3. `;`        (indépendant)
            raw = self.generated_cmd
            normalized = raw.replace("&&", "\n").replace(";", "\n")
            steps = [s.strip() for s in normalized.split("\n") if s.strip()]

            if self.is_process_mode:
                self.terminal_panel._log(
                    tf("ai_engine/assist_dialogs.py:r:371:20", len(steps))
                )

            if self.switch_serial.get_active() and len(steps) > 1:
                self._run_steps_serial(steps)
            else:
                # Mode historique (fire-and-forget) : conservé pour une
                # commande unique, ou si l'utilisateur désactive la série.
                for i, step in enumerate(steps, 1):
                    if self.is_process_mode:
                        self.terminal_panel._log(f"  [{i}/{len(steps)}] $ {step}")
                    self.terminal_panel._run_custom_command_text(step)
            # On ne ferme pas forcément le dialogue pour voir le résultat

    def _run_steps_serial(self, steps):
        """
        Exécution SÉQUENTIELLE réelle : chaque étape attend la fin de la
        précédente (contrairement à _run_custom_command_text, qui est
        fire-and-forget et lançait toutes les étapes quasi en parallèle).

        - Un `cd <chemin>` isolé est traduit en changement de répertoire de
          travail pour les étapes suivantes (un `cd` lancé dans son propre
          sous-process n'aurait aucun effet une fois ce process terminé).
        - S'arrête à la première étape en échec (code retour ≠ 0), comme
          le ferait un enchaînement `&&` dans un vrai terminal.
        - Tourne dans un thread dédié pour ne pas geler l'interface.
        """
        root = self.terminal_panel.get_project_root()
        cwd = str(root) if root else os.getcwd()

        def _thread():
            total = len(steps)
            for i, step in enumerate(steps, 1):
                cd_match = re.match(r'^cd\s+(.+)$', step.strip())
                if cd_match:
                    target = cd_match.group(1).strip().strip('"\'')
                    new_cwd = target if os.path.isabs(target) else os.path.normpath(os.path.join(cwd, target))
                    if os.path.isdir(new_cwd):
                        cwd = new_cwd
                        GLib.idle_add(self.terminal_panel._log, f"  [{i}/{total}] 📂 cd → {cwd}")
                        continue
                    else:
                        GLib.idle_add(self.terminal_panel._log, tf("ai_engine/assist_dialogs.py:r:413:64", i, total, new_cwd))
                        GLib.idle_add(self.terminal_panel._log, tf("ai_engine/assist_dialogs.py:r:414:64", i, total))
                        return

                GLib.idle_add(self.terminal_panel._log, f"  [{i}/{total}] $ {step}")
                _CMDS_BLOQUEES = ("sudo ", "su ", "rm -rf /", "dd if=", "mkfs")
                if any(step.strip().startswith(c) for c in _CMDS_BLOQUEES):
                    GLib.idle_add(self.terminal_panel._log,
                                  tf("ai_engine/assist_dialogs.py:r:421:34", i, total, step))
                    GLib.idle_add(self.terminal_panel._log, tf("ai_engine/assist_dialogs.py:r:422:60", i, total))
                    return
                try:
                    env = os.environ.copy(); env["PYTHONUNBUFFERED"] = "1"; env["DJANGO_COLORS"] = "nocolor"
                    proc = subprocess.Popen(
                        step, shell=True, cwd=cwd,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        stdin=subprocess.DEVNULL, text=True, bufsize=1, env=env,
                    )
                    for line in iter(proc.stdout.readline, ''):
                        if line:
                            GLib.idle_add(self.terminal_panel._log, line.rstrip())
                    proc.wait()
                except Exception as e:
                    GLib.idle_add(self.terminal_panel._log, tf("ai_engine/assist_dialogs.py:r:436:60", i, total, e))
                    GLib.idle_add(self.terminal_panel._log, tf("ai_engine/assist_dialogs.py:r:437:60", i, total))
                    return

                if proc.returncode != 0:
                    GLib.idle_add(self.terminal_panel._log, tf("ai_engine/assist_dialogs.py:r:441:60", i, total, proc.returncode))
                    GLib.idle_add(self.terminal_panel._log, tf("ai_engine/assist_dialogs.py:r:442:60", i, total))
                    return
                GLib.idle_add(self.terminal_panel._log, tf("ai_engine/assist_dialogs.py:r:444:56", i, total))

            GLib.idle_add(self.terminal_panel._log, tf("ai_engine/assist_dialogs.py:r:446:52", total))

        threading.Thread(target=_thread, daemon=True).start()


# Remplacez entièrement la classe BusinessProcessDialog par :

class BusinessProcessDialog(Gtk.Window):
    def __init__(self, parent, ai_engine, log_callback, config_getter=None):
        super().__init__()
        self.set_title(t("ai_engine.py:2702:24"))
        self.set_transient_for(parent)
        self.set_default_size(920, 720)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        self.ai_engine = ai_engine
        self.log_callback = log_callback
        self.config_getter = config_getter

        # Rôles IA : désormais chargés depuis la base SQLite (table ai_prompts),
        # amorcée automatiquement avec les rôles par défaut au premier lancement.
        # On exclut les rôles internes utilisés par l'éditeur de blocs ("Bloc: …"
        # et "Système: …") : ce sont des rôles techniques par type de bloc, pas des
        # rôles de conversation — les proposer ici ne ferait qu'embrouiller l'usage.
        # self.roles = {nom: contenu} ; self.role_is_default = {nom: bool}
        self.roles = {}
        self.role_is_default = {}
        for p in get_all_prompts():
            if p["name"].startswith("Bloc: ") or p["name"].startswith("Système:"):
                continue
            # Clé = nom AFFICHÉ (traduit pour les rôles livrés) ; un rôle créé par l'utilisateur garde son nom.
            _aff = nom_affiche(p["name"]) if p["is_default"] else p["name"]
            self.roles[_aff] = p["content"]
            self.role_is_default[_aff] = p["is_default"]

        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_vexpand(True)
        _root_box.append(content)
        content.set_spacing(12)
        set_margins(content, 16)

        # --- Header avec Switch Auto-Copy ---
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        header_box.append(Gtk.Label(label=t("ai_engine.py:2741:43"), xalign=0, css_classes=["heading"]))
        
        spacer = Gtk.Box(hexpand=True)
        header_box.append(spacer)
        
        self.switch_auto_copy = Gtk.Switch()
        self.switch_auto_copy.set_tooltip_text(t("ai_engine.py:2747:48"))
        lbl_auto = Gtk.Label(label=t("ai_engine.py:2748:36"), css_classes=["dim-label"])
        
        auto_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        auto_box.append(lbl_auto)
        auto_box.append(self.switch_auto_copy)
        header_box.append(auto_box)
        
        content.append(header_box)

        role_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.combo_role = Gtk.ComboBoxText()
        self.combo_role.set_hexpand(True)
        for role_name in self.roles.keys():
            self.combo_role.append_text(role_name)
        self.combo_role.set_active(0) # Premier rôle (par défaut : Élaborateur) par défaut

        role_box.append(self.combo_role)
        btn_add_role = Gtk.Button(icon_name="list-add-symbolic")
        btn_add_role.set_tooltip_text(t("ai_engine.py:2765:41"))
        btn_add_role.add_css_class("ctrl-btn")
        btn_add_role.connect("clicked", self._open_add_role_dialog)
        role_box.append(btn_add_role)
        content.append(role_box)
        content.append(Gtk.Separator(margin_top=8, margin_bottom=8))

        # Le formulaire figé (zone de saisie + zone de résultat qui s'écrase à
        # chaque génération) devient un vrai fil de conversation façon chatbot :
        # chaque demande et chaque réponse s'empilent, comme dans le Terminal.
        self.chat = _ChatView(placeholder=t("ai_engine/assist_dialogs.py:r:528:42"), on_send=self._on_generate)
        self.chat.set_vexpand(True)
        self.chat.set_deeper(lambda: [(tf("ai_engine/assist_dialogs.py:role:titre", self.combo_role.get_active_text()), self.roles.get(self.combo_role.get_active_text(), ""))],
                             self._on_deeper_back)
        content.append(self.chat)

        self.last_result = None
        content.append(Gtk.Separator(margin_top=4, margin_bottom=4))
        action_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, halign=Gtk.Align.END)
        btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy.set_tooltip_text(t("ai_engine.py:2782:37"))
        btn_copy.connect("clicked", self._copy_result)
        action_box.append(btn_copy)
        content.append(action_box)

        active_role = self.combo_role.get_active_text()
        self.chat.add_message(tf("ai_engine/assist_dialogs.py:g:543:30", active_role), sender="ai", label=t("ai_engine.py:2788:117"))

    def _open_add_role_dialog(self, *_):
        title = t("ai_engine.py:2791:35")
        dialog = Gtk.Dialog(title=title, transient_for=self, default_width=500, default_height=350)
        dialog.add_css_class("rounded-dialog")
        enable_window_controls(dialog, title)
        content = dialog.get_content_area()
        content.set_spacing(10)
        set_margins(content, 16)
        
        content.append(Gtk.Label(label=t("ai_engine.py:2797:40"), xalign=0))
        entry_name = Gtk.Entry()
        entry_name.set_placeholder_text(t("ai_engine.py:2799:41"))
        content.append(entry_name)
        
        content.append(Gtk.Label(label=t("ai_engine.py:2802:40"), xalign=0, margin_top=8))
        content.append(Gtk.Label(label=t("ai_engine.py:2803:40"), xalign=0, css_classes=["dim-label"], margin_bottom=4))
        
        scroll_prompt = Gtk.ScrolledWindow()
        scroll_prompt.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll_prompt.set_size_request(-1, 120)
        text_prompt = Gtk.TextView()
        text_prompt.set_wrap_mode(Gtk.WrapMode.WORD)
        scroll_prompt.set_child(text_prompt)
        content.append(scroll_prompt)
        
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, halign=Gtk.Align.END, margin_top=12)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("ai_engine.py:2814:39"))
        btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        btn_save = Gtk.Button( css_classes=["suggested-action"], icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("ai_engine.py:2816:37"))
        btn_box.append(btn_cancel)
        btn_box.append(btn_save)
        content.append(btn_box)

        def on_save(*_):
            name = entry_name.get_text().strip()
            prompt = text_prompt.get_buffer().get_text(
                text_prompt.get_buffer().get_start_iter(),
                text_prompt.get_buffer().get_end_iter(), True
            ).strip()
            
            if not name or not prompt:
                self.log_callback(t("ai_engine/assist_dialogs.py:r:589:34"))
                return
            
            if name in self.roles:
                self.log_callback(tf("ai_engine/assist_dialogs.py:r:593:34", name))
                return

            self.roles[name] = prompt
            self.role_is_default[name] = False
            self.combo_role.append_text(name)

            # Sauvegarder dans la base SQLite (table ai_prompts)
            if save_prompt(name, prompt, category="custom"):
                self.log_callback(tf("ai_engine/assist_dialogs.py:r:602:34", name))
            else:
                self.log_callback(tf("ai_engine/assist_dialogs.py:r:604:34", name))
            dialog.destroy()

        btn_save.connect("clicked", on_save)
        dialog.present()

    def _on_generate(self, problem: str):
        problem = problem.strip()
        if not problem:
            self.log_callback(t("ai_engine/assist_dialogs.py:r:613:30"))
            return

        active_text = self.combo_role.get_active_text()
        selected_role_prompt = self.roles.get(active_text) or prompt_systeme("Système: rôle par défaut du chat")

        self.chat.add_message(problem, sender="user")
        self.chat.set_busy(True)

        def _thread():
            # Cache Élaborateur : la clé est qualifiée par le rôle actif
            # (chaque rôle a sa propre personnalité, donc une même question
            # peut donner 2 réponses différentes selon le rôle) + la question.
            # On NE met PAS le problème entier dans la clé pour rester lisible
            # en DB et éviter les hashs à rallier sur de longs process.
            cache_key = f"[business_process|{active_text}] {problem}"
            try:
                cached = get_cached_process(cache_key)
                if cached:
                    result = cached["json_content"]
                    GLib.idle_add(lambda: self.log_callback(t("ai_engine/assist_dialogs.py:r:633:60")))
                else:
                    # Pas de cache ici : l'Élaborateur est un fil de conversation, pas
                    # un générateur déterministe (contrairement au Générateur de
                    # commandes shell). Servir une réponse mise en cache pour une
                    # formulation proche donnait l'impression de recevoir "toujours
                    # la même réponse" — chaque demande obtient maintenant une
                    # génération IA fraîche.
                    result = self.ai_engine.process_modification(
                        "business_process",
                        t_prompt("ai_engine/assist_dialogs.py:prompt:contexte_demande"),
                        problem,
                        mode="business_process",
                        custom_role=selected_role_prompt + authors.contexte_ia()
                    )
                    if result is None:
                        raise ConnectionError(t("ai_engine/assist_dialogs.py:r:649:46"))
                    save_process_to_cache(cache_key, result, role_type=f"business_process:{active_text}")
                    GLib.idle_add(lambda: self.log_callback(t("ai_engine/assist_dialogs.py:r:651:60")))
            except Exception as e:
                error_msg = tf("ai_engine/assist_dialogs.py:r:653:28", e)
                GLib.idle_add(lambda: (self.chat.add_message(error_msg, sender="ai", label=f"🧠 {active_text}"), False)[1])
                GLib.idle_add(lambda: self.log_callback(error_msg))
                GLib.idle_add(lambda: self.chat.set_busy(False))
                return

            # Plus de filtre JSON ici : process_modification renvoie déjà le
            # texte de l'IA tel quel pour ce mode — on l'affiche directement.
            self.last_result = result

            GLib.idle_add(lambda: (self.chat.add_message(result, sender="ai", label=f"🧠 {active_text}",
                                                          intent_key=cache_key, cache_type="process"), False)[1])
            GLib.idle_add(lambda: self.log_callback(tf("ai_engine/assist_dialogs.py:r:665:52", active_text)))
            if self.switch_auto_copy.get_active():
                GLib.idle_add(lambda: (
                    Gdk.Display.get_default().get_clipboard().set(result),
                    self.log_callback(t("ai_engine/assist_dialogs.py:r:669:38")),
                    False,
                )[-1])
            GLib.idle_add(lambda: self.chat.set_busy(False))

        threading.Thread(target=_thread, daemon=True).start()

    def _on_deeper_back(self, text: str):
        """Réponse ramenée depuis Deeper : même affichage qu'une réponse de l'IA locale (et même « dernière réponse » à copier)."""
        self.last_result = text
        self.chat.add_message(text, sender="ai", label=f"🌐 {self.combo_role.get_active_text()}")

    def _copy_result(self, *_):
        if self.last_result:
            Gdk.Display.get_default().get_clipboard().set(self.last_result)
            self.log_callback(t("ai_engine/assist_dialogs.py:r:684:30"))
        else:
            self.log_callback(t("ai_engine/assist_dialogs.py:r:686:30"))
