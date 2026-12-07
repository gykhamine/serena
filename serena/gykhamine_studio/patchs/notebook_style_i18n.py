"""Notebook natif : aspect du rapport (polices du système, couleurs, Markdown/HTML façon Jupyter, export sans le code) — icône (ui_icons.ACTION_ICONS) et clés i18n fr/en.
Réutilise le moteur de patchs/notebook_natif_i18n.py. Idempotent : relancer ne change rien."""
import notebook_natif_i18n as base

ICONS = {  # clé : (icône GTK symbolique, texte fr, texte en)
    "nb_style": ("preferences-desktop-font-symbolic", "Aspect du rapport (polices du système, couleurs, taille, aspects prédéfinis)", "Report look (system fonts, colours, size, presets)"),
}
S = "widgets/notebook_style.py:"
TEXTS = {  # clé complète : (fr, en)
    S + "title": ("Aspect du rapport", "Report look"),
    S + "sec_preset": ("Aspect prédéfini", "Preset"), S + "sec_fonts": ("Polices (celles installées sur ce système) et taille", "Fonts (those installed on this system) and size"),
    S + "sec_colors": ("Couleurs", "Colours"), S + "sec_export": ("Exports PDF et Word", "PDF and Word exports"), S + "sec_preview": ("Aperçu", "Preview"),
    S + "p_default": ("Par défaut", "Default"), S + "p_academic": ("Académique (serif, justifié, bleu nuit)", "Academic (serif, justified, midnight blue)"),
    S + "p_modern": ("Moderne (sans serif, vert)", "Modern (sans serif, green)"), S + "p_sober": ("Sobre (gris et noir)", "Sober (grey and black)"),
    S + "p_business": ("Entreprise (sans serif, bleu marine)", "Business (sans serif, navy)"),
    S + "font_default": ("Par défaut", "Default"), S + "f_body": ("Police du texte", "Text font"), S + "f_heading": ("Police des titres", "Heading font"),
    S + "f_mono": ("Police du code et des sorties", "Code and output font"), S + "f_size": ("Taille du texte (pt)", "Text size (pt)"),
    S + "c_body": ("Couleur du texte", "Text colour"), S + "c_heading": ("Couleur des titres", "Heading colour"), S + "c_accent": ("Couleur d'accent (liens, type de travail)", "Accent colour (links, type of work)"),
    S + "c_table": ("Fond des en-têtes de tableau", "Table header background"), S + "c_quote": ("Couleur des citations", "Quote colour"),
    S + "o_justify": ("Texte justifié", "Justified text"),
    S + "o_code": ("Inclure le code dans les exports (désactivé : le code reste dans l'interface, le rapport garde les résultats)", "Include the code in exports (off: the code stays in the interface, the report keeps the results)"),
    S + "pv_title": ("Titre du rapport", "Report title"), S + "pv_body": ("Les résultats montrent une hausse nette des ventes.", "The results show a clear rise in sales."),
    S + "pv_link": ("lien", "link"), S + "pv_quote": ("« Une citation mise en valeur. »", "“A highlighted quote.”"), S + "pv_mono": ("valeur = 3.14", "value = 3.14"),
    S + "hint": ("Comme dans Jupyter, une cellule Markdown accepte aussi du HTML, repris à l'identique à l'écran, en PDF et en Word : "
                 "<span style=\"color:#c62828\">texte coloré</span>, <font color=\"navy\" face=\"DejaVu Serif\" size=\"5\">police et taille</font>, <mark>surligné</mark>, <u>souligné</u>, "
                 "<sub>indice</sub>, <sup>exposant</sup>, <center>centré</center>, <div style=\"text-align:right\">à droite</div>, <a href=\"https://…\">lien</a>, "
                 "<img src=\"figure.png\"> (image à côté du notebook ou en data:image). Dans un bloc HTML, le Markdown n'est pas interprété : utilisez <b>, <i>, <code>.",
                 "As in Jupyter, a Markdown cell also accepts HTML, kept as is on screen, in PDF and in Word: "
                 "<span style=\"color:#c62828\">coloured text</span>, <font color=\"navy\" face=\"DejaVu Serif\" size=\"5\">font and size</font>, <mark>highlighted</mark>, <u>underlined</u>, "
                 "<sub>subscript</sub>, <sup>superscript</sup>, <center>centred</center>, <div style=\"text-align:right\">right-aligned</div>, <a href=\"https://…\">link</a>, "
                 "<img src=\"figure.png\"> (image next to the notebook or as data:image). Inside an HTML block, Markdown is not interpreted: use <b>, <i>, <code>."),
    S + "apply": ("Appliquer", "Apply"), S + "cancel": ("Annuler", "Cancel"),
}

if __name__ == "__main__":
    base.ICONS.update(ICONS); base._icons()
    for i, code in enumerate(("fr", "en")):
        e = {f"ui_icons.py:{k}": v[1 + i] for k, v in ICONS.items()}
        e.update({k: v[i] for k, v in TEXTS.items()})
        base._write(code, e)
    print("OK")
