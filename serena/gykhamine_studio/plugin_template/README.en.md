# @NAME@

Base plugin for **Gykhamine Studio**, created by the "New plugin" assistant. It is a **ready-to-run driving simulator**: a
car you drive with the keyboard on three tracks, with lap timing, an autopilot, CSV telemetry and an addon system. It is a
**commented template**: everything a plugin can do is already wired in, you only replace or extend it.

> Principle: the Gykhamine Studio core is no longer edited to add a feature. You write a plugin.

> **Writing the UI?** Open **`GTK.en.md`**: correspondence table of every GTK 4 / Libadwaita / GtkSource / WebKit element (create, manipulate, style, read events, control) + copy-ready recipes.

## 1. Quick start

1. **Run**: the assistant's "Launch" button (straight from the project folder, nothing to install), or, once installed, the
   plugin's button in Control Panel › Plugins. The window opens maximized.
2. **Drive**: ↑/W/Z accelerate, ↓/S brake, ←/Q/A and →/D steer, Space brakes, **T** toggles the autopilot (any driving key
   takes control back), **P** pause, **R** restart, **C** camera, **E** CSV export, **F1** this documentation, **F11** full
   screen, **Esc** closes.
3. **Edit**: change the files in the editor; the plugin is reloaded every time it is opened (no restart).
4. **Package / install**: "New plugin" assistant (Package, Install buttons) or `python3 pack.py`.

## 2. Layout

```
@ID@/
├── plugin.json            manifest: name, entry point, version, languages
├── plugin.py              entry point (loader contract) — just wiring
├── pack.py                packs the folder into an installable .zip
├── README.md / README.en.md   this documentation (FR / EN)
├── GTK.md / GTK.en.md         complete GTK dictionary: element -> code (widgets, events, styling, WebKit…)
├── content/               data-driven content
│   ├── vehicles.json      vehicles (mass, power, grip, colour…)
│   └── tracks.json        tracks (control points, width, laps)
├── i18n/fr.json, en.json  every visible text
├── @PKG@/                 plugin library (unique name)
│   ├── physics.py         vehicle model (pure Python)
│   ├── track.py           smoothed track, position on track (pure Python)
│   ├── simulation.py      vehicle + track + timing + events (pure Python)
│   ├── autopilot.py       autopilot: a controller model to copy (pure Python)
│   ├── telemetry.py       10 Hz recording, CSV export (pure Python)
│   ├── hooks.py           events (subscriptions) (pure Python)
│   ├── api.py             extension API offered to addons (pure Python)
│   ├── content.py         reads content/*.json (pure Python)
│   ├── i18n.py, settings.py, host.py   translation, settings, bridge to the application
│   ├── view.py            cairo drawing (GTK)
│   ├── window.py          window, toolbar, keyboard, loop (GTK)
│   └── addons/            one feature = one .py file (see §6)
└── tests/test_core.py     UI-free tests
```

The "pure Python / GTK" boundary is deliberate: logic is testable without a screen, and you can replace the driving
simulator by **any other subject** (drone control, dashboard, game, data tool…) while keeping `plugin.json`, `plugin.py`,
`host.py`, `i18n.py`, `settings.py`, `hooks.py`, `api.py` and rewriting physics, simulation, view and window.

## 3. The plugin contract

**Folder = plugin.** A plugin is a folder containing `plugin.json` inside the plugins folder (setting "plugins_dir",
otherwise `<work folder>/plugins/`). Old single-file `.py` plugins keep working.

`plugin.json`

| field | role |
|---|---|
| `name` | button label in the Control Panel (when `PLUGIN_NAME` is not set) |
| `main` | entry point (default `plugin.py`, then `main.py`) |
| `id`, `version`, `api_version`, `description`, `languages` | informative |

`plugin.py` must expose a class inheriting from `Gtk.Window` (the first found, or `PLUGIN_DIALOG`):

```python
class MyWindow(Gtk.Window):
    def __init__(self, parent=None, log_callback=None, on_open_in_editor=None): ...

PLUGIN_NAME = "My tool"          # optional: button label
PLUGIN_DIALOG = MyWindow         # optional: class to instantiate
```

The loader then tries `Class(parent)` and `Class()` if the signature differs. Good to know:

- the plugin folder is added to `sys.path`: imports are **absolute** (`from @PKG@.physics import …`). Give your library a
  **unique** name (like `@PKG@`): two plugins must never share a module name;
- its modules are forgotten at every load: editing a file is enough, no restart;
- `plugin.py` is loaded "inside" the application package: `from ..i18n import current_language` works there (this is how the
  plugin follows the application language); elsewhere use absolute imports;
- an import error never stops the application: the button shows disabled with the error as tooltip.

## 4. Talking to the application (in-process)

The constructor receives three things, all wrapped by `@PKG@/host.py` (class `Host`, never raises outside the application):

| received | role | through `Host` |
|---|---|---|
| `parent` | main window (`Gtk.Window`); `parent.get_application()` = the application | `host.app`, `host.connected` |
| `log_callback(msg)` | writes to the built-in terminal | `host.log(msg)` |
| `on_open_in_editor(path)` | opens a file in the block editor | `host.open_in_editor(path)` |

