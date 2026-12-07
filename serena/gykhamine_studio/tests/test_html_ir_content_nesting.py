"""Tests — html_ir.py (arbre de contenu HTML/DTL imbriqué)
=============================================================================
§ 15/09/2026 — dernier morceau du constructeur no-code de templates : le
contenu d'une balise n'est plus un texte opaque mais un arbre récursif
(``ContentNode``, voir html_ir.py). Ces tests couvrent :

  - round-trip EXACT (aucune édition) sur des imbrications complexes —
    éléments HTML imbriqués à profondeur illimitée, blocs Django
    (if/elif/elif/else, for/empty) eux-mêmes imbriqués les uns dans les
    autres et dans des éléments HTML, commentaires HTML et DTL, variables,
    tags Django auto-portés, void/self-closing ;
  - jamais de perte silencieuse (§20/§71, même exigence que pour tous les
    autres *_ir.py du projet) sur du texte mal formé/mal imbriqué :
    balise jamais refermée, endXXX orphelin, branche non autorisée pour
    son bloc (ex. {% empty %} dans un {% if %}) ;
  - qu'une ÉDITION réelle de l'arbre (comme le ferait
    widgets.html_content_editor_widget) se répercute correctement dans le
    texte régénéré — pas seulement un aller-retour sans modification.
"""
from __future__ import annotations

from .. import html_ir as h


def _roundtrip(text: str) -> str:
    return h.render_content(h.parse_content(text))


# ─────────────────────────────────────────────────────────────────────────
# Round-trip exact — imbrications complexes
# ─────────────────────────────────────────────────────────────────────────

def test_simple_nested_elements():
    src = '<div class="card"><h2>Titre</h2><p>Texte</p></div>'
    assert _roundtrip(src) == src


def test_void_and_self_closing_normalized_like_render_element():
    # Même normalisation que render_element ci-dessus dans le même module
    # (espace avant "/>") — pas une perte, une convention de rendu déjà
    # établie pour kind="whole".
    assert _roundtrip('<div><img src="x.png" alt=""><br/></div>') == \
        '<div><img src="x.png" alt=""><br /></div>'


def test_if_else_inside_element():
    src = ('<div>{% if user.is_authenticated %}<p>Salut {{ user.name }}</p>'
           '{% else %}<a href="/login">Connexion</a>{% endif %}</div>')
    assert _roundtrip(src) == src


def test_if_elif_elif_else_flat_branches():
    src = '{% if a %}A{% elif b %}B{% elif c %}C{% else %}D{% endif %}'
    tree = h.parse_content(src)
    block = tree[0]
    assert block.kind == "django_block" and block.tag == "if"
    assert [br.keyword for br in block.branches] == ["elif", "elif", "else"]
    assert h.render_content(tree) == src


def test_for_empty_with_double_nested_for():
    src = ('<ul>{% for cat in categories %}<li>{{ cat.name }}'
           '{% for p in cat.products %}<span>{{ p }}</span>{% endfor %}'
           '</li>{% empty %}<li>Vide</li>{% endfor %}</ul>')
    assert _roundtrip(src) == src


def test_deep_mixed_nesting_four_levels():
    src = ('<section>{% if a %}<div>{% for x in xs %}<span>'
           '{% if x.ok %}<b>{{ x }}</b>{% else %}<i>nope</i>{% endif %}'
           '</span>{% endfor %}</div>{% endif %}</section>')
    assert _roundtrip(src) == src


def test_html_and_dtl_comments_preserved():
    src = '<div><!-- html comment --><p>{# dtl comment #}Texte</p></div>'
    assert _roundtrip(src) == src


def test_self_closing_django_tags_inside_form():
    src = '<form method="post">{% csrf_token %}{% include "frag.html" %}</form>'
    assert _roundtrip(src) == src


def test_with_block():
    src = '{% with total=items|length %}Total: {{ total }}{% endwith %}'
    assert _roundtrip(src) == src


def test_regroup_container_from_catalog_roundtrips():
    # widgets/django_tag_catalog.py propose "regroup" comme conteneur avec
    # {% endregroup %} — html_ir doit pouvoir relire ce que ce catalogue
    # insère (voir le commentaire dans html_ir.py à ce sujet).
    src = '{% regroup people by gender as gender_list %}{{ gender_list }}{% endregroup %}'
    assert _roundtrip(src) == src


def test_same_tag_nested_in_itself():
    # <div> dans <div> dans <div> — la correspondance ouverture/fermeture
    # doit suivre la PILE, pas juste "la prochaine </div> rencontrée".
    src = '<div id="a"><div id="b"><div id="c">fond</div></div></div>'
    assert _roundtrip(src) == src


