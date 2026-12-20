# @NAME@

Base extension for **Serena** (Gykhamine Studio), created by the "New Serena extension" assistant. It is a **ready-to-run session journal**: it counts what you do in the editor (saves, creations,
deletions, renames, opened tabs), shows a **📒 N button** in the editor toolbar, can display a summary, export the journal as **Markdown** and
start a new session. It is meant as a **commented template**: everything an extension can do is already wired in; replace or extend it.

> **Extension or plugin?** A *plugin* is a **window** opened from the Control Panel (see `plugin_template/`). An *extension* plugs **into** the
> existing interface (like a VS Code extension): a button in a bar, a command, a shortcut, reactions to events, changed behaviour. It is loaded
> at startup and has no button in the Control Panel.
>
> **Writing UI?** Open **`GTK.en.md`**: dictionary of GTK 4 / Libadwaita / GtkSource / WebKit elements + recipes.

## 1. Quick start

1. **Install**: `python3 install.py --plugins-dir DIR`, where `DIR` is Serena's plugins folder (setting `plugins_dir`, otherwise
   `<work folder>/plugins`). The extension is copied to `DIR/extensions/@ID@/`. An update keeps your `state.json`.
2. **Enable, without restarting**: header › **Manage Serena extensions** › "Refresh the list" then **Enable** (§9). Extensions are also discovered at startup. Serena's log reports the extension as loaded, then the extension prints a "ready" line.
3. **Use it**: work as usual; the 📒 button counts events and lights up for 3 seconds on each one. Click = summary. **Ctrl+Alt+J** = summary.
   "Session journal: export as Markdown" and "… new session" are actions named `app.ext-@ID@-export`, `app.ext-@ID@-reset`…
   (`_` and `.` in the id become `-`; usable from menus and shortcuts).
4. **Edit**: change the files, then reload (§9). **Package**: `python3 pack.py` → `@ID@.zip`.

> Do **not** use Control Panel › Plugins › Install for an extension: according to `plugin_install.py` it files folders as window plugins
> (`plugin.json`), not under `extensions/`.

## 2. Layout

```
@ID@/
├── extension.json         manifest: name, id, version, api, enabled, default settings
├── extension.py           entry point: activate(api) / deactivate() — wiring only
├── install.py / pack.py   install (keeps your data) / package as .zip
├── README.md / README.en.md   this documentation (FR / EN)
├── GTK.md / GTK.en.md         GTK dictionary: element -> code
├── i18n/fr.json, en.json  every visible text
├── core/                  pure Python logic (no GTK or Serena import)
│   ├── model.py           Session, Journal, settings (merge_settings), filters, history
│   ├── summary.py         short text and full Markdown
│   ├── persist.py         read / write through api.storage (never raises)
│   └── i18n.py            t(key, *args), application language
├── features/              glue with Serena: each module only receives `api`
│   ├── events.py          subscriptions file.* / editor.tab_* / project.*
│   ├── commands.py        commands + Markdown export (atomic write, in the background)
│   ├── ui.py              toolbar button (the only module importing GTK)
│   └── demo_wrap.py       api.after demonstration (off by default)
└── tests/                 headless; test_host.py uses Serena's real loader
```

The "pure Python / Serena glue" boundary is deliberate: logic is testable without a screen. To **change the subject** (code analysis, backups,
statistics, assistant…) keep `extension.json`, `extension.py`, `install.py`, `pack.py`, `core/i18n.py`, `core/persist.py` and the shape of
`features/`, then rewrite `core/model.py`, `core/summary.py` and the `features/` modules.

## 3. The extension contract

Location: `<plugins folder>/extensions/<id>/extension.py` (+ optional `extension.json`), or a single `<id>.py`. The folder name is the id.
Folders and files starting with `_` or `.` are ignored.

```python
def activate(api): ...      # required — receives the API (§4)
def deactivate(): ...       # optional — everything registered through `api` is removed anyway
```

