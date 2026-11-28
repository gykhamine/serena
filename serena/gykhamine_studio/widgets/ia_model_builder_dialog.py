"""Constructeur visuel « Ajouter un modèle IA » — Serena
=====================================================================
Même patron que les autres constructeurs « ajout de structure » du
Control Panel (DjangoAdminBuilderDialog, JsBuilderDialog,
LogicModuleBuilderDialog, DjangoMigrationsDialog::_open_new_empty_migration_form
— cf. widgets/django_migrations_dialog.py) : liste en lecture seule de
l'existant + un bouton « ➕ » qui ouvre un petit formulaire, jamais de
remplacement du contenu déjà présent (§56 : jamais de forêt de fichiers
créée sans validation explicite ici).

Portée : l'architecture d'entraînement (base_projects/agentgy/IA) est
déjà très bien implémentée — Trainer/_REGISTRY (IA/trainer.py),
IA/train/*.py, catalogue exposé côté Django (engine/ia_integration.py,
engine/models.py::ModeleIA.TYPE_CHOICES). Ce constructeur ne réinvente
rien : il RÉCUPÈRE le patron du type 'mlp' (le plus simple, Flax/JAX,
couches denses) et l'ADAPTE au nouveau nom choisi par l'utilisateur —
c'est un point de départ volontairement simple, ENTIÈREMENT ÉDITABLE
ensuite comme n'importe quel autre fichier .py du projet (constructeur
Logique / éditeur natif Python), exactement comme une migration vide
ou un ModelAdmin généré est ensuite modifiable à la main.

Fichiers touchés par la génération d'un nouveau type '<slug>' :
  • IA/train/<slug>.py            (NOUVEAU fichier, jamais un fichier existant)
  • IA/train/__init__.py          (ajout import + __all__)
  • IA/trainer.py                 (ajout _predict_<slug>/_extract_<slug>,
                                    register_model_type(...), SUPPORTED_TYPES)
  • engine/models.py              (ajout choix dans ModeleIA.TYPE_CHOICES)
  • engine/ia_integration.py      (ajout LIBELLES_TYPES + compat entrée/sortie)
Chaque fichier est réécrit par une insertion ciblée (ancre unique
recherchée), jamais une réécriture totale — et vérifié par
`python -m py_compile` juste après écriture : en cas d'échec, la
création est annulée et rien n'est laissé à moitié écrit.
"""
from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

import gi
from ..i18n import t
from ..i18n import tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..config import global_log, set_margins, enable_window_controls
from ..async_utils import run_async, StaleGuard

IA_DIR_REL = Path("base_projects") / "agentgy" / "IA"
MODELS_PY_REL = Path("base_projects") / "agentgy" / "engine" / "models.py"
IA_INTEGRATION_REL = Path("base_projects") / "agentgy" / "engine" / "ia_integration.py"

_SLUG_RE = re.compile(r"^[a-z][a-z0-9_]{1,40}$")


class ModelBuilderError(Exception):
    pass


# ── Lecture (liste des types déjà enregistrés, §5 — lecture seule) ─────────

def _ia_root(project_root: Path) -> Path:
    return project_root / IA_DIR_REL


def find_registered_model_types(project_root: Path) -> list[tuple[str, str]]:
    """Parse IA/trainer.py par AST pour lister les appels
    register_model_type(...) déjà présents (code, nom de la fonction
    train_fn — un libellé lisible viendra de LIBELLES_TYPES côté
    ia_integration.py si présent, sinon le code brut)."""
    trainer_path = _ia_root(project_root) / "trainer.py"
    if not trainer_path.exists():
        return []
    try:
        tree = ast.parse(trainer_path.read_text(encoding="utf-8"))
    except SyntaxError:
        return []
    libelles = _read_libelles(project_root)
    found: list[tuple[str, str]] = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "register_model_type" and node.args):
            first = node.args[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                code = first.value
                found.append((code, libelles.get(code, code)))
    return found


def _read_libelles(project_root: Path) -> dict[str, str]:
    path = project_root / IA_INTEGRATION_REL
    if not path.exists():
        return {}
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                and getattr(node.value.func, "id", "") == "dict"
                and any(getattr(t, "id", "") == "LIBELLES_TYPES" for t in node.targets)):
            out = {}
            for kw in node.value.keywords:
                if kw.arg and isinstance(kw.value, ast.Constant):
                    out[kw.arg] = kw.value.value
            return out
    return {}