def test_same_django_block_nested_in_itself():
    src = '{% if a %}{% if b %}{% if c %}profond{% endif %}{% endif %}{% endif %}'
    assert _roundtrip(src) == src


# ─────────────────────────────────────────────────────────────────────────
# Jamais de perte silencieuse — texte mal formé / mal imbriqué
# ─────────────────────────────────────────────────────────────────────────

def test_unclosed_element_falls_back_to_text_without_swallowing_siblings():
    src = '<div><p>ok</p><span>oublié'
    tree = h.parse_content(src)
    assert _roundtrip(src) == src
    # <div> jamais fermé -> son ouverture retombe en texte brut, MAIS
    # <p>ok</p> reste un vrai élément reconnu (pas avalé par le repli).
    kinds = [n.kind for n in tree]
    assert "element" in kinds  # <p>ok</p>
    assert "text" in kinds     # "<div>" et "<span>oublié" en texte brut


def test_orphan_endif_preserved_as_text():
    src = 'texte {% endif %} suite'
    tree = h.parse_content(src)
    assert _roundtrip(src) == src
    assert all(n.kind == "text" for n in tree)


def test_branch_not_allowed_for_this_block_preserved_as_text():
    # {% empty %} n'est une branche valide QUE pour {% for %}, pas {% if %}
    # (html_ir.ALLOWED_BRANCHES, même restriction que
    # django_template_analyzer._ALLOWED_BRANCHES) — jamais perdu.
    src = '{% if a %}X{% empty %}Y{% endif %}'
    assert _roundtrip(src) == src
    block = h.parse_content(src)[0]
    assert block.branches == []  # "empty" non capturé comme branche du if
    texts = "".join(n.text for n in block.children if n.kind == "text")
    assert "{% empty %}" in texts


def test_never_closed_django_block_falls_back_to_text():
    src = 'avant {% if a %}jamais fermé'
    tree = h.parse_content(src)
    assert _roundtrip(src) == src
    assert all(n.kind == "text" for n in tree)


def test_mismatched_closing_tag_preserved():
    src = '<div><span>x</div></span>'
    # </div> ne correspond pas à <span> ouvert juste avant : orpheline à
    # son niveau -> texte brut, mais rien n'est perdu ni ne casse le
    # round-trip global.
    assert _roundtrip(src) == src


# ─────────────────────────────────────────────────────────────────────────
# Une vraie ÉDITION de l'arbre doit changer le texte régénéré (pas
# seulement un aller-retour identique) — simule ce que fait
# widgets.html_content_editor_widget.HtmlContentLevel.
# ─────────────────────────────────────────────────────────────────────────

def test_editing_a_nested_element_attr_reflects_in_render():
    tree = h.parse_content('<div><p>Texte</p></div>')
    p_node = tree[0].children[0]
    assert p_node.kind == "element" and p_node.tag == "p"
    p_node.attrs.append(h.HtmlAttr(name="class", value="intro"))
    assert h.render_content(tree) == '<div><p class="intro">Texte</p></div>'


def test_inserting_a_new_child_into_a_django_block_body():
    tree = h.parse_content('{% if a %}<p>un</p>{% endif %}')
    block = tree[0]
    block.children.append(h.new_element_content_node("p"))
    block.children[-1].children = [h.new_text_node("deux")]
    assert h.render_content(tree) == '{% if a %}<p>un</p><p>deux</p>{% endif %}'


def test_adding_an_else_branch_to_an_if_without_one():
    tree = h.parse_content('{% if a %}oui{% endif %}')
    block = tree[0]
    assert block.branches == []
    block.branches.append(h.DjangoBranch(keyword="else", children=[h.new_text_node("non")]))
    assert h.render_content(tree) == '{% if a %}oui{% else %}non{% endif %}'


def test_removing_a_child_from_a_deeply_nested_level():
    src = '<ul>{% for x in xs %}<li>{{ x }}</li>{% endfor %}</ul>'
    tree = h.parse_content(src)
    for_block = tree[0].children[0]
    li = for_block.children[0]
    assert li.tag == "li"
    li.children.clear()  # supprime {{ x }} du <li>
    assert h.render_content(tree) == '<ul>{% for x in xs %}<li></li>{% endfor %}</ul>'


def test_changing_tag_name_of_a_nested_element():
    tree = h.parse_content('<div><span>x</span></div>')
    span = tree[0].children[0]
    span.tag = "strong"
    assert h.render_content(tree) == '<div><strong>x</strong></div>'
