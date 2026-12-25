# serena module: full documentation

## 1. Purpose
`serena` is a bridge between your script and the running Serena. The script calls Serena's functions instead of rewriting them.
The call runs INSIDE Serena, on its GTK loop, and the result comes back to the script.

## 2. Where it is and when it works
The file is `pont/serena.py`; nothing is installed with pip. It works in scripts started by Serena (skill, mobile app,
file run from the file server page). Elsewhere the import succeeds but the first call raises `RuntimeError`.
Serena provides `SERENA_API_URL`, `SERENA_API_TOKEN` and `PYTHONPATH`. Only the internal API (127.0.0.1) is used.
A script that imports `serena` counts as a skill.

## 3. Entry points
- `serena.app`: the application. `serena.panneau`: the Control Panel. `serena.fichiers`: the file manager.
- `serena.<module>`: any module of the package (`serena.canal`, `serena.i18n`, `serena.widgets.doc_blocs`).
  Module names starting with `_` are refused.

## 4. Operations
Writing a dotted path runs nothing. Three operations send a request:
- call: `serena.i18n.current_language()` (positional and keyword arguments);
- read: `serena.app.config.lire()`;
- list: `serena.panneau.liste()`.

## 5. Values
Copied: `None`, booleans, numbers, strings, lists, dicts with string keys. Tuples and sets arrive as lists.
Any other object (window, `Path`, instance) stays in Serena and you get a bridge to it:

    root = serena.app.project_root.lire()
    print(root.as_posix(), root.name.lire())

Serena keeps the last 1000 objects; older bridges raise `KeyError`.

## 6. Arguments
Simple values, lists, dicts and objects returned by Serena. A `Path` created by your script arrives as TEXT;
build it from a Serena object: `serena.app.project_root.lire().joinpath("src")`.
Read values before passing them: `f(serena.app.config)` raises `TypeError`, use `.lire()`. No callbacks.

## 7. Pitfalls
- A bridge is always true: test `serena.app.project_root.lire() is None`.
- `serena.app.x = 5` changes nothing in Serena.
- No `for` or `len()` on a bridge; a dict you read is a copy.
- `__name__`-style names are refused.
- `lire` and `liste` belong to the bridge; for a Serena function with that name:
  `serena.Pont("module:etat_session", ("lire",))()`

## 8. Errors, duration, security
A failure raises `RuntimeError` with the original type and message. Dialogs open on Serena's computer.
A long call freezes the window; after 300 s the bridge gives up, but the action may continue.
There is no sandbox: the script has Serena's rights.

## 9. Example
    # project.py — SKILL
    import serena

    root = serena.app.project_root.lire()
    print(root.as_posix() if root is not None else "No project open")