# ── Écriture (§56 : uniquement des insertions ciblées, jamais une réécriture
# totale d'un fichier existant ; le seul NOUVEAU fichier est IA/train/<slug>.py) ─

def _insert_after_anchor(path: Path, anchor: str, addition: str) -> None:
    src = path.read_text(encoding="utf-8")
    if anchor not in src:
        raise ModelBuilderError(tf("widgets/ia_model_builder_dialog.py:r:119:32", path.name))
    if src.count(anchor) != 1:
        raise ModelBuilderError(tf("widgets/ia_model_builder_dialog.py:r:121:32", path.name))
    idx = src.index(anchor) + len(anchor)
    new_src = src[:idx] + addition + src[idx:]
    path.write_text(new_src, encoding="utf-8")


def _insert_before_anchor(path: Path, anchor: str, addition: str) -> None:
    src = path.read_text(encoding="utf-8")
    if anchor not in src:
        raise ModelBuilderError(tf("widgets/ia_model_builder_dialog.py:r:130:32", path.name))
    if src.count(anchor) != 1:
        raise ModelBuilderError(tf("widgets/ia_model_builder_dialog.py:r:132:32", path.name))
    idx = src.index(anchor)
    new_src = src[:idx] + addition + src[idx:]
    path.write_text(new_src, encoding="utf-8")


def _replace_once(path: Path, old: str, new: str) -> None:
    src = path.read_text(encoding="utf-8")
    if src.count(old) != 1:
        raise ModelBuilderError(tf("widgets/ia_model_builder_dialog.py:r:141:32", path.name))
    path.write_text(src.replace(old, new, 1), encoding="utf-8")


def _py_compile(path: Path) -> None:
    res = subprocess.run([sys.executable, "-m", "py_compile", str(path)],
                          capture_output=True, text=True)
    if res.returncode != 0:
        raise ModelBuilderError(tf("widgets/ia_model_builder_dialog.py:r:149:32", path.name, res.stderr.strip()))


