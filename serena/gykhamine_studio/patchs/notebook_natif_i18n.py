"""Notebook natif : icônes (ui_icons.ACTION_ICONS) et clés i18n fr/en. Idempotent : relancer ne change rien."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V = "widgets/notebook_view.py:"
ICONS = {  # clé : (icône GTK symbolique, texte fr, texte en)
    "sys_notebook_native": ("view-list-symbolic", "Notebook natif — cellules code/Markdown comme Jupyter, ouvre et enregistre les .ipynb, sans serveur", "Native notebook — code/Markdown cells like Jupyter, opens and saves .ipynb, no server"),
    "nb_new": ("document-new-symbolic", "Nouveau notebook", "New notebook"),
    "nb_open": ("document-open-symbolic", "Ouvrir un notebook (.ipynb)", "Open a notebook (.ipynb)"),
    "nb_save": ("document-save-symbolic", "Enregistrer le notebook", "Save the notebook"),
    "nb_save_as": ("document-save-as-symbolic", "Enregistrer sous…", "Save as…"),
    "nb_add": ("list-add-symbolic", "Ajouter une cellule en dessous", "Add a cell below"),
    "nb_delete": ("user-trash-symbolic", "Supprimer la cellule (ou DD en mode commande)", "Delete the cell (or DD in command mode)"),
    "nb_up": ("go-up-symbolic", "Monter la cellule", "Move the cell up"),
    "nb_down": ("go-down-symbolic", "Descendre la cellule", "Move the cell down"),
    "nb_run": ("media-playback-start-symbolic", "Exécuter la cellule (Maj+Entrée)", "Run the cell (Shift+Enter)"),
    "nb_run_all": ("media-seek-forward-symbolic", "Exécuter toutes les cellules", "Run all cells"),
    "nb_interrupt": ("media-playback-stop-symbolic", "Interrompre le noyau", "Interrupt the kernel"),
    "nb_restart": ("view-refresh-symbolic", "Redémarrer le noyau", "Restart the kernel"),
    "nb_pdf": ("document-print-symbolic", "Exporter en PDF (ReportLab)", "Export as PDF (ReportLab)"),
    "nb_script": ("text-x-script-symbolic", "Transformer le notebook en script Python (.py, cellules « # %% »)", "Turn the notebook into a Python script (.py, “# %%” cells)"),
    "nb_docx": ("x-office-document-symbolic", "Exporter en Word (.docx)", "Export as Word (.docx)"),
}
TEXTS = {  # clé : (fr, en)
    "kind_code": ("Code", "Code"), "kind_md": ("Markdown", "Markdown"), "kind_raw": ("Brut", "Raw"),
    "st_idle": ("Noyau : prêt", "Kernel: ready"), "st_start": ("Noyau : démarrage…", "Kernel: starting…"), "st_busy": ("Noyau : occupé", "Kernel: busy"),
    "untitled": ("Sans titre.ipynb", "Untitled.ipynb"),
    "open_title": ("Ouvrir un notebook", "Open a notebook"), "save_title": ("Enregistrer le notebook", "Save the notebook"), "export_title": ("Exporter le notebook", "Export the notebook"),
    "log_open": ("Notebook natif ouvert : {0}", "Native notebook opened: {0}"),
    "open_fail": ("Impossible d'ouvrir {0} : {1}", "Cannot open {0}: {1}"),
    "saved": ("{0} enregistré", "{0} saved"), "save_fail": ("Échec de l'enregistrement : {0}", "Save failed: {0}"),
    "exported": ("Exporté : {0}", "Exported: {0}"), "export_fail": ("Échec de l'export : {0}", "Export failed: {0}"),
    "discard_title": ("Modifications non enregistrées", "Unsaved changes"),
    "discard_body": ("Le notebook a été modifié. Voulez-vous l'enregistrer ?", "The notebook has been modified. Do you want to save it?"),
    "discard_cancel": ("Annuler", "Cancel"), "discard_no": ("Ne pas enregistrer", "Don't save"), "discard_save": ("Enregistrer", "Save"),
    "no_kernel": ("Noyau Python introuvable (modules jupyter_client et ipykernel) : l'exécution est impossible, l'édition et les exports restent disponibles.",
                  "Python kernel not found (jupyter_client and ipykernel modules): running is impossible, editing and exports still work."),
    "kernel_fail": ("Le noyau n'a pas démarré : {0}", "The kernel did not start: {0}"),
}


def _write(code, entries):
    f = ROOT / "i18n_defaults" / f"{code}.json"
    d = json.loads(f.read_text(encoding="utf-8")); d.update(entries)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _icons():
    f = ROOT / "ui_icons.py"; s = f.read_text(encoding="utf-8")
    new = "".join(f'    "{k}": ("{v[0]}", "ui_icons.py:{k}"),\n' for k, v in ICONS.items() if f'"{k}":' not in s)
    if new:
        anchor = '    "sys_automation":'
        assert anchor in s
        f.write_text(s.replace(anchor, new + anchor, 1), encoding="utf-8")


if __name__ == "__main__":
    _icons()
    for i, code in enumerate(("fr", "en")):
        e = {f"ui_icons.py:{k}": v[1 + i] for k, v in ICONS.items()}
        e.update({V + k: v[i] for k, v in TEXTS.items()})
        _write(code, e)
    print("OK")
