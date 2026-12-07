"""Tests — shell_ir.py (éditeur no-code Bash) : aller-retour fidèle + validité bash -n."""
from __future__ import annotations

import shutil
import textwrap


from .. import shell_ir as sh

SRC = textwrap.dedent('''\
    if [ -f "$f" ]; then
        echo "ok"
    elif [ -d "$f" ]; then
        echo dir
    else
        echo "non"
    fi
    for f in *.txt; do
        cat <<EOF2
      texte    brut
    EOF2
        total=$((total + 1))
    done
    while read -r line; do
        echo "$line" | \\
            tr a-z A-Z
    done
    case "$1" in
        start)
            echo go
            ;;
        stop|halt) echo stop ;;
        *)
            echo "?"
            ;;
    esac
    # commentaire
    helper() {
        local x="a
    b"
        echo "$x"
    }
''')


def test_structure_reconnue():
    nodes = sh.parse_block(SRC)
    assert [n.kind for n in nodes] == ["if", "for", "while", "case", "leaf", "func"]
    ifn = nodes[0]
    assert ifn.branches["else"][0].meta.get("elif") is True
    assert [p.header for p in nodes[3].children] == ["start", "stop|halt", "*"]
    # heredoc et continuation restent UNE seule instruction, texte intact
    assert any("texte    brut" in c.text for c in nodes[1].children)
    assert any("tr a-z" in c.text for c in nodes[2].children)


def test_aller_retour_valide_et_stable():
    out = sh.regenerate_source(sh.parse_block(SRC))
    assert "elif [ -d \"$f\" ]; then" in out
    assert "texte    brut" in out
    again = sh.regenerate_source(sh.parse_block(out))
    assert again == out  # idempotent
    if shutil.which("bash"):
        assert sh.syntax_error(out) is None


def test_corps_vide_reste_valide():
    n = sh.new_if()
    n.children = []
    out = sh.regenerate_source([n])
    assert ":" in out
    if shutil.which("bash"):
        assert sh.syntax_error(out) is None


def test_squelettes_valides():
    nodes = [sh.new_if(), sh.new_for(), sh.new_for_c(), sh.new_while(),
             sh.new_until(), sh.new_case(), sh.new_func()]
    out = sh.regenerate_source(nodes)
    if shutil.which("bash"):
        assert sh.syntax_error(out) is None, out
    assert [n.kind for n in sh.parse_block(out)] == [n.kind for n in nodes]


def test_inconnu_conserve_tel_quel(monkeypatch):
    # `if` sans `then` reconnaissable : bloc opaque, jamais perdu
    import types, sys
    stub = types.ModuleType("gykhamine_studio.parser")
    stub._find_shell_block_end = lambda lines, i: len(lines) - 1
    monkeypatch.setitem(sys.modules, "gykhamine_studio.parser", stub)
    src = "if true; then echo a; fi\n"
    nodes = sh.parse_block(src)
    assert [n.kind for n in nodes] == ["leaf"] and nodes[0].text == "if true; then echo a; fi"
    assert sh.regenerate_source(nodes) == src


def test_commande_systeme_backend_shell():
    from .. import callable_operation as co
    op = co.CallableOperation(id="cmd:ls", language=co.LANG_COMMAND, symbol="ls",
                              source_file="/bin/ls", execution_backend=co.BACKEND_SHELL)
    assert op.generate_call({}) == "ls"
    assert op.required_imports == []
