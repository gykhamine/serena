# 14 — Synthèse, pièges et projet final

## 1. Le même langage, deux mondes : le grand tableau
| Besoin | Navigateur | GJS / GNOME Shell |
|---|---|---|
| Lancer du code | `<script type="module">` | `gjs -m fichier.js` ; extension chargée par le Shell |
| Journal | `console.log` (onglet Console) | `console.log` (terminal ou `journalctl`) |
| Arbre d'interface | **DOM** (`document`) | **acteurs** Clutter / **St** (`global.stage`, `Main.*`) |
| Sélectionner | `querySelector` | références gardées dans vos objets ; Looking Glass pour explorer |
| Créer un élément | `document.createElement` | `new St.Label({…})` |
| Style | CSS (complet) | `stylesheet.css` (sous-ensemble St) |
| Événement | `addEventListener` | `connect('signal', …)` |
| Retirer un écouteur | `removeEventListener` / `AbortController` | `disconnect(id)` |
| Événement personnalisé | `CustomEvent` / `EventTarget` | signal déclaré dans `registerClass` |
| Propriété observable | `MutationObserver`, `Proxy` | `notify::propriete` |
| Minuteur | `setTimeout` / `setInterval` | `GLib.timeout_add` + `Source.remove` |
| Annulation | `AbortController` | `Gio.Cancellable` |
| Réseau | `fetch` | `Soup.Session` |
| Stockage | `localStorage`, IndexedDB | **GSettings**, `Gio.File` |
| Tâche lourde | `Worker` | `Gio.Subprocess` |
| Composant réutilisable | Web Component, classe | classe `GObject.registerClass` |
| Cycle de vie | `connectedCallback` / `disconnectedCallback` | `enable()` / `disable()`, `destroy()` |
| Débogage | outils développeur | `journalctl`, Looking Glass |
| Distribution | site web | extensions.gnome.org (`gnome-extensions pack`) |

## 2. Les dix règles de fond (valables partout)
1. `const` par défaut ; `let` si nécessaire ; jamais `var`.
2. `===` toujours ; connaître les valeurs « fausses » ; `??` et `?.`.
3. **Un fil, une boucle** : ne jamais bloquer.
4. `async`/`await` + `try/catch` ; `Promise.all` pour le parallèle ; jamais de promesse oubliée.
5. Valider **aux frontières** (saisie, fichier, réseau, D-Bus, JSON).
6. Ne jamais avaler une erreur en silence.
7. Séparer **logique pure** et **interface**.
8. Tout abonnement a son **désabonnement** ; toute ressource sa **libération**.
9. Ne jamais construire de commande ou de HTML en collant du texte non fiable.
10. Mesurer avant d'optimiser ; lire la documentation **de la version utilisée**.

## 3. Catalogue des pièges
| Piège | Où | Symptôme | Remède |
|---|---|---|---|
| `this` perdu dans un rappel | partout | `undefined`/`this.x` échoue | flèche, `bind` |
| `var` dans une boucle | partout | toutes les closures voient la dernière valeur | `let` |
| `sort()` sur des nombres | partout | ordre alphabétique | comparateur |
| `forEach` + `await` | partout | l'`await` n'attend rien | `for…of` ou `Promise.all` |
| `fetch` sans `ok` | navigateur | 404 traité comme succès | tester `reponse.ok` |
| `innerHTML` avec données externes | navigateur | **XSS** | `textContent`, `createElement` |
| Secret dans le code client | navigateur | fuite | secrets côté serveur uniquement |
| Écouteurs en double | navigateur | action exécutée N fois | délégation, `AbortController` |
| Oublier `registerClass` | GNOME | échec à l'instanciation | envelopper la classe |
| `Gtk` importé dans `extension.js` | Shell | le Shell se bloque ou refuse | réserver à `prefs.js` |
| Signal non déconnecté | GNOME | fuite, rappel sur objet mort | `disconnect` à `disable()` |
| Minuteur non retiré | GNOME | exécution après désactivation | `GLib.Source.remove` |
| Opération synchrone | Shell | **bureau figé** | `*_async`, `Gio.Subprocess` |
| Wayland : attendre un rechargement | Shell | rien ne change | se reconnecter ou Shell imbriqué |
| `shell-version` incomplète | Shell | `OUT OF DATE` | ajouter la version testée |
| Méthode privée du Shell qui disparaît | Shell | casse après mise à jour | tester la présence, relire le code |
| `require`/`process` (Node) | partout | `ReferenceError` | ces API n'existent pas ici |

## 4. Choisir son terrain
| Si vous voulez… | Alors… |
|---|---|
| Un site ou une application accessible à tous | navigateur (chapitres 07 à 10) |
| Modifier **le bureau** GNOME (barre, raccourcis, fenêtres) | extension Shell (12, 13) |
| Un outil de bureau autonome | application **GTK4 + Adw** en GJS (11), ou un autre langage |
| Automatiser le système | script **GJS** (11) ou autre langage ; pas besoin d'interface |
| Partager la logique | module pur (chapitres 01 à 06) importé des deux côtés |

