# serena module: full documentation

## 1. Purpose
`serena` is a bridge between your script and the running Serena. The script calls Serena's functions instead of rewriting them.
The call runs INSIDE Serena, on its GTK loop, and the result comes back to the script.

## 2. Where it is and when it works
The file is `pont/serena.py`; nothing is installed with pip. Serena only has to be running.
- Script started by Serena (skill, mobile app, file run from the page): nothing to do.
- Script started by hand on the same computer: put `pont` in `PYTHONPATH`. Address and token are read from
  `~/.gykhamine_studio_pont.json` (readable by your user only, rewritten at each start).
- Another machine, through the network API: set `SERENA_API_URL` (`https://host:port/api/v1`), `SERENA_API_TOKEN`
  (plugin API token) and `SERENA_API_CA` (copy of Serena's certificate).

A script that imports `serena` counts as a skill.

## 3. Entry points
- `serena.app`: the application. `serena.panneau`: the Control Panel. `serena.fichiers`: the file manager.
- `serena.<module>`: any module of the package (`serena.canal`, `serena.widgets.doc_blocs`).
- `serena.module("os")`: any Python module, loaded inside Serena. `serena.module(".app")`: Serena's `app` subpackage.
- Names starting with `_` or `__` are reachable.

## 4. Operations
Writing a dotted path runs nothing; acting on it sends the request.

| Action | Syntax |
| --- | --- |
| call | `serena.i18n.current_language()` |
| read | `serena.app.config.lire()` |
| list names | `serena.panneau.liste()` |
| set / delete attribute | `serena.app.x = 5`, `del serena.app.x` |
| item | `serena.app.config["language"]`, get, set, `del` |
| collection | `len(o)`, `for x in o`, `x in o`, `if o:` |
| text or path | `str(o)`, `open(path)` |
| context | `with serena.module("threading").Lock():` |

`lire`, `liste` and a few names are used by the bridge itself; `serena.attr(obj, "name")` reaches any of them:
`serena.attr(serena.etat_session, "lire")()`.

## 5. Values
Copied with their type: `None`, booleans, numbers, strings, lists, tuples, sets, dicts (any transmissible key),
`bytes`, `bytearray`. Any other object (window, `Path`, instance) stays in Serena and you get a bridge to it.
No limit on the number of objects kept; `serena.oublier()` frees them in long-running scripts.

## 6. Arguments
All the values above, bridges, paths and functions. A `Path` from your script arrives as a `Path`.
A bridge passed as an argument is the real object.

## 7. Callbacks
A function of your script can be given to Serena. It runs in YOUR script and may call Serena back.
For signals that fire later, keep the script alive:

    def on_close(window):
        serena.arreter()

    serena.app.win.connect("close-request", on_close)
    serena.attendre()          # or serena.attendre(60)

Serena's loop waits for the answer, so a slow callback freezes the window. A late callback not picked up within 10 s
returns `None` until the next `attendre()`, so that a finished script cannot freeze Serena.

A dict obtained with `lire()` is a copy; write with `serena.app.config["key"] = value`.

## 8. Errors and duration
A failure raises `RuntimeError` with the original type and message. There is no time limit.
Dialogs open on Serena's computer. A long call freezes the window; `serena.en_fond(function, ...)` runs it off the
GTK loop (not for widgets).

## 9. Security
No restriction: all of Python is reachable with Serena's rights, including through the network API.
The token is the only barrier: whoever gets it, or reads the access file, controls the machine with your rights.
If in doubt, change the token and restart Serena.

## 10. Example
    # project.py — SKILL
    import serena

    root = serena.app.project_root.lire()
    print(root if root is not None else "No project open")