Also useful (internal application attributes, stable in practice): `app.config` (settings dict), `app.project_root` (open
project), `app._show_toast(msg)` (notification) → `host.config(key)`, `host.project_root()`, `host.toast(msg)`.
`host.exports_dir()` tells where to write your files (`<open project>/exports`, else the plugin's `data/exports`).
`host.window_controls(window, title)` applies the "no system header on dialogs" rule.

## 5. Local HTTP API (from any program)

Gykhamine Studio exposes a local REST API: `http://127.0.0.1:47421/api/v1`.

- **Enable**: setting `plugin_api_enabled` (off by default); exposure mode `plugin_api_mode` (local by default).
- **Token**: if `plugin_api_token` is set, send the header `X-GY-Plugin-Token: <token>`.
- **Response**: `{"ok": true, "data": …}` or `{"ok": false, "error": "…"}`.
- **Ready-made client**: `host.api()` returns an `ApiClient` (standard library only).

```python
api = host.api()
if api.ping():
    api.post("/ui/toast", {"msg": "Hello from the plugin"})
    api.post("/editor/open", {"path": "/path/file.py"})
    project = api.get("/project")["data"]
    api.post("/ai/prompt", {"prompt": "Explain this file"})
```

The full route list (generated from the server when this plugin was created) is in **appendix A**. An open plugin can also
be driven from outside: `GET /windows` lists windows, `POST /windows/call {id, method, args}` calls a method of your window
(e.g. `_reset`, `_pause`) and `POST /control/plugins/call` targets the open plugin by name.

## 6. Adding features to the base plugin

### 6.1 Through data (no code)

- A vehicle: add an object to `content/vehicles.json` (`id`, `name` or `name_key`, `mass`, `engine_force`, `brake_force`,
  `drag`, `rolling`, `wheelbase`, `max_steer`, `grip`, `length`, `width`, `color`).
- A track: add an object to `content/tracks.json` (`id`, `name`/`name_key`, `points` = closed loop of `[x, y]` in metres,
  `width`, `laps`). The curve is smoothed automatically.

### 6.2 Through an addon (one file = one feature)

Create `@PKG@/addons/my_addon.py` with a `register(api)` function; it is loaded at the next launch (copy the
`exemple_chrono.py` example; deleting it disables it). A broken addon is skipped and reported in the log.

| `api` method | effect |
|---|---|
| `api.on(event, fn)` | subscribe to an event (table below) |
| `api.add_toolbar_button(id, label_key, fn, icon)` | toolbar button |
| `api.add_hud_item(id, fn)` | dashboard line; `fn()` returns the text |
| `api.bind_key("h", fn, label_key)` | keyboard key |
| `api.add_overlay(fn)` | drawing over the view: `fn(cr, view)` (cairo, screen pixels) |
| `api.register_vehicle(dict)` / `api.register_track(dict)` | content added on the fly |
| `api.t(key, *args)` | translation with the plugin catalogs |
| `api.sim`, `api.host`, `api.settings`, `api.hooks` | current simulation, application bridge, settings, event bus |

Events (`hooks.EVENTS`): `reset()` · `step(sim, dt)` · `checkpoint(sim, number)` · `lap(sim, number, time, record)` ·
`offtrack(sim, off)` · `finish(sim, total_time)` · `autopilot(active)` · `vehicle_changed(spec)` · `track_changed(spec)`.
An error in a subscriber is isolated (see `api.hooks.erreurs`).

### 6.3 Writing your own driver

`autopilot.py` is a complete controller in 25 lines: a class with `controls() -> Controls(throttle, brake, steer)` called at
every step. Copy it, change the strategy, plug it into `window.py` (`self.pilote`).

### 6.4 Replacing the subject

Keep the plumbing (manifest, entry, bridge, i18n, settings, events, addons, tests) and rewrite `physics.py`, `simulation.py`,
`view.py`, `window.py` for your own domain. The §3 contract is the only requirement of the application.

## 7. Internationalization (i18n)

No visible text lives in the code: `i18n/<language>.json` maps keys to texts (`{0}`, `{1}` = arguments of `t(key, *args)`).
Fallback: application language → English → French → the key. **Adding a language**: copy `fr.json` to `<code>.json` and translate
the values. Vehicle/track names go through `name_key`. `tests/test_core.py` checks that all catalogs have the same keys and
that every used key exists.

## 8. Tests

```
cd @ID@ && python3 -m unittest discover tests
```

They cover physics, tracks, a full lap by the autopilot, events, addons, CSV and i18n, without GTK.

## 9. Package, install, launch

- **"New plugin" assistant** (projects menu, with the plugin project open): *Launch* (from the project folder), *Package*
  (zip in `<work folder>/plugins_zip/`), *Install* (copy into the plugins folder replacing the previous version),
  *Install and launch*.
- **By hand**: `python3 pack.py` produces `@ID@.zip`; Control Panel › Plugins › Install accepts a `.zip`, a folder or a `.py`.
  A name already taken becomes `<name>_2`; nothing is silently overwritten in this mode.
- Uninstall: the plugin's trash button in the Control Panel.

## 10. Rules

- Do not edit the Gykhamine Studio core: to add a feature, add a plugin.
- Every visible text goes through i18n; no hard-coded text.
- No system header on dialogs (buttons in the content, Esc closes); maximized window by default.
- No long work on the GTK thread: use a `threading.Thread` + `GLib.idle_add`, as this plugin keeps its loop light.
- Produced files go to `host.exports_dir()`, never into the plugin folder (it may be read-only).

## 11. Troubleshooting

| symptom | likely cause |
|---|---|
| disabled button (⚠) | import error: hover it, or run `python3 -c "import @PKG@.window"` |
| `ModuleNotFoundError: @PKG@` | `plugin.json` missing: without it the folder is not a plugin and its root is not importable |
| my edits do not show | close and reopen the plugin window (each opening reloads the files) |
| the HTTP API does not answer | `plugin_api_enabled` is off, or the token is wrong (HTTP 401) |
| text shown as `hud.lap` | key missing from the language catalog: add it to `i18n/*.json` |

## Appendix A — HTTP API reference

```
@API_REFERENCE@
```