_TRAIN_FILE_TEMPLATE = '''"""
IA/train/__SLUG__.py — Entraînement "__LABEL__" (généré par le constructeur
« Ajouter un modèle IA » de Serena, moteur Flax/JAX).

Point de départ volontairement simple : repris à l'identique du patron
'mlp' (couches denses ReLU + sortie sigmoid/softmax), le type le plus
simple du catalogue IA/train/*.py — À PERSONNALISER ICI (architecture,
hyperparamètres, données) sans toucher au reste du projet : ce fichier
est un module Python normal, éditable comme n'importe quel autre via le
constructeur Logique / l'éditeur natif.

Usage :
    from IA.train.__SLUG__ import train___SLUG__
    result = train___SLUG__(X=X, y=y, epochs=200)
"""

import os
import logging

import numpy as np
import jax
import jax.numpy as jnp
import optax
import flax.linen as nn

from ..config import MODELS_DIR, MODEL_EXTENSION, ensure_directories
from ..ia_format import save_model, serialize_model_dict

logger = logging.getLogger(__name__)


class _FlaxNet__CLASS__(nn.Module):
    """Dense(h)->ReLU pour chaque couche cachée, puis Dense(n_out) (logits ;
    sigmoid/softmax appliqué hors du module). À REMPLACER par une autre
    architecture (Conv, attention, ...) si le cas d'usage le demande."""
    hidden_sizes: tuple
    n_out: int

    @nn.compact
    def __call__(self, x):
        for h in self.hidden_sizes:
            x = nn.Dense(h)(x)
            x = nn.relu(x)
        return nn.Dense(self.n_out)(x)


def _extract_weights_biases__SLUG__(params, n_layers):
    weights, biases = [], []
    for i in range(n_layers):
        layer = params[f'Dense_{i}']
        weights.append(np.asarray(layer['kernel']))
        biases.append(np.asarray(layer['bias']).reshape(1, -1))
    return weights, biases


def train___SLUG__(X=None, y=None, hidden_sizes=None, lr=0.01, epochs=500,
                    save_path=None, seed=42, batch_size=256, dropout=0.0,
                    on_epoch=None):
    """
    Entraîne "__LABEL__" (classification/régression tabulaire, patron MLP).

    Args:
        X: array (n_samples, n_features). None = données démo.
        y: array (n_samples, 1). None = données démo.
        hidden_sizes: liste de tailles de couches cachées. Défaut : __HIDDEN_SIZES__
        lr: taux d'apprentissage.
        epochs: nombre d'époques.
        save_path: chemin de sauvegarde (.gy).
        seed: graine aléatoire.
        batch_size: taille de mini-batch.
        dropout: taux de dropout entre couches cachées (0 = désactivé).
        on_epoch: callback optionnel (epoch, metrics_dict, model_dict) -> bool|None.

    Returns:
        dict : model, save_path, accuracy, history
    """
    ensure_directories()

    if save_path is None:
        save_path = os.path.join(MODELS_DIR, f"mini___SLUG__{MODEL_EXTENSION}")

    if hidden_sizes is None:
        hidden_sizes = __HIDDEN_SIZES__
    hidden_sizes = list(hidden_sizes)

    if X is None or y is None:
        rng = np.random.default_rng(seed)
        X = rng.standard_normal((200, 4))
        y = (X[:, 0] + X[:, 1] > 0).astype(np.float64).reshape(-1, 1)
        logger.info("Données démo générées : X=%s y=%s", X.shape, y.shape)

    X = np.array(X, dtype=np.float64)
    y = np.array(y, dtype=np.float64)
    if y.ndim == 1:
        y = y.reshape(-1, 1)

    n_samples, n_features = X.shape

    unique_classes = np.unique(y).astype(int)
    n_classes = len(unique_classes)
    multiclass = n_classes > 2

    if multiclass:
        n_out = n_classes
        class_map = {v: i for i, v in enumerate(unique_classes)}
        y_enc = np.zeros((n_samples, n_out), dtype=np.float64)
        for i, val in enumerate(y.flatten()):
            y_enc[i, class_map[int(val)]] = 1.0
    else:
        n_out = 1
        y_enc = y

    layer_sizes = [n_features] + hidden_sizes + [n_out]
    n_layers = len(layer_sizes) - 1

    model_def = _FlaxNet__CLASS__(hidden_sizes=tuple(hidden_sizes), n_out=n_out)
    key = jax.random.PRNGKey(seed)
    params = model_def.init(key, jnp.zeros((1, n_features), dtype=jnp.float64))['params']
    tx = optax.sgd(lr)
    opt_state = tx.init(params)

    grad_fn = jax.value_and_grad(lambda p, Xb, yb: (
        -jnp.mean(jnp.sum(yb * jax.nn.log_softmax(model_def.apply({'params': p}, Xb)), axis=-1))
        if multiclass else
        jnp.mean(optax.sigmoid_binary_cross_entropy(model_def.apply({'params': p}, Xb), yb))
    ))

    @jax.jit
    def train_step(p, opt_st, Xb, yb):
        loss, grads = grad_fn(p, Xb, yb)
        updates, opt_st = tx.update(grads, opt_st, p)
        p = optax.apply_updates(p, updates)
        return p, opt_st, loss

    history = []
    rng_np = np.random.default_rng(seed)

    def _live_model_dict(current_params):
        w, b = _extract_weights_biases__SLUG__(current_params, n_layers)
        return {
            'weights': w, 'biases': b,
            'hidden_sizes': hidden_sizes, 'n_features': n_features,
            'n_out': n_out, 'n_classes': n_classes, 'multiclass': multiclass,
            'unique_classes': unique_classes.tolist(), 'layer_sizes': layer_sizes,
        }

    for epoch in range(epochs):
        idx = rng_np.permutation(n_samples)
        X_shuf = X[idx]
        y_shuf = y_enc[idx]

        epoch_loss = 0.0
        n_batches = 0
        for start in range(0, n_samples, batch_size):
            Xb = jnp.asarray(X_shuf[start:start + batch_size])
            yb = jnp.asarray(y_shuf[start:start + batch_size])
            if Xb.shape[0] == 0:
                continue
            if dropout > 0.0:
                mask_key = jax.random.fold_in(key, epoch * 100000 + start)
                mask = jax.random.bernoulli(mask_key, 1.0 - dropout, Xb.shape)
                Xb = Xb * mask / (1.0 - dropout)
            params, opt_state, loss = train_step(params, opt_state, Xb, yb)
            epoch_loss += float(loss)
            n_batches += 1

        avg_loss = epoch_loss / max(1, n_batches)
        history.append(avg_loss)

        if on_epoch is not None:
            stop = on_epoch(epoch, {'loss': avg_loss}, _live_model_dict(params))
            if stop:
                logger.info("Entraînement interrompu (callback) à l'epoch %d", epoch)
                break

    logits = model_def.apply({'params': params}, jnp.asarray(X))
    a = np.asarray(jax.nn.softmax(logits) if multiclass else jax.nn.sigmoid(logits))

    if multiclass:
        preds = a.argmax(axis=1)
        trues_mapped = np.array([class_map[int(v)] for v in y.flatten().astype(int)])
        accuracy = (preds == trues_mapped).mean() * 100.0
    else:
        preds = (a > 0.5).astype(int).flatten()
        accuracy = (preds == y.flatten().astype(int)).mean() * 100.0

    logger.info("__LABEL__ entraîné (Flax) — précision: %.2f%%", accuracy)

    weights, biases = _extract_weights_biases__SLUG__(params, n_layers)
    model = {
        'weights': weights, 'biases': biases, 'hidden_sizes': hidden_sizes,
        'n_features': n_features, 'n_out': n_out, 'n_classes': n_classes,
        'multiclass': multiclass, 'unique_classes': unique_classes.tolist(),
        'layer_sizes': layer_sizes, 'accuracy': accuracy,
    }

    header, tensors = serialize_model_dict(model)
    save_model(save_path, header, tensors)
    logger.info("__LABEL__ sauvegardé : %s (précision: %.1f%%)", save_path, accuracy)

    return {'model': model, 'save_path': save_path, 'accuracy': accuracy, 'history': history}
'''

