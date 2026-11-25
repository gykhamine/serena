# 04 — Classes, prototypes et `this`

Les **classes** structurent le code : une classe décrit des objets qui partagent les mêmes données et les mêmes comportements. Dans GNOME Shell, **tout composant d'interface est une classe** (chapitre 12) ; ce chapitre est donc indispensable.

## 1. Une classe
```js
class Compte {
    #solde = 0;                       // champ PRIVÉ (ES2022) : invisible de l'extérieur
    static nombre = 0;                // champ de classe (partagé)

    constructor(titulaire, soldeInitial = 0) {
        this.titulaire = titulaire;   // champ public
        this.#solde = soldeInitial;
        Compte.nombre++;
    }

    get solde() { return this.#solde; }          // lecture : compte.solde

    deposer(montant) {
        if (montant <= 0) throw new RangeError("montant invalide");
        this.#solde += montant;
        return this;                              // permet le chaînage
    }

    static comparer(a, b) { return a.solde - b.solde; }    // méthode de classe

    toString() { return `${this.titulaire} : ${this.#solde}`; }
}

const c = new Compte("Awa", 100);       // new est obligatoire
c.deposer(50).deposer(25);
c.solde;                                // 175
// c.#solde;                          // SyntaxError : champ privé, inaccessible hors de la classe
Compte.comparer(c, new Compte("Paul"));
`${c}`;                                 // "Awa : 175" (toString)
```
| Élément | Rôle |
|---|---|
| `constructor` | initialise l'objet, appelé par `new` |
| `get` / `set` | propriété calculée, lecture / écriture contrôlée |
| `static` | appartient à la **classe**, pas aux instances |
| `#nom` | privé, réellement inaccessible dehors |
| `_nom` | simple **convention** « ne pas toucher » (très répandue dans le code GNOME) |

## 2. Héritage
```js
class Animal {
    constructor(nom) { this.nom = nom; }
    parler() { return `${this.nom} fait du bruit`; }
}

class Chien extends Animal {
    constructor(nom, race) {
        super(nom);                   // OBLIGATOIRE avant tout usage de this
        this.race = race;
    }
    parler() {                        // redéfinition
        return `${super.parler()} : ouaf`;
    }
}

const rex = new Chien("Rex", "berger");
rex.parler();                         // "Rex fait du bruit : ouaf"
rex instanceof Chien;                 // true
rex instanceof Animal;                // true
```
Règle d'or : **préférer la composition à l'héritage** (« a un » plutôt que « est un ») ; pas plus de 2 ou 3 niveaux. L'héritage est cependant **imposé** par GNOME : on hérite de `PanelMenu.Button`, `GObject.Object`, `Extension`…

## 3. Sous le capot : les prototypes
Une classe est un **habillage** de la chaîne de prototypes. Chaque objet pointe vers un **prototype** ; une propriété introuvable est **cherchée plus haut**.
```
rex ──► Chien.prototype ──► Animal.prototype ──► Object.prototype ──► null
```
```js
Object.getPrototypeOf(rex) === Chien.prototype;      // true
typeof Chien;                                         // "function"
Chien.prototype.parler === rex.parler;                // true (les méthodes sont partagées)
```
Les **méthodes** vivent sur le prototype (une seule copie) ; les **champs** vivent sur chaque instance. Modifier `Array.prototype` ou `Object.prototype` (« monkey patching ») est **dangereux** : dans GNOME Shell, cela affecterait **tout le bureau**, il existe un outil dédié (chapitre 13).

## 3 bis. Accesseurs sur objet littéral, `Object.create`
```js
const modele = { dire() { return `Je suis ${this.nom}`; } };
const x = Object.create(modele);       // x hérite de modele
x.nom = "Awa";
x.dire();                              // "Je suis Awa"
```

## 4. `this` en détail
`this` n'est pas déterminé là où la fonction est **écrite**, mais là où elle est **appelée** (sauf les flèches).
```js
class Bouton {
    constructor() { this.clics = 0; }
    clic() { this.clics++; }
}
const b = new Bouton();
b.clic();                          // OK : this = b

const f = b.clic;
f();                               // TypeError : this est undefined (méthode détachée)
```
Trois remèdes :
```js
element.addEventListener("click", () => b.clic());        // 1. envelopper dans une flèche
element.addEventListener("click", b.clic.bind(b));        // 2. bind : fonction liée à b
class Bouton2 {
    clics = 0;
    clic = () => { this.clics++; };                       // 3. champ flèche : this figé à la création
}
```
**C'est LE piège** des rappels : dès qu'on passe `this.methode` en argument, penser `bind` ou flèche.

