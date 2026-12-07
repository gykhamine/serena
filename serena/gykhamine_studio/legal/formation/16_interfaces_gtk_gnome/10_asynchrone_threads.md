# 10 — Boucle principale, asynchrone et threads

## La règle d'or
Une application GTK tourne dans **une seule boucle principale** (`GLib.MainLoop`), dans **un seul thread**. Cette boucle dessine, lit le clavier, appelle tes gestionnaires. **Si un gestionnaire dure 2 secondes, l'interface est gelée 2 secondes.**

```python
def on_clic(self, bouton):
    time.sleep(5)            # ✗ gèle la fenêtre
    result = requests.get(...)   # ✗ idem (réseau bloquant)
```
Solutions, de la plus simple à la plus lourde :
1. **API asynchrones de GLib/Gio** (`_async` / `_finish`) ;
2. **minuteries et fonctions d'inactivité** (`timeout_add`, `idle_add`) ;
3. **threads**, avec retour sûr vers l'interface ;
4. `asyncio` (selon ta version de PyGObject).

## Minuteries
```python
from gi.repository import GLib

def tic():
    print("tic")
    return GLib.SOURCE_CONTINUE        # True : recommence ; GLib.SOURCE_REMOVE (False) : arrête

self._source = GLib.timeout_add_seconds(1, tic)        # chaque seconde
# GLib.timeout_add(500, f)  : en millisecondes

GLib.source_remove(self._source)                       # pour l'arrêter
```
Oublier de rendre `GLib.SOURCE_REMOVE` (ou renvoyer `None` selon le cas) peut relancer la fonction indéfiniment : retourne **toujours** explicitement un booléen.

## Le modèle `_async` / `_finish` de Gio
Toute opération longue de Gio existe en deux fonctions : une qui **démarre** et prend un rappel, une qui **récupère le résultat**.
```python
from gi.repository import Gio, GLib

def charger(self, chemin):
    fichier = Gio.File.new_for_path(chemin)
    self.annulation = Gio.Cancellable()
    fichier.load_contents_async(self.annulation, self.on_charge)

def on_charge(self, fichier, resultat):
    try:
        ok, contenu, etag = fichier.load_contents_finish(resultat)
    except GLib.Error as e:
        if e.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
            return
        print("Erreur :", e.message)
        return
    self.zone_texte.get_buffer().set_text(contenu.decode("utf-8"))
```
- le rappel s'exécute **dans le thread principal** : tu peux toucher à l'interface ;
- `Gio.Cancellable` permet d'annuler (ex. fermeture de la fenêtre) : `self.annulation.cancel()` ;
- `_finish` lève `GLib.Error` en cas de problème.

### Réseau avec libsoup 3
```python
gi.require_version("Soup", "3.0")
from gi.repository import Soup

session = Soup.Session()
message = Soup.Message.new("GET", "https://example.org")
session.send_and_read_async(message, GLib.PRIORITY_DEFAULT, None, self.on_recu)

def on_recu(self, session, resultat):
    octets = session.send_and_read_finish(resultat)    # GLib.Bytes
    texte = octets.get_data().decode("utf-8")
```

## Threads : calcul long
Pour du calcul pur, utilise un thread, **mais ne touche jamais aux widgets depuis un thread**. Repasse par le thread principal avec `GLib.idle_add`.
```python
import threading
from gi.repository import GLib

def lancer(self, bouton):
    bouton.set_sensitive(False)
    self.barre.pulse()
    threading.Thread(target=self._travail, daemon=True).start()

def _travail(self):                       # exécuté dans un AUTRE thread
    resultat = calcul_long()              # pas de widgets ici
    GLib.idle_add(self._fini, resultat)   # demande au thread principal

def _fini(self, resultat):                # exécuté dans le thread principal
    self.etiquette.set_label(str(resultat))
    self.bouton.set_sensitive(True)
    return GLib.SOURCE_REMOVE             # une seule exécution
```
Garde-fous : désactiver le bouton pendant le travail, prévoir l'annulation, afficher une `Gtk.ProgressBar`/`Adw.Spinner` selon la version, gérer les erreurs dans le thread et les rapporter via `idle_add`.

## `asyncio` et PyGObject
Les versions récentes de PyGObject proposent une intégration d'`asyncio` avec la boucle GLib (module `gi.events`). Elle évolue avec les versions de Python et de PyGObject : lis la documentation de **ta** version avant de l'utiliser. En cas de doute, reste sur `_async/_finish` et les threads.

## En JavaScript (GJS)
GJS utilise `async/await` en transformant les paires `_async/_finish` en promesses :
```js
import Gio from 'gi://Gio';
Gio._promisify(Gio.File.prototype, 'load_contents_async', 'load_contents_finish');

async function charger(chemin) {
    const fichier = Gio.File.new_for_path(chemin);
    const [contenu] = await fichier.load_contents_async(null);
    return new TextDecoder().decode(contenu);
}
```
Pas de threads : on reste sur la boucle principale (README 13 et 15).

## Tableau de choix

| Besoin | Outil |
|---|---|
| Répéter toutes les N secondes | `GLib.timeout_add_seconds` |
| Lire/écrire un fichier, réseau | `Gio` / `Soup` en `_async` |
| Calcul qui dure | thread + `GLib.idle_add` |
| Annuler une opération | `Gio.Cancellable` |
| Subdiviser un long traitement | `GLib.idle_add` par petits morceaux |

## À retenir
Ne **jamais** bloquer la boucle principale. `_async/_finish` d'abord, threads pour le calcul. Les widgets ne se touchent que depuis le thread principal : `GLib.idle_add`. Annuler avec `Cancellable`.

## Exercices
1. Affiche l'heure dans une `Gtk.Label` avec `GLib.timeout_add_seconds`, puis arrête la minuterie à la fermeture.
2. Charge un gros fichier avec `load_contents_async` et affiche-le dans un `Gtk.TextView`.
3. Lance un calcul de 5 secondes dans un thread sans geler la fenêtre.