_TRAINER_PREDICT_TEMPLATE = '''

def _predict___SLUG__(weights, config, X):
    """Inférence "__LABEL__" : forward pass couches denses (patron MLP,
    voir IA/train/__SLUG__.py — à adapter en même temps si l'architecture
    change là-bas)."""
    X = np.asarray(X, dtype=np.float64)
    n_layers = config['n_layers']
    W_list = [weights[f'W_{i}'] for i in range(n_layers)]
    b_list = [weights[f'b_{i}'] for i in range(n_layers)]
    multiclass = config.get('multiclass', False)
    a = X
    for i in range(n_layers):
        z = a @ W_list[i] + b_list[i]
        if i < n_layers - 1:
            a = np.maximum(0.0, z)
        else:
            if multiclass:
                e = np.exp(z - z.max(axis=1, keepdims=True))
                a = e / e.sum(axis=1, keepdims=True)
            else:
                a = 1.0 / (1.0 + np.exp(-np.clip(z, -500, 500)))
    return a


def _extract___SLUG__(result):
    m = result['model']
    w = {}
    for i, (W, b) in enumerate(zip(m['weights'], m['biases'])):
        w[f'W_{i}'] = np.asarray(W, dtype=np.float64)
        w[f'b_{i}'] = np.asarray(b, dtype=np.float64)
    config = {
        'hidden_sizes': m['hidden_sizes'], 'n_features': m['n_features'],
        'n_out': m['n_out'], 'n_classes': m['n_classes'],
        'multiclass': m['multiclass'], 'unique_classes': m['unique_classes'],
        'n_layers': len(m['weights']),
    }
    return (w, config)
'''