`call` et `apply` appellent en imposant `this` :
```js
function presenter(salut) { return `${salut}, ${this.nom}`; }
presenter.call({ nom: "Awa" }, "Bonjour");        // "Bonjour, Awa"
presenter.apply({ nom: "Awa" }, ["Salut"]);       // arguments en tableau
```

## 5. Itérateurs et `Symbol.iterator`
Rendre une classe parcourable par `for…of` :
```js
class Pile {
    #elements = [];
    empiler(x) { this.#elements.push(x); return this; }
    *[Symbol.iterator]() {            // générateur : yield produit les valeurs
        for (let i = this.#elements.length - 1; i >= 0; i--) yield this.#elements[i];
    }
}
const p = new Pile().empiler(1).empiler(2).empiler(3);
[...p];                               // [3, 2, 1]
for (const x of p) console.log(x);
```

## 6. Mixins (réutiliser sans héritage multiple)
JavaScript n'a **qu'un** parent par classe. Un mixin est une fonction qui prend une classe et en renvoie une enrichie :
```js
const Evenementiel = (Base) => class extends Base {
    #ecouteurs = new Map();
    on(nom, f) { (this.#ecouteurs.get(nom) ?? this.#ecouteurs.set(nom, []).get(nom)).push(f); return this; }
    emit(nom, ...args) { (this.#ecouteurs.get(nom) ?? []).forEach(f => f(...args)); }
};
class Panier extends Evenementiel(Object) {
    ajouter(x) { this.emit("ajout", x); }
}
new Panier().on("ajout", x => console.log("ajouté", x)).ajouter("pain");
```
Ce motif ressemble beaucoup au **système de signaux** de GObject (chapitre 11).

## 7. Les classes dans GNOME : `GObject.registerClass`
Les classes GNOME doivent être **déclarées au système de types GObject**, sinon `St`, `Clutter` ou `Gtk` ne les reconnaissent pas.
```js
import GObject from 'gi://GObject';

const MonObjet = GObject.registerClass(
class MonObjet extends GObject.Object {
    constructor(props = {}) {
        super(props);
        this._compteur = 0;
    }
    incrementer() { return ++this._compteur; }
});
```
Règles à retenir dès maintenant (détails chapitres 11 et 12) :
- toute classe qui **hérite d'un objet GNOME** s'enveloppe dans `GObject.registerClass(…)` ;
- ensuite on l'utilise avec `new MonObjet()` comme n'importe quelle classe ;
- les classes **purement JavaScript** (sans parent GObject) n'ont **pas** besoin de `registerClass`.

## 8. Quand utiliser une classe ?
| Situation | Choix |
|---|---|
| Données + comportements liés, plusieurs instances | **classe** |
| Une seule instance, juste un regroupement de fonctions | **objet littéral** ou **module** |
| Calcul sans état | **fonction** |
| Composant GNOME (bouton de panneau, extension) | **classe** (imposée) |

## À retenir
- `class` = syntaxe sur les prototypes ; `extends` + `super()` pour l'héritage ; `#champ` pour le privé.
- `this` dépend de **l'appel** : flèche, `bind` ou enveloppe pour les rappels.
- `static` pour ce qui appartient à la classe ; `get`/`set` pour les propriétés contrôlées.
- Sous GNOME : `GObject.registerClass` pour tout héritage d'objet GNOME.

## Exercices
1. Écris `Forme` avec `aire()`, puis `Cercle` et `Rectangle` qui la redéfinissent.
2. Provoque l'erreur `this is undefined` avec une méthode détachée, puis corrige-la de deux façons.
3. Rends une classe `Plage(debut, fin)` parcourable avec `for…of`.
4. Explique pourquoi les méthodes partagées sur le prototype consomment moins de mémoire que des fonctions créées dans le constructeur.