`extension.json`: `name` (shown in logs), `version`, `api` (refused if newer than Serena's API, currently 1), `enabled` (`false` = do not load).
Other fields (`id`, `description`, `languages`, `settings`) are free: Serena ignores them, the extension reads them.

Good to know:

- the folder is loaded as a **package**: `from .core import …` works (**relative** imports, not absolute);
- `activate` runs on the GTK thread as an idle task, the file is read in the background: Serena's startup never waits for it;
- on deactivation the host forgets the main module **and its submodules**: an edit in `core/` is seen on hot reload;
- **priority order**: extensions load one at a time in the order of `extensions/order.json` (rank 1 first; the last rank has priority: on a conflict the most recent wins; a new extension takes the last rank).
  Rank n only starts once every lower rank is resolved: active, disabled, or **set aside** (§9). Your `activate` can rely on lower-ranked extensions already being active;
- an extension runs **in-process** with the application's rights: only install extensions you trust.

### Host guarantees (extensions.py)

- event callbacks are handed to the GTK thread as idle tasks: the emitter never waits for the extension;
- every call is guarded: an exception is logged, never propagated into the application;
- an extension reaching **5 errors** is disabled on its own and everything is restored;
- a call longer than **150 ms** on the GTK thread is reported in the log (Python cannot interrupt it);
- a failing `wrap` falls back to the original behaviour, never calling the original twice.

## 4. The API received by `activate(api)`

Every addition returns a "disposer" (call it to remove the addition); everything is removed on deactivation.

| call | effect |
|---|---|
| `api.on("file.saved", cb)` | application event; patterns `*` and `file.*` accepted; `cb(evt)` with `evt = {id, type, data, ts}` |
| `api.add_command(id, title, cb, accel)` | command = GIO action `app.ext-<ext>-<id>` (non-alphanumeric → `-`); optional `accel` (`"<Ctrl><Alt>j"`); `api.run_command(id)` |
| `api.add_widget(area, widget)` | adds a widget: areas `editor.toolbar`, `editor.tabs`, `control_panel`, `file_panel` (returns `False` if missing) |
| `api.add_button(area, cb, label, icon, tooltip)` | shortcut of `add_widget` for a flat button |
| `api.conflicts()` | current conflicts involving this extension (same method changed, same-named button, same shortcut): `[{kind, target, exts}]`. The most recent wins. A conflict is reported (log, notification, management page) but never blocks; each extension stays atomic: removing one does not disturb the other |
| `api.add_css(text)` | application-wide CSS, removed on deactivation |
| `api.wrap(obj, "method", f)` | CHANGES a behaviour: `f(orig, *a, **k)` replaces the call; `api.before` / `api.after` observe it |
| `api.timeout(ms, cb)` | periodic `cb()` on the GTK thread; returning `False` stops it |
| `api.run_async(work, on_done, on_error)` | `work()` in the background, `on_done(result)` on the GTK thread |
| `api.toast(text)` · `api.log(text)` | notification · Serena's log (prefixed with the id) |
| `api.storage` | persistent JSON (`get(key, default)`, `set(key, value)`) in the folder's `state.json`; `api.path` = that folder |
| `api.window` `.editor` `.files` `.control_panel` `.app` `.config` | the real interface objects (`config`: read-only copy) |
| `api.on_window(pattern, cb, on_close, kind)` | reaches the **windows of plugins and project GTK interfaces**: `cb(win, info)` for those already open and for each one as soon as it opens; `info = {id, kind, name}` |
| `api.windows(pattern, kind)` · `api.window_of(name)` | open windows (`[{id, kind, name, window}]`) · the open window of a plugin / project, or `None` |

### Reaching a plugin or a project GTK interface

A plugin only exists while its window is open; a project GTK interface while its page is. The host is told when it opens (manually, automatically or from the
REST API) and calls the subscribed extensions: from then on `win` is a real object, like `api.editor`.

```python
def activate(api):
    def seen(win, info):                                  # info["kind"]: "plugin" or "projet_gtk"; info["name"]: plugin id, project name
        api.wrap(win, "value", lambda orig, *a, **k: orig(*a, **k) + 10)   # changes its behaviour; removed when the extension is deactivated
    api.on_window("my_tool", seen, on_close=lambda info: api.log("closed"))
```

The pattern is an `fnmatch` (`"*"` = all). The `window.opened` / `window.closed` events (`data`: `id`, `kind`, `name`) also go through `api.on`.
Limit: a project interface launched **separately** (second process) is not inside Serena's process: it cannot be reached.

### Events

Serena emits on its bus (see `event_bus.py`): `file.saved`, `file.created`, `file.deleted`, `file.renamed`, `project.opened`, `project.closed`,
`project.updated`; the catalogue also lists `file.changed`, `editor.tab_opened`, `editor.tab_closed`. I saw emission in the code for the first
ones (local API, project update, project open/close); for `file.changed` and `editor.tab_*`, check they arrive in your version
(`api.on("*", …)` + `api.log` shows everything). Useful data is in `evt["data"]` (`path`, `new_path`, `name`…).

## 5. Settings

Three layers, the last wins: code defaults (`core/model.py`) → `settings` block of `extension.json` → `settings` key of `state.json` (your
settings, never overwritten by an update). A wrongly typed value is ignored.

| setting | default | purpose |
|---|---|---|
| `track` | saved, created, deleted, renamed, tab_opened | counted kinds (add `changed`, `tab_closed`) |
| `ignore` | `*/.git/*`, `*/__pycache__/*`, `*.pyc`, `*.swp`, `*~` | `fnmatch` patterns on the full path |
| `max_entries` / `max_history` / `max_files` | 500 / 20 / 2000 | memory and disk caps (counters are never truncated) |
| `autosave_s` | 60 | periodic save (in addition to the save on deactivation) |
| `export_dir` | `exports` | project sub-folder for the export (cannot leave the project) |
| `accel_summary` | `<Ctrl><Alt>j` | summary shortcut; `""` = none |
| `demo_wrap` | `false` | enables the `api.after` demo (counts Serena's notifications) |

Example, `state.json`: `{"settings": {"track": ["saved", "tab_closed"], "accel_summary": ""}}`.

## 6. Adding features

- **One more event**: add `"my.type": "my_kind"` to `EVENT_KINDS` (`core/model.py`), the `kind.my_kind` key in `i18n/*.json`, and the kind to the `track` setting.
- **A command**: `api.add_command("id", t("cmd.id"), cb, "<Ctrl>…")` in `features/commands.py` (`cb(*_)`).
- **A button elsewhere**: `ui.py` shows one; change the area (`"file_panel"`…). `GTK.en.md` lists other widgets.
- **Change existing behaviour**: `api.wrap(api.editor, "method", lambda orig, *a, **k: orig(*a, **k))` (see `demo_wrap.py`).
- **Long work** (network, heavy disk): `api.run_async(work, on_done)`, never directly in a callback (150 ms tolerance).

## 7. Internationalisation

No visible text in code: `i18n/<language>.json` maps keys to texts (`{0}`, `{1}` = arguments of `t(key, *args)`). Fallback: Serena's language
(setting `language`) → English → French → the key. **Add a language**: copy `fr.json` to `<code>.json`, translate the values, and list the code
in `languages` of `extension.json`. The tests check identical keys, identical `{n}` placeholders, and that every key used in code exists.

## 8. Tests

```
cd @ID@ && python3 -m unittest discover tests
SERENA_PKG_DIR=/path/to/gscode_v167_manuel_systeme python3 -m unittest discover tests     # + test with the real loader
```

Without UI or Serena: model, settings, persistence, rendering, export, i18n, full wiring with a fake `api` (events, commands, timer,
deactivation, reload), pack and install. With `SERENA_PKG_DIR`: the extension is discovered, activated, fed events, deactivated and reloaded
by the real `ExtensionHost`. The GTK button (`features/ui.py`) is only exercised inside the application.

## 9. Reload, disable, uninstall

Everything is **hot**, from the header › **Manage Serena extensions** (text only) or the REST API (`GET /control/extensions`,
`POST /control/extensions/<action>` with `{"id": …}`: `enable`, `disable`, `reload`, `uninstall`, `move`, `reload_all`, `refresh`).

- **Reload after editing**: **Reload** button (a line says "files changed since loading"); **Reload all** re-reads the whole chain in order.
- **Enable / disable**: row buttons; stored in `extensions/disabled.json`. `"enabled": false` in `extension.json` or `extensions_enabled: false` (all) still apply at startup.
- **Priority**: **Move up** / **Move down** (the bottom of the list wins on a conflict; stored in `extensions/order.json`, applied at next start or by "Reload all").
- **Set aside**: a load failing 3 times in a row (`MAX_ATTEMPTS`), or 5 runtime errors (`MAX_ERRORS`), sets the extension aside: the cause is shown and the next one takes over.
  **Reload** puts it back in play.
- **Uninstall**: button (confirmation; deletes the folder, `state.json` included), or `python3 install.py --plugins-dir DIR --uninstall`.

## 10. Rules

- Adding a feature = adding an extension; do not modify Serena's primary code.
- Every visible text goes through i18n; no hard-coded text.
- Never run long work on the GTK thread; never touch the interface from another thread.
- Produced files go in the project (`export_dir`) or in `api.path`, nowhere else without the user asking.
- Extension data lives in `api.storage`, not in global variables.

## 11. Troubleshooting

| symptom | likely cause |
|---|---|
| nothing appears | not installed in `<plugins_dir>/extensions/<id>/`, `plugins_dir` differs from the one Serena uses, or `extensions_enabled` is `false` |
| no "loaded / ready" line in the log | import error: read the failure line in the log, or run `python3 -m unittest discover tests` |
| no 📒 button but commands and counters work | `editor.toolbar` area missing or GTK unavailable: the "button not attached" log line gives the reason |
| the extension disabled itself | 5 accumulated errors (toast + log): fix the cause, then reload |
| my edits are not picked up | extension not reloaded: **Reload** in "Manage Serena extensions" (§9) |
| the extension stays "waiting for its rank" | a lower-ranked extension is still loading or failing: it is set aside after 3 attempts; see its row |
| text shown as `btn.label` | key missing from the language catalogue: add it to `i18n/*.json` |
| Ctrl+Alt+J does nothing | shortcut already taken: change `accel_summary` |
