"""Nouveau type de champ « colonne » : un bouton menu dont la valeur est choisie parmi celles d'UNE colonne d'une autre table.
Reutilise la configuration de « relation » (relation_vers = table, relation_colonne_source = colonne du menu,
relation_champ_affichage = colonne NOMINALE, exigee mais non utilisee) : aucun nouveau champ de modele.
Les valeurs du menu sont lues a l'ouverture (jamais copiees) : une ligne ajoutee dans la table source apparait seule.
Idempotent. Usage : python3 patchs/champ_colonne.py (depuis la racine du projet)."""
import pathlib

E = pathlib.Path(__file__).resolve().parent.parent / "base_projects/agentgy/engine"


def sub(fichier, ancien, nouveau):
    p = E / fichier
    s = p.read_text(encoding="utf-8")
    if nouveau in s:
        return
    assert ancien in s, f"ancre absente : {fichier} : {ancien[:60]}"
    p.write_text(s.replace(ancien, nouveau, 1), encoding="utf-8")


# 1. Modele : le choix (aucun changement de schema : makemigrations puis migrate, a faire par l'utilisateur).
sub("models/_part_002.py", '(\"id_client\", \"ID client (automatique)\"),',
    '(\"id_client\", \"ID client (automatique)\"),\n'
    '        # `colonne` : menu des valeurs ACTUELLES d\'une colonne d\'une autre table (relation_vers, relation_colonne_source),\n'
    '        # avec sa colonne nominale (relation_champ_affichage, exigee, non utilisee). Valeur stockee = texte ; pour les\n'
    '        # moteurs c\'est un choix unique (encodage_champs), jamais un nombre.\n'
    '        (\"colonne\", \"Colonne (menu des valeurs d\'une colonne)\"),')

# 2. Validation serveur : table + colonne + colonne nominale exigees, distinctes, presentes dans la table choisie.
sub("views/_part_001.py", '''f"(sa valeur est propre à chaque table). Retirez d'abord le partage de cette colonne.")
    return None
''', '''f"(sa valeur est propre à chaque table). Retirez d'abord le partage de cette colonne.")
    return None


def _erreur_colonnes(champs, entreprise):
    """Champ « colonne » : table, colonne du menu et colonne NOMINALE exigées (la nominale n'est pas utilisée : elle
    évite de confondre une colonne de chiffres), distinctes et présentes dans la table choisie, sinon message."""
    for c in champs or []:
        if c.get("type") != "colonne":
            continue
        nom, col = c.get("nom", ""), c.get("relation_colonne_source") or ""
        nominale, tid = c.get("relation_champ_affichage") or "", c.get("relation_vers_id")
        if not (tid and col and nominale):
            return f"« {nom} » : choisissez la table, la colonne du menu et sa colonne nominale (exigée)."
        if col == nominale:
            return f"« {nom} » : la colonne nominale doit être différente de la colonne du menu."
        cible = TableDynamique.objects.filter(id=tid, entreprise=entreprise).first()
        slugs = set(cible.champs.values_list("slug", flat=True)) if cible else set()
        if col not in slugs or nominale not in slugs:
            return f"« {nom} » : colonne introuvable dans la table choisie."
    return None
''')
sub("views/_part_001.py", '''        erreur_constante = _erreur_constantes(champs_initiaux)
        if erreur_constante:
            table.delete()
            return JsonResponse({"erreur": erreur_constante}, status=400)
''', '''        erreur_constante = _erreur_constantes(champs_initiaux) or _erreur_colonnes(champs_initiaux, entreprise)
        if erreur_constante:
            table.delete()
            return JsonResponse({"erreur": erreur_constante}, status=400)
''')
sub("views/_part_002.py", '''_erreur_partage_vers_constante(corps.get("champs"))
''', '''_erreur_partage_vers_constante(corps.get("champs")) \\
        or _erreur_colonnes(corps.get("champs"), entreprise)
''')