## 5. Le projet final : « Pulsation » (navigateur + GNOME Shell)
**But** : un petit **minuteur de pauses** réalisé **deux fois** avec la **même logique** : une page web, et une extension GNOME qui affiche le temps restant dans la barre du haut.

### Étape 1 — La logique pure (`lib/minuteur.js`)
Aucun import de `gi://` ni de `document` : elle fonctionne partout.
```js
// lib/minuteur.js
export class Minuteur {
    #restant;
    #duree;
    #actif = false;
    #ecouteurs = new Set();

    constructor(dureeSecondes = 1500) {
        if (!Number.isInteger(dureeSecondes) || dureeSecondes <= 0) {
            throw new RangeError("durée invalide");
        }
        this.#duree = this.#restant = dureeSecondes;
    }

    get restant() { return this.#restant; }
    get actif() { return this.#actif; }

    surChangement(f) {                               // s'abonner ; renvoie une fonction pour se désabonner
        this.#ecouteurs.add(f);
        return () => this.#ecouteurs.delete(f);
    }

    demarrer() { this.#actif = true; this.#notifier(); }
    pause()    { this.#actif = false; this.#notifier(); }
    reinitialiser() { this.#actif = false; this.#restant = this.#duree; this.#notifier(); }

    tic() {                                          // appelé chaque seconde par l'environnement
        if (!this.#actif) return;
        this.#restant = Math.max(0, this.#restant - 1);
        if (this.#restant === 0) this.#actif = false;
        this.#notifier();
    }

    #notifier() { for (const f of this.#ecouteurs) f(this); }
}

export function formater(secondes) {
    const m = String(Math.floor(secondes / 60)).padStart(2, "0");
    const s = String(secondes % 60).padStart(2, "0");
    return `${m}:${s}`;
}
```
Test rapide (Node, hors navigateur et hors GNOME) :
```js
import { Minuteur, formater } from "./lib/minuteur.js";
const m = new Minuteur(3);
m.surChangement((x) => console.log(formater(x.restant), x.actif));
m.demarrer(); m.tic(); m.tic(); m.tic();    // 00:03 true, 00:02 true, 00:01 true, 00:00 false
```

### Étape 2 — Version navigateur
```html
<!-- index.html -->
<!doctype html>
<meta charset="utf-8"><title>Pulsation</title>
<h1 id="temps" aria-live="off">25:00</h1>
<button id="demarrer">Démarrer</button>
<button id="pause">Pause</button>
<button id="raz">Remise à zéro</button>
<script type="module" src="app.js"></script>
```
```js
// app.js
import { Minuteur, formater } from "./lib/minuteur.js";

const minuteur = new Minuteur(1500);
const temps = document.querySelector("#temps");

minuteur.surChangement((m) => {
    temps.textContent = formater(m.restant);
    document.title = `${formater(m.restant)} — Pulsation`;
    if (m.restant === 0 && "Notification" in window && Notification.permission === "granted") {
        new Notification("Pause !");                 // permission demandée au préalable (chapitre 09)
    }
});

document.querySelector("#demarrer").addEventListener("click", () => minuteur.demarrer());
document.querySelector("#pause").addEventListener("click", () => minuteur.pause());
document.querySelector("#raz").addEventListener("click", () => minuteur.reinitialiser());

const id = setInterval(() => minuteur.tic(), 1000);
addEventListener("pagehide", () => clearInterval(id));       // nettoyage
```
La permission de notification se demande sur un **geste de l'utilisateur** (par exemple le clic sur « Démarrer ») avec `Notification.requestPermission()`.