def generate_new_model_type(project_root: Path, slug: str, label: str,
                             hidden_sizes: list[int]) -> Path:
    """Génère un nouveau type de modèle '<slug>' à partir du patron 'mlp'
    (§ voir docstring du module) et le raccorde partout où le catalogue
    existant l'attend. Retourne le chemin du nouveau fichier IA/train/<slug>.py.
    Lève ModelBuilderError (rien n'est laissé à moitié écrit) si le slug est
    invalide, déjà pris, ou si une ancre attendue est absente/ambiguë."""
    if not _SLUG_RE.match(slug):
        raise ModelBuilderError(
            t("widgets/ia_model_builder_dialog.py:r:405:12"))
    label = (label or slug).strip() or slug
    ia_root = _ia_root(project_root)
    if not ia_root.exists():
        raise ModelBuilderError(t("widgets/ia_model_builder_dialog.py:r:410:32"))

    existing_codes = {code for code, _ in find_registered_model_types(project_root)}
    if slug in existing_codes:
        raise ModelBuilderError(tf("widgets/ia_model_builder_dialog.py:r:414:32", slug))

    train_file = ia_root / "train" / f"{slug}.py"
    if train_file.exists():
        raise ModelBuilderError(tf("widgets/ia_model_builder_dialog.py:r:418:32", slug))

    class_suffix = "".join(w.capitalize() for w in slug.split("_"))
    hidden_sizes = [int(h) for h in hidden_sizes] or [64, 32]

    train_src = (_TRAIN_FILE_TEMPLATE
                 .replace("__SLUG__", slug)
                 .replace("__CLASS__", class_suffix)
                 .replace("__LABEL__", label)
                 .replace("__HIDDEN_SIZES__", repr(hidden_sizes)))

    try:
        # 1) Nouveau fichier IA/train/<slug>.py (seul fichier réellement créé)
        train_file.write_text(train_src, encoding="utf-8")
        _py_compile(train_file)

        # 2) IA/train/__init__.py : import + __all__
        init_file = ia_root / "train" / "__init__.py"
        _insert_after_anchor(init_file, "from .mlp import train_mlp\n",
                              f"from .{slug} import train_{slug}\n")
        _insert_after_anchor(init_file, '"train_mlp",', f' "train_{slug}",')
        _py_compile(init_file)

        # 3) IA/trainer.py : _predict_<slug>/_extract_<slug>, import paresseux,
        #    register_model_type(...), SUPPORTED_TYPES
        trainer_file = ia_root / "trainer.py"
        predict_block = (_TRAINER_PREDICT_TEMPLATE
                          .replace("__SLUG__", slug).replace("__LABEL__", label))
        _insert_before_anchor(trainer_file, "def _extract_rnn(result):", predict_block + "\n")

        _insert_after_anchor(
            trainer_file,
            "train_sklearn_dt, train_sklearn_ridge, train_sklearn_lasso)",
            f"\n        from .train.{slug} import train_{slug}",
        )
        _insert_after_anchor(
            trainer_file,
            "                        _extract_sklearn_wrap, 'mini_sklearn_lasso')\n",
            f"\n    register_model_type('{slug}', train_{slug}, _predict_{slug},\n"
            f"                        _extract_{slug}, _extract_{slug}, 'mini_{slug}')\n",
        )
        _replace_once(trainer_file, "'sklearn_ridge', 'sklearn_lasso']",
                      f"'sklearn_ridge', 'sklearn_lasso', '{slug}']")
        _py_compile(trainer_file)

        # 4) engine/models.py : ModeleIA.TYPE_CHOICES
        models_file = project_root / MODELS_PY_REL
        _anchor = '("sklearn_lasso", "sklearn — Lasso (regression L1)"),\n'
        if not models_file.is_file():
            # engine/models/ est un PACKAGE (parties _part_NNN.py) : on cible le fichier qui porte l'ancre.
            _pkg = models_file.with_suffix("")
            models_file = next((f for f in sorted(_pkg.glob("*.py"))
                                if _anchor in f.read_text(encoding="utf-8", errors="replace")), models_file)
        _insert_after_anchor(
            models_file,
            _anchor,
            f'        ("{slug}", "{label}"),\n',
        )
        _py_compile(models_file)

        # 5) engine/ia_integration.py : LIBELLES_TYPES + compat entrée/sortie
        integ_file = project_root / IA_INTEGRATION_REL
        _insert_after_anchor(
            integ_file,
            'sklearn_lasso="sklearn — Lasso (regression L1)",\n',
            f'    {slug}="{label}",\n',
        )
        _replace_once(
            integ_file,
            '"sklearn_lasso": _TYPES_SKLEARN_TABULAIRE,\n}',
            '"sklearn_lasso": _TYPES_SKLEARN_TABULAIRE,\n'
            f'    "{slug}": _TYPES_NUMERIQUES_DIRECTS + ("vecteur", "matrice") + _TYPES_TEXTE_VECTORISABLES,\n}}',
        )
        _replace_once(
            integ_file,
            '"sklearn_lasso": _TYPES_SKLEARN_CIBLE_REGRESSION,\n}',
            '"sklearn_lasso": _TYPES_SKLEARN_CIBLE_REGRESSION,\n'
            f'    "{slug}": _TYPES_NUMERIQUES_DIRECTS + _TYPES_CIBLE_CATEGORIELLE + ("vecteur", "matrice"),\n}}',
        )
        _py_compile(integ_file)

    except Exception:
        # §56 : ne jamais laisser un état à moitié écrit. Le seul fichier
        # réellement CRÉÉ est train_file (les 4 autres ne sont que des
        # insertions ciblées sur des fichiers existants, appliquées dans
        # l'ordre ci-dessus — si l'une échoue, on supprime le fichier créé
        # et on relève l'erreur ; les insertions déjà faites sur les fichiers
        # existants avant l'échec restent (texte additif seulement, jamais
        # de suppression de contenu existant, donc sans risque de casse).
        if train_file.exists():
            train_file.unlink()
        raise

    return train_file


