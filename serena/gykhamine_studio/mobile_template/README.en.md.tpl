# @NAME@

@DESC@

Serena mobile app: every script in `actions/` is a button ("Skills") on the file server page.

## Contract (give this to an AI to add a button)
- One button = one file `actions/name.py`, run from the project root. `skill/skill.json` lists the exposed scripts.
- Optional card: `skill/actions/name.txt` (description) and `skill/actions/name.png` (logo).
- Input: `input()` and `getpass.getpass()` open a form. "(y/n)" gives Yes / No buttons; "file" or "path" in the question opens the file picker. Do not read `sys.stdin` directly.
- `commun.py`: `envoyer_au_canal(source)`, `etape(name, state)`, `envoyer_page(path_or_html, title)`, `api(route, body)`, `projet_ouvert()`.
- `import serena`: drive Serena (`serena.app`, `serena.panneau`, `serena.fichiers`, `serena.<module>`).

## Test
`python -m unittest discover -s tests`
