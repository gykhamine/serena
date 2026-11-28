# 00 — La programmation orientée objet (POO) : vue d'ensemble

Langage principal : **Python**. Langages d'appui : **JavaScript** (POO native, par prototypes) et **C** (pas de POO native : on la **simule** avec des structures et des pointeurs de fonctions, ce qui montre ce que fait un langage objet « sous le capot »).

## L'idée
La POO organise un programme en **objets** qui regroupent :
- des **données** (attributs / propriétés / champs),
- des **comportements** (méthodes).

Une **classe** est le plan ; un **objet** (instance) est un exemplaire construit d'après ce plan.

## Les quatre piliers
1. **Encapsulation** : cacher les détails internes, n'exposer qu'une interface claire.
2. **Héritage** : une classe reprend et étend une autre.
3. **Polymorphisme** : des objets différents répondent au même message (même méthode) à leur manière.
4. **Abstraction** : définir *ce que* fait un objet sans dire *comment*.

À cela s'ajoute la **composition** : un objet est construit à partir d'autres objets (souvent préférable à l'héritage).

## Comparatif des trois langages

| Notion | Python | JavaScript | C |
|---|---|---|---|
| Classe | `class` | `class` (sur prototypes) | `struct` + fonctions |
| Constructeur | `__init__` | `constructor` | fonction `xxx_creer()` |
| Instance courante | `self` (explicite) | `this` | pointeur passé en paramètre |
| Privé | convention `_x`, `__x` | `#x` (réellement privé) | type opaque dans le `.h` |
| Héritage | `class B(A)`, multiple | `extends` (simple) | struct imbriquée |
| Polymorphisme | méthodes + duck typing | méthodes + duck typing | pointeurs de fonctions |
| Abstrait | `abc.ABC` | convention / `new.target` | table de fonctions (vtable) |
| Destruction | `__del__` / ramasse-miettes | ramasse-miettes | `free()` manuel |

## Plan des README
01 classes et objets · 02 attributs · 03 méthodes · 04 encapsulation · 05 héritage simple · 06 héritage multiple et MRO · 07 polymorphisme · 08 abstraction · 09 composition, agrégation, association · 10 méthodes spéciales · 11 dataclasses, enum et typage · 12 techniques avancées · 13 identité, copie et cycle de vie · 14 exceptions personnalisées · 15 principes SOLID et patrons de conception · 16 bonnes pratiques et projet final

## Conseil de lecture
Lire dans l'ordre. Les README 01 à 09 forment le noyau ; les suivants approfondissent.