### Étape 3 — Version GNOME Shell
```js
// extension.js
import GObject from 'gi://GObject';
import GLib from 'gi://GLib';
import St from 'gi://St';
import Clutter from 'gi://Clutter';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import { Extension } from 'resource:///org/gnome/shell/extensions/extension.js';

import { Minuteur, formater } from './lib/minuteur.js';          // LA MÊME logique

const Indicateur = GObject.registerClass(
class Indicateur extends PanelMenu.Button {
    _init(minuteur) {
        super._init(0.0, 'Pulsation');
        this._minuteur = minuteur;

        this._label = new St.Label({ text: formater(minuteur.restant), y_align: Clutter.ActorAlign.CENTER });
        this.add_child(this._label);

        const demarrer = new PopupMenu.PopupMenuItem('Démarrer');
        demarrer.connect('activate', () => this._minuteur.demarrer());
        const pause = new PopupMenu.PopupMenuItem('Pause');
        pause.connect('activate', () => this._minuteur.pause());
        const raz = new PopupMenu.PopupMenuItem('Remise à zéro');
        raz.connect('activate', () => this._minuteur.reinitialiser());
        [demarrer, pause, raz].forEach((i) => this.menu.addMenuItem(i));

        this._desabonner = minuteur.surChangement((m) => {
            this._label.set_text(formater(m.restant));
            if (m.restant === 0) Main.notify('Pulsation', 'C\u2019est l\u2019heure de la pause !');
        });
    }

    destroy() {
        this._desabonner?.();
        this._desabonner = null;
        super.destroy();
    }
});

export default class PulsationExtension extends Extension {
    enable() {
        this._minuteur = new Minuteur(1500);
        this._indicateur = new Indicateur(this._minuteur);
        Main.panel.addToStatusArea(this.uuid, this._indicateur);

        this._idTic = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 1, () => {
            this._minuteur.tic();
            return GLib.SOURCE_CONTINUE;
        });
    }

    disable() {
        if (this._idTic) { GLib.Source.remove(this._idTic); this._idTic = 0; }
        this._indicateur?.destroy();
        this._indicateur = null;
        this._minuteur = null;
    }
}
```
`metadata.json` : `uuid` `pulsation@exemple.cg`, `name` « Pulsation », `shell-version` selon votre version (chapitre 12). Le fichier `lib/minuteur.js` est **identique** dans les deux projets : seule la **colle** (affichage, minuteur de l'environnement, notification) change.

### Étape 4 — Améliorations progressives (niveau croissant)
1. **Débutant** : durée choisie par l'utilisateur (champ de formulaire côté web ; clé GSettings côté GNOME).
2. **Intermédiaire** : mémoriser la durée (`localStorage` côté web ; GSettings + `prefs.js` côté GNOME).
3. **Intermédiaire** : alterner travail/pause, avec un compteur de cycles.
4. **Avancé** : raccourci clavier global (`Main.wm.addKeybinding`) pour démarrer/pause ; côté web, `keydown`.
5. **Avancé** : écouter `PrepareForSleep` (D-Bus) pour mettre en pause à la mise en veille.
6. **Avancé** : tests unitaires de `Minuteur` (Vitest ou `node --test`) ; journal sobre ; `gnome-extensions pack`.

## 6. Grille de contrôle du projet
- [ ] La logique est testée **sans** navigateur ni Shell.
- [ ] Le navigateur n'utilise **que** `textContent`, `addEventListener` et un nettoyage à `pagehide`.
- [ ] L'extension crée tout à `enable()` et détruit tout à `disable()` ; 10 cycles d'activation sans résidu.
- [ ] `journalctl -f -o cat /usr/bin/gnome-shell` est **propre**.
- [ ] Aucune opération bloquante ; aucune erreur silencieuse.
- [ ] Les entrées (durée) sont **validées** ; un `RangeError` explicite en cas d'erreur.

## 7. Récapitulatif du cours
| Chapitre | Idée-clé |
|---|---|
| 00 | Un langage (ECMAScript), plusieurs moteurs et API ; Node n'est pas couvert |
| 01 | `const`/`let`, types, `===`, falsy, `??`, `?.`, boucles |
| 02 | Fonctions = valeurs ; portée ; **closures** ; flèches et `this` |
| 03 | Objets/tableaux par **référence** ; destructuration ; `Map`/`Set` ; JSON |
| 04 | Classes, `#privé`, héritage, `this`, `registerClass` annoncé |
| 05 | Modules `import`/`export` (`gi://`, `resource:///`) ; `try/catch` ; valider aux frontières |
| 06 | **Un fil, une boucle** ; Promesses ; `async`/`await` ; `GLib.timeout_add`, `Gio.Cancellable` |
| 07 | Le DOM : sélectionner, modifier, créer ; `textContent` ; état → affichage |
| 08 | Événements : bulle/capture, **délégation**, formulaires, `debounce` |
| 09 | `fetch` (tester `ok`), CORS, stockage, Workers, WebSocket |
| 10 | XSS, CSP, performance, Web Components, outils |
| 11 | GJS : GLib/Gio/GObject ; types ; fichiers ; sous-processus ; Soup ; signaux |
| 12 | Extension Shell : `metadata.json`, `extension.js`, **`enable`/`disable`**, St, CSS |
| 13 | GSettings, `prefs.js`, fenêtres, raccourcis, D-Bus, InjectionManager, débogage, revue |
| 14 | Équivalences, pièges, projet commun navigateur + Shell |

## 8. Pour continuer
- **Langage** : MDN Web Docs (référence JavaScript), *JavaScript.info*, la spécification ECMAScript.
- **GNOME** : **gjs.guide** (guide GJS, extensions, règles de revue), documentation **GNOME Developer** (developer.gnome.org), référence **GJS** et **GTK4/Libadwaita** ; code source de `gnome-shell` pour les API internes.
- **Pratique** : lire le code d'extensions existantes (en particulier celles que vous utilisez), puis écrire les vôtres.

## À retenir
Le **langage** s'apprend **une fois** ; les **environnements** s'apprennent par leurs API. Dans les deux : **événements**, **asynchrone**, **nettoyage**, **validation**. Le reste est de la documentation à lire — **celle de la version que vous utilisez**.

## Exercices finaux
1. Réalise le projet « Pulsation » dans les deux environnements avec la même logique.
2. Ajoute à `Minuteur` un mode « cycles » (25 min de travail / 5 min de pause) et teste-le sans interface.
3. Ajoute à `app.js` la demande de permission de notification au clic sur « Démarrer », puis la mémorisation de la durée dans `localStorage`.
4. Rédige en quelques lignes comment chaque ligne de `enable()` de ton extension est annulée dans `disable()`.
