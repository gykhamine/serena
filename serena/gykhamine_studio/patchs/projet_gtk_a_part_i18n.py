"""Interface GTK du projet lancée À PART (en plus de l'intégration) : clés i18n fr/en. Idempotent : relancer ne change rien."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D, C, P = "widgets/projet_gtk_dialog.py:", "app/core.py:", "app/projects.py:projet_gtk:"
TEXTS = {  # clé : (fr, en) — nouvelles clés ET textes d'anciennes clés précisés (mode intégré / à part)
    C + "projet_gtk_sep_btn": ("Lancer l'interface du projet à part (programme séparé)", "Start the project interface separately (own program)"),
    C + "projet_gtk_btn": ("Interface du projet intégrée à la fenêtre (bascule avec l'interface principale)", "Project interface embedded in the window (switch with the main interface)"),
    D + "intro": ("Le point d'entrée est un fichier .py du projet. « Enregistrer et lancer » l'intègre à la fenêtre principale (il définit une fenêtre GTK, construite dans la même boucle GTK) ; « Enregistrer et lancer à part » l'exécute comme un programme normal, dans son propre processus : utile pour une application complète, ou si l'intégration plante. Réglage permanent, propre à ce projet.",
                  "The entry point is a project .py file. “Save and start” embeds it in the main window (it defines a GTK window, built in the same GTK loop); “Save and start separately” runs it as a normal program in its own process: useful for a complete application, or if embedding crashes. Permanent setting, specific to this project."),
    D + "auto": ("Lancer automatiquement (intégré) à l'ouverture du projet", "Start automatically (embedded) when the project opens"),
    D + "plein": ("Plein écran en mode intégré (comme le navigateur : tout l'écran à l'interface)", "Full screen when embedded (like the browser: the whole screen for the interface)"),
    D + "lancer": ("Enregistrer et lancer (intégré)", "Save and start (embedded)"),
    D + "lancer_separe": ("Enregistrer et lancer à part", "Save and start separately"),
    P + "sep_err": ("Lancement à part impossible : {0}", "Cannot start separately: {0}"),
    P + "sep_ok": ("Interface du projet lancée à part : {0}", "Project interface started separately: {0}"),
    P + "gscode_lui_meme": ("Ce projet contient gscode lui-même : l'intégrer à sa propre fenêtre le ferait planter. Utilisez « Lancer à part ».",
                            "This project contains gscode itself: embedding it in its own window would crash it. Use “Start separately”."),
    P + "sep_crash": ("L'interface du projet s'est arrêtée (code {0}) :\n{1}", "The project interface stopped (code {0}):\n{1}"),
}

if __name__ == "__main__":
    for i, code in enumerate(("fr", "en")):
        f = ROOT / "i18n_defaults" / f"{code}.json"
        d = json.loads(f.read_text(encoding="utf-8")); d.update({k: v[i] for k, v in TEXTS.items()})
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("OK")
