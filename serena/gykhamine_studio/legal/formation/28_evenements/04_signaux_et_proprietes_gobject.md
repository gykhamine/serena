# 04 — Les signaux et propriétés GObject

## Un autre mécanisme, un autre niveau
Les **signaux GObject** (`clicked`, `notify::label`, `changed`) n'ont **rien à voir** avec les signaux Unix. Ce sont des **appels de fonctions entre objets** d'un même programme : l'objet **émet** un signal, les fonctions **connectées** sont **appelées immédiatement**, dans le même fil. C'est le patron **Observateur**.

```
objet.emit("signal", args)  ──►  fonction 1(objet, args)
                              ──►  fonction 2(objet, args)       (dans l'ordre de connexion)
```
**Pas de file d'attente, pas de thread** : c'est un simple appel de fonctions. Si une fonction connectée est lente, l'émetteur attend.

## S'abonner
```python
bouton = Gtk.Button(label="OK")

def au_clic(bouton):                         # premier paramètre = l'objet émetteur
    print("cliqué", bouton.get_label())

id_signal = bouton.connect("clicked", au_clic)          # renvoie un identifiant
bouton.connect("clicked", lambda b: print("deuxième"))   # plusieurs abonnés possibles

bouton.handler_block(id_signal)           # suspendre temporairement
bouton.handler_unblock(id_signal)
bouton.disconnect(id_signal)              # se désabonner
```
Pour passer des données : `connect("clicked", f, donnee)` → `f(bouton, donnee)`. Préférer une **fonction locale** (fermeture) ou `functools.partial`.

## Propriétés et `notify`
Une **propriété** GObject (`label`, `visible`, `width-request`) émet **automatiquement** un signal `notify::nom` quand sa valeur change.
```python
bouton.connect("notify::label", lambda obj, pspec: print("nouveau texte :", obj.get_label()))
bouton.set_label("Valider")               # → déclenche notify::label
bouton.props.label = "Autre"              # même chose
```
C'est la base de la **réactivité** : modifier l'état suffit pour que ceux qui observent soient avertis (et que GTK redessine).

### Lier deux propriétés
```python
entree = Gtk.Entry()
etiquette = Gtk.Label()
entree.bind_property("text", etiquette, "label", GObject.BindingFlags.SYNC_CREATE)    # recopie automatique

curseur = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
curseur.get_adjustment().bind_property("value", etiquette, "label",
    GObject.BindingFlags.SYNC_CREATE, lambda liaison, v: f"{v:.0f} %")             # avec transformation
```
Plus de « signal puis `set_text` » à écrire à la main.

## Créer ses propres signaux et propriétés (Python)
```python
import gi
from gi.repository import GObject

class Capteur(GObject.Object):
    __gsignals__ = {
        # nom : (quand, type retourné, (types des arguments))
        "seuil-depasse": (GObject.SignalFlags.RUN_FIRST, None, (float,)),
    }

    temperature = GObject.Property(type=float, default=20.0)      # propriété observable

    def mesurer(self, valeur):
        self.temperature = valeur                    # émet « notify::temperature »
        if valeur > 30:
            self.emit("seuil-depasse", valeur)       # émet notre signal

c = Capteur()
c.connect("notify::temperature", lambda o, p: print("température :", o.temperature))
c.connect("seuil-depasse", lambda o, v: print("ALERTE", v))
c.mesurer(25.0)
c.mesurer(35.5)
```
Ou avec le décorateur : `evenement = GObject.Signal(arg_types=(int,))` puis `self.evenement.emit(3)`.

L'application peut ainsi **découpler** ses composants : le capteur **ne connaît pas** l'interface ; l'interface **s'abonne** au capteur.

## Les phases d'émission
Quand un signal est émis, GObject exécute **dans l'ordre** :
1. **RUN_FIRST** : le gestionnaire **par défaut** de la classe (si déclaré ainsi) ;
2. les gestionnaires **connectés** (`connect`) ;
3. **RUN_LAST** : le gestionnaire par défaut de la classe (si déclaré ainsi) ;
4. les gestionnaires connectés par `connect_after`.
Certains signaux **renvoient un booléen** : `True` signifie « j'ai traité, **arrête** la suite » (ex. `close-request`, `key-pressed`).
```python
def fermer(fenetre):
    if modifie:
        demander_confirmation()
        return True              # True : on bloque la fermeture
    return False                 # False : laisser faire
fenetre.connect("close-request", fermer)
```

## Cycle de vie : le piège des fuites
Un `connect` met une **référence** à votre fonction dans l'objet émetteur. Si la fonction est une méthode, l'**objet qui la porte reste vivant** tant que l'émetteur l'est.
```python
class Panneau:
    def __init__(self, capteur):
        self.id = capteur.connect("seuil-depasse", self.alerter)   # capteur → panneau
        self.capteur = capteur
    def detruire(self):
        self.capteur.disconnect(self.id)                           # sinon : fuite
```
Règle : **tout `connect` sur un objet plus durable que soi doit être déconnecté**. Les widgets d'une même fenêtre meurent ensemble (pas de souci) ; un **objet global** ou une **source externe** (fichier, D-Bus) exige un `disconnect` explicite.
Autre piège : **réentrance** — un gestionnaire qui modifie la propriété qu'il observe provoque un nouveau `notify` (boucle infinie) ; on utilise `handler_block` pour l'éviter.

## Version JavaScript (GJS, GNOME Shell)
```js
import GObject from 'gi://GObject';

const Capteur = GObject.registerClass({
    Properties: {
        'temperature': GObject.ParamSpec.double('temperature', null, null,
            GObject.ParamFlags.READWRITE, -100, 100, 20),
    },
    Signals: { 'seuil-depasse': { param_types: [GObject.TYPE_DOUBLE] } },
}, class Capteur extends GObject.Object {
    mesurer(v) {
        this.temperature = v;                          // émet notify::temperature
        if (v > 30) this.emit('seuil-depasse', v);
    }
});

const c = new Capteur();
const id = c.connect('seuil-depasse', (obj, v) => log(`ALERTE ${v}`));
c.mesurer(35);
c.disconnect(id);
```
Même modèle : `connect`, `emit`, `disconnect`, `notify::`. Appris dans l'un, utilisable dans l'autre.

## Observer les signaux d'un widget
`GTK_DEBUG=interactive` (inspecteur) → onglet **Objets** → propriétés en direct. En Python : `GObject.signal_list_names(Gtk.Button)` liste les signaux d'une classe.
```python
print(GObject.signal_list_names(Gtk.Button))        # ('activate', 'clicked', …)
```

## À retenir
Signal GObject = **appel immédiat** de fonctions abonnées, dans le même fil. Propriétés = signaux `notify` automatiques. Se **désabonner** dès que l'abonné est plus court que la source.

## Exercices
1. Crée une classe `Compteur` avec une propriété `valeur` et un signal `dix-atteint`.
2. Lie `valeur` à un `Gtk.Label` avec `bind_property` et une transformation.
3. Provoque une boucle de `notify`, puis corrige-la avec `handler_block`.