# 3. Point d'API : valeurs actuelles de la colonne (lues a chaque ouverture du menu, jamais copiees).
sub("views/_part_008.py", "# ── Accès client anonyme (sans inscription)", '''@login_required
@require_http_methods(["GET"])
def api_valeurs_colonne(request, table_id):
    """Champ « colonne » : valeurs distinctes ACTUELLES de la colonne `colonne` (les plus anciennes d'abord).
    `nominale` est exigée (même contrat que la configuration du champ) mais pas utilisée. Réservé agents/admin,
    comme api_lignes_relation : un client ne lit pas une autre table."""
    _bloque_lecteur = _interdit_lecteur(request)
    if _bloque_lecteur:
        return _bloque_lecteur
    table = get_object_or_404(TableDynamique, id=table_id, entreprise=_entreprise_courante(request))
    col, nominale = request.GET.get("colonne", ""), request.GET.get("nominale", "")
    slugs = set(table.champs.values_list("slug", flat=True))
    if col not in slugs or nominale not in slugs or col == nominale:
        return JsonResponse({"erreur": "Colonne ou colonne nominale introuvable."}, status=400)
    valeurs, vus = [], set()
    for enr in table.enregistrements.order_by("id")[:5000]:
        v = enr.to_dict().get(col)
        if v in (None, "") or str(v) in vus:
            continue
        vus.add(str(v))
        valeurs.append(str(v))
    return JsonResponse({"valeurs": valeurs})


# ── Accès client anonyme (sans inscription)''')
sub("urls.py", '    path("api/tables/<int:table_id>/lignes-relation/", views.api_lignes_relation, name="api_lignes_relation"),\n',
    '    path("api/tables/<int:table_id>/lignes-relation/", views.api_lignes_relation, name="api_lignes_relation"),\n'
    '    path("api/tables/<int:table_id>/valeurs-colonne/", views.api_valeurs_colonne, name="api_valeurs_colonne"),\n')

# 4. Moteurs (regle NOUVEAU TYPE DE CHAMP) : choix unique pour l'encodage IA, chaine pour pandas, categorie ontologie,
#    exclu de la transformation par regex (la valeur doit rester une valeur de la colonne source).
sub("encodage_champs.py", 'TYPES_CHOIX_UNIQUE = ("choix_unique", "couleur")', 'TYPES_CHOIX_UNIQUE = ("choix_unique", "couleur", "colonne")')
sub("metadata.py", '    "duree":            (None,      "chaine HH:MM:SS ou timedelta',
    '    "colonne":          (None,      "chaine : valeur choisie dans une colonne d\'une autre table (str ou None)"),\n'
    '    "duree":            (None,      "chaine HH:MM:SS ou timedelta')
sub("ontologie/_part_001.py", '"horodatage": "automatique", "id_client": "automatique",',
    '"horodatage": "automatique", "id_client": "automatique", "colonne": "relationnel / géo",')
sub("views_transformation.py", '{"relation", "choix_multiple", "formule", "constante", "horodatage", "id_client", "json"}',
    '{"relation", "colonne", "choix_multiple", "formule", "constante", "horodatage", "id_client", "json"}')

# 5. Interface (index_1.js).
J = "static/engine/js/index_1.js"
sub(J, '"barre_progression","relation",\n  "email"', '"barre_progression","relation","colonne",\n  "email"')

# 5a. Configuration de la structure : meme volet que « relation », sans l'option « partagee ».
sub(J, '    relConfig.style.display  = typeSelect.value === "relation" ? "flex" : "none";',
    '    _majConfigRelation(relConfig, typeSelect.value, tableSel, affSel, srcSel);')
# 2e occurrence (ligneStructureChamp) : meme remplacement, donc pas de sub() (son test d'idempotence la sauterait).
_p = E / J
_s = _p.read_text(encoding="utf-8")
_anc = '    relConfig.style.display = typeSelect.value === "relation" ? "flex" : "none";'
_p.write_text(_s.replace(_anc, '    _majConfigRelation(relConfig, typeSelect.value, tableSel, affSel, srcSel);'), encoding="utf-8")
sub(J, '  const isRelation = champ.type === "relation";', '  const isRelation = champ.type === "relation" || champ.type === "colonne";')
sub(J, '  div.querySelector(".structure-supprimer").onclick = () => div.remove();\n  const typeSelect = div.querySelector(".structure-type");',
    '  div.querySelector(".structure-supprimer").onclick = () => div.remove();\n'
    '  if(champ.type === "colonne") div.querySelector(".champ-relation-bidir-lbl").style.display = "none";\n'
    '  const typeSelect = div.querySelector(".structure-type");')