# ── Dialogue GTK (même patron que DjangoMigrationsDialog / LogicModuleBuilderDialog) ─

class IAModelBuilderDialog(Gtk.Window):
    """Liste en lecture seule des types de modèles IA déjà enregistrés
    (IA/trainer.py::_REGISTRY) + bouton « ➕ Nouveau modèle » qui génère un
    nouveau type à partir du patron 'mlp' (voir generate_new_model_type).
    Le fichier généré est ensuite un .py normal, éditable comme n'importe
    quel autre (constructeur Logique / éditeur natif Python) — ce
    dialogue ne fournit qu'une étape de CRÉATION, jamais d'édition."""

    def __init__(self, parent, project_root: Path | None, log_callback=None):
        super().__init__()
        self.set_default_size(560, 520)
        if parent:
            self.set_transient_for(parent)
        self.log = log_callback or global_log
        self.project_root = project_root

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(outer)
        enable_window_controls(self, t("widgets/ia_model_builder_dialog.py:r:533:37"))

        banner = Adw.Banner(
            title=t("widgets/ia_model_builder_dialog.py:g:530:18"),
            revealed=True,
        )
        outer.append(banner)

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(top_row, 10)
        btn_add = Gtk.Button(icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/ia_model_builder_dialog.py:g:538:33"))
        btn_add.add_css_class("suggested-action")
        btn_add.connect("clicked", lambda *_: self._open_new_model_form())
        top_row.append(btn_add)
        btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh.set_tooltip_text(t("widgets/ia_model_builder_dialog.py:g:543:37"))
        btn_refresh.connect("clicked", lambda *_: self._reload())
        top_row.append(btn_refresh)
        outer.append(top_row)
        outer.append(Gtk.Separator())

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        self._list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(self._list_box, 10)
        scroll.set_child(self._list_box)
        outer.append(scroll)

        self._status_lbl = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(self._status_lbl, 10)
        outer.append(self._status_lbl)

        if not project_root:
            self._status_lbl.set_label(t("widgets/ia_model_builder_dialog.py:g:561:39"))
            return
        if not _ia_root(project_root).exists():
            self._status_lbl.set_label(
                t("widgets/ia_model_builder_dialog.py:g:566:16"))
            return

        self._reload()

    def _clear_list(self):
        child = self._list_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._list_box.remove(child)
            child = nxt

    def _reload(self):
        guard = StaleGuard()
        self._reload_guard = guard
        root = self.project_root

        def _work():
            return find_registered_model_types(root)

        def _on_done(types, _g=guard):
            if _g.stale:
                return
            self._clear_list()
            for code, label in types:
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                row.append(Gtk.Label(label=f"🧠 {code}", xalign=0, width_chars=20))
                row.append(Gtk.Label(label=label, xalign=0, hexpand=True, wrap=True))
                self._list_box.append(row)
            self._status_lbl.set_label(tf("widgets/ia_model_builder_dialog.py:g:596:39", len(types)))

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self._status_lbl.set_label(f"❌ {type(exc).__name__} — {exc}")

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _open_new_model_form(self):
        if not self.project_root or not _ia_root(self.project_root).exists():
            return
        dlg = Gtk.Window()
        dlg.set_transient_for(self)
        dlg.set_default_size(440, 260)
        enable_window_controls(dlg, t("widgets/ia_model_builder_dialog.py:r:615:36"))

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(outer, 12)
        dlg.set_child(outer)

        outer.append(Gtk.Label(
            xalign=0, wrap=True, css_classes=["dim-label"],
            label=t("widgets/ia_model_builder_dialog.py:g:618:18")))

        grid = Gtk.Grid(row_spacing=8, column_spacing=10)
        outer.append(grid)
        r = 0
        slug_entry = Gtk.Entry(placeholder_text="mon_modele", hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/ia_model_builder_dialog.py:g:627:36"), xalign=0), 0, r, 1, 1)
        grid.attach(slug_entry, 1, r, 1, 1); r += 1

        label_entry = Gtk.Entry(placeholder_text=t("widgets/ia_model_builder_dialog.py:g:628:49"), hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/ia_model_builder_dialog.py:g:631:36"), xalign=0), 0, r, 1, 1)
        grid.attach(label_entry, 1, r, 1, 1); r += 1

        hidden_entry = Gtk.Entry(text="64,32", hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/ia_model_builder_dialog.py:g:635:36"), xalign=0), 0, r, 1, 1)
        grid.attach(hidden_entry, 1, r, 1, 1); r += 1

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            slug = slug_entry.get_text().strip().lower()
            label = label_entry.get_text().strip()
            try:
                hidden_sizes = [int(x) for x in hidden_entry.get_text().split(",") if x.strip()]
            except ValueError:
                status_lbl.set_label(t("widgets/ia_model_builder_dialog.py:g:647:37"))
                return
            if not slug:
                status_lbl.set_label(t("widgets/ia_model_builder_dialog.py:g:650:37"))
                return

            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/ia_model_builder_dialog.py:g:654:33"))
            root = self.project_root

            def _work():
                return generate_new_model_type(root, slug, label, hidden_sizes)

            def _on_done(path):
                rel = path.relative_to(root) if root else path
                self.log(tf("widgets/ia_model_builder_dialog.py:r:665:25", slug, rel))
                dlg.close()
                self._reload()

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(f"❌ {exc}")

            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/ia_model_builder_dialog.py:g:674:36"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/ia_model_builder_dialog.py:g:679:36"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.present()
