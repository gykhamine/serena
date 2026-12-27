# @NAME@

@DESC@

Serena mobile app: every script in `actions/` is a button ("Skills") on the file server page.

## Contract (give this to an AI to add a button)
- One button = one file `actions/name.py`, run from the project root. `skill/skill.json` lists the exposed scripts.
- Optional card: `skill/actions/name.txt` (description) and `skill/actions/name.png` (logo).
- Input: `input()` and `getpass.getpass()` open a form. "(y/n)" gives Yes / No buttons; "file" or "path" in the question opens the file picker. Do not read `sys.stdin` directly.
- `commun.py`: `envoyer_au_canal(source)`, `etape(name, state)`, `envoyer_page(path_or_html, title)`, `api(route, body)`, `projet_ouvert()`.
- `import serena`: drive Serena (`serena.app`, `serena.panneau`, `serena.fichiers`, `serena.<module>`).

## Serena module (the `import serena` bridge)
A button can drive Serena: the call runs inside Serena, on its computer, not on the phone.

```python
import serena

print(serena.panneau.liste())              # what the Control Panel offers
serena.panneau._run_pg_rundb()             # like a click
print(serena.app.project_root.as_posix())      # read a value
```

- Only in a script started by Serena; a failure raises `RuntimeError`.
- Functions as arguments, then `serena.attendre()` for signals; no time limit (a long call freezes the window: `serena.en_fond`).
- Full documentation: file server page, "API documentation", section 8.

## Test
`python -m unittest discover -s tests`

## Buttons in the page
`pages/accueil.html` has buttons that run the scripts in `actions/`. To add one: create `actions/name.py`, then `<button data-script="actions/name.py">Label</button>`. `input()` questions, output and stop are handled in the page. Open it with the "page" button; only scripts listed by `skill/skill.json` are allowed.

Styles live in `pages/style.css` (same as the file server main page); the "page" button inlines it when sending.