sub(J, '''async function _chargerChampsRelation(tableId, selAff, selSrc, slugAff, slugSrc){
  selAff.innerHTML = `<option value="">— Label affiché —</option>`;
  selSrc.innerHTML = `<option value="">— Valeur copiée —</option>`;''',
    '''// Champ « colonne » : même volet que « relation » ; seuls les intitulés changent (colonne du menu + colonne nominale exigée).
function _majConfigRelation(relConfig, type, tableSel, affSel, srcSel){
  const estCol = type === "colonne";
  relConfig.style.display = (type === "relation" || estCol) ? "flex" : "none";
  const bidir = relConfig.querySelector(".champ-relation-bidir-lbl");
  if(bidir) bidir.style.display = estCol ? "none" : "";
  const cb = relConfig.querySelector(".champ-relation-bidirectionnelle");
  if(estCol && cb) cb.checked = false;
  if(tableSel.value) _chargerChampsRelation(tableSel.value, affSel, srcSel, affSel.value, srcSel.value);
}
async function _chargerChampsRelation(tableId, selAff, selSrc, slugAff, slugSrc){
  const _l = selAff.closest(".ligne-structure, .ligne-champ-modal");
  const _col = !!_l && (_l.querySelector(".structure-type, .champ-type") || {}).value === "colonne";
  const phAff = _col ? "— Colonne nominale (exigée) —" : "— Label affiché —";
  const phSrc = _col ? "— Colonne du menu —" : "— Valeur copiée —";
  selAff.innerHTML = `<option value="">${phAff}</option>`;
  selSrc.innerHTML = `<option value="">${phSrc}</option>`;''')
sub(J, '  selAff.innerHTML = _champsOptionsHtml(champs, slugAff, "— Label affiché —");\n  selSrc.innerHTML = _champsOptionsHtml(champs, slugSrc, "— Valeur copiée —");',
    '  selAff.innerHTML = _champsOptionsHtml(champs, slugAff, phAff);\n  selSrc.innerHTML = _champsOptionsHtml(champs, slugSrc, phSrc);')

# 5b. Formulaire : le menu (valeurs relues au focus), prerempli en modification.
sub(J, '  if(c.type === "booleen") return `<input type="checkbox" id="champ_${c.slug}" style="width:auto">`;',
    '''  if(c.type === "colonne"){
    setTimeout(() => document.querySelectorAll("select.champ-colonne:not([data-charge])").forEach(_peuplerMenuColonne), 0);
    return `<select id="champ_${c.slug}" class="champ-colonne" data-table-id="${c.relation_vers_id||""}" data-colonne="${escapeHtml(c.relation_colonne_source||"")}" data-nominale="${escapeHtml(c.relation_champ_affichage||"")}" onfocus="_peuplerMenuColonne(this)"><option value="">—</option></select>`;
  }
  if(c.type === "booleen") return `<input type="checkbox" id="champ_${c.slug}" style="width:auto">`;''')
sub(J, '  } else if(c.type === "barre_progression"){\n    el.value = valeur;\n  } else if(c.type === "relation"){',
    '  } else if(c.type === "barre_progression"){\n    el.value = valeur;\n  } else if(c.type === "colonne"){\n'
    '    el.dataset.valeur = valeur; _peuplerMenuColonne(el);\n  } else if(c.type === "relation"){')

# 5c. Grille : la cellule affiche la valeur + « ▾ » ; double-clic / Entree / F2 / « ▾ » ouvrent le menu.
sub(J, 'function valeurCellule(c, v, labelResolu){\n  if(v === null || v === undefined || v === "") return "";',
    'function valeurCellule(c, v, labelResolu){\n'
    '  if(c.type === "colonne") return `${escapeHtml(v === null || v === undefined ? "" : String(v))} <span class="btn-menu-colonne" title="Choisir dans la colonne source" style="cursor:pointer;color:var(--muted);font-size:10px">▾</span>`;\n'
    '  if(v === null || v === undefined || v === "") return "";')
sub(J, '  if(!ligne || !champ || td.querySelector("input.edition-cellule")) return;\n  if(saisie === "="){',
    '  if(!ligne || !champ || td.querySelector("input.edition-cellule")) return;\n'
    '  if(champ.type === "colonne"){ _editerCelluleColonne(td, table, slug, champ, ligne); return; }\n'
    '  if(saisie === "="){')
sub(J, "function _demarrerEditionCellule(td, table, slug, champs, ligneParDispIndex, saisie){", '''// Champ « colonne » : remplit le menu avec les valeurs ACTUELLES de la colonne source (relues a chaque appel :
// une ligne ajoutee dans la table source apparait seule). Garde la valeur deja choisie meme si elle a disparu de la source.
async function _peuplerMenuColonne(sel){
  const d = sel.dataset;
  if(!d.tableId || !d.colonne || !d.nominale) return;
  d.charge = "1";
  try{
    const res = await api(`/api/tables/${d.tableId}/valeurs-colonne/?colonne=${encodeURIComponent(d.colonne)}&nominale=${encodeURIComponent(d.nominale)}`);
    const actuel = d.valeur !== undefined ? d.valeur : sel.value;  // lu APRES l'attente : deux appels concurrents restent coherents
    const vals = (res.valeurs || []).map(String);
    if(actuel && !vals.includes(String(actuel))) vals.push(String(actuel));
    const cle = vals.join("\\u0001");
    if(d.cle !== cle){
      sel.innerHTML = '<option value="">—</option>' + vals.map(v => `<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join("");
      d.cle = cle;
    }
    sel.value = actuel || "";
    delete d.valeur;
  }catch(e){ /* erreur deja notifiee par api() */ }
}
document.addEventListener("click", (ev) => {  // « ▾ » dans une cellule : meme chemin que le double-clic
  const b = ev.target.closest && ev.target.closest(".btn-menu-colonne");
  const td = b && b.closest("td.cellule-editable");
  if(td) td.dispatchEvent(new MouseEvent("dblclick", {bubbles: true}));
});
async function _editerCelluleColonne(td, table, slug, champ, ligne){
  if(td.querySelector(".edition-cellule")) return;
  const original = td.innerHTML, avant = ligne[champ.slug] ?? "";
  const sel = document.createElement("select");
  sel.className = "edition-cellule"; sel.style = "width:100%;padding:3px;font-size:13px";
  Object.assign(sel.dataset, {tableId: champ.relation_vers_id || "", colonne: champ.relation_colonne_source || "",
                              nominale: champ.relation_champ_affichage || "", valeur: String(avant)});
  sel.innerHTML = '<option value="">—</option>';
  td.innerHTML = ""; td.appendChild(sel); sel.focus();
  let fini = false;
  const fermer = async (enregistrer) => {
    if(fini) return; fini = true;
    const nouvelle = sel.value;
    if(enregistrer && String(nouvelle) !== String(avant)){
      try {
        await api(`/api/tables/${table.id}/lignes/${ligne._id}/modifier/`, {method:"POST", body: JSON.stringify({[champ.slug]: nouvelle})});
        if(window.gyGrille) window.gyGrille.memoriser(table, slug, [{ligneId: ligne._id, valeurs: {[champ.slug]: avant}}], "Modification");
        ligne[champ.slug] = nouvelle;
        td.innerHTML = valeurCellule(champ, nouvelle, null) + '<span class="poignee-recopie" title="Glisser pour recopier"></span>';
      } catch(e) { td.innerHTML = original; }
    } else td.innerHTML = original;
    if(window.gyGrille) window.gyGrille.refocaliser();
  };
  sel.addEventListener("change", () => fermer(true));
  sel.addEventListener("blur", () => fermer(true));
  sel.addEventListener("keydown", (ev) => { ev.stopPropagation(); if(ev.key === "Escape"){ ev.preventDefault(); fermer(false); } });
  await _peuplerMenuColonne(sel);
  try { if(!fini && sel.showPicker) sel.showPicker(); } catch(e) { /* menu natif : ouverture au clic suivant */ }
}
function _demarrerEditionCellule(td, table, slug, champs, ligneParDispIndex, saisie){''')
print("OK")
