# Mission : faire évoluer Agent GY vers une plateforme opérationnelle de données et d'IA inspirée de l'architecture Gotham/Foundry

Tu dois travailler sur le projet Agent GY existant.

## Règle fondamentale

NE PAS RECONSTRUIRE LE PROJET.

Le code, les modèles Django, les tables dynamiques, l'ontologie, les relations, le BI, les calculs, les agents, les permissions, l'audit, les documents et les interfaces existantes constituent la base du système.

Il faut faire évoluer et consolider l'existant.

Ne crée pas un deuxième moteur parallèle.

Avant toute modification :

1. analyser l'architecture existante ;
2. identifier les mécanismes déjà présents ;
3. réutiliser les modèles, services et fonctions existants ;
4. identifier les doublons ;
5. identifier les fonctionnalités déjà partiellement implémentées ;
6. proposer une migration progressive ;
7. ne modifier que ce qui est nécessaire.

---

## OBJECTIF

Faire évoluer Agent GY vers une plateforme opérationnelle de données, dans laquelle les données, leurs relations, la logique métier, les actions, l'IA, les applications et la sécurité utilisent une même couche centrale.

Architecture cible :

```
                         UTILISATEUR
                              │
                              ▼
                           AGENT GY
                              │
                              ▼
                    ┌───────────────────┐
                    │     ONTOLOGIE     │
                    └───────────────────┘
                       │      │      │
                       ▼      ▼      ▼
                    OBJECTS LINKS FUNCTIONS
                       │      │      │
                       └──────┼──────┘
                              ▼
                           ACTIONS
                              │
                   ┌──────────┼──────────┐
                   ▼          ▼          ▼
                DONNÉES     SERVICES   SYSTÈMES
                   │
                   ▼
              APPLICATIONS
                   │
                   ▼
                DJANGO
```

Le principe est :

Data → Objects → Relations → Logic → Actions → Applications → AI

avec :

Security + Audit + Provenance + Events

transversaux à toute la plateforme.

---

## 1. CONSOLIDER L'ONTOLOGIE EXISTANTE

Transformer l'ontologie actuelle en véritable couche centrale.

Elle doit pouvoir représenter :

ObjectType, LinkType, Property, Function, Action, Event, Source

Exemples d'objets : Entreprise, Utilisateur, Client, Agent, Produit, Commande, Document, Projet, Table, Enregistrement, Modèle IA, Dataset.

Chaque objet doit disposer :

- d'un identifiant stable ;
- d'un type ;
- de propriétés ;
- d'une source ;
- d'un statut ;
- d'une date de création ;
- d'une date de modification ;
- d'informations de provenance.

Ne pas remplacer les modèles Django existants inutilement.

L'Ontology doit plutôt devenir une couche logique au-dessus des données existantes.

---

## 2. OBJECTS ET LINKS

Créer un mécanisme générique permettant de représenter :

```
Object A
    │
    └── Link
          │
          ▼
       Object B
```

Exemples :

- Client ──possède──> Commande
- Agent ──gère──> Client
- Commande ──contient──> Produit
- Document ──concerne──> Client
- Agent IA ──utilise──> Dataset
- Calcul ──dépend_de──> Table

Les relations doivent pouvoir être : directes, calculées, dynamiques, temporelles, issues d'une source externe, découvertes par analyse.

Réutiliser le graphe NetworkX existant lorsqu'il est pertinent.

Ne pas créer inutilement un deuxième moteur de graphe.

---

## 3. FUNCTIONS

Créer une couche de fonctions métier réutilisables.

Une fonction doit pouvoir être associée à : ObjectType, LinkType, Application, Agent, Action.

Exemple : `calculer_chiffre_affaires(client)`, `obtenir_commandes(client)`, `calculer_stock(produit)`.

Une fonction doit être : identifiable, versionnable, documentée, contrôlable, appelable par l'agent, traçable.

Les fonctions Python existantes doivent être réutilisées.

---

## 4. ACTIONS

Ajouter une véritable couche "Action".

Une Action représente une opération autorisée sur les objets.

Exemples : CréerClient, ModifierClient, SupprimerClient, AffecterAgent, CréerCommande, ValiderCommande, GénérerDocument, ExporterDonnées, LancerCalcul, ImporterDataset.

Chaque action doit définir : nom, description, objet cible, paramètres, permissions requises, validation, fonction exécutée, résultat, audit, rollback si nécessaire.

Exemple conceptuel :

```
Action:
    ValiderCommande

Input:
    commande_id

Permission:
    commande.validation

Validation:
    commande.status == "pending"

Execution:
    valider_commande()

Result:
    commande.status = "validated"
```

L'agent ne doit jamais pouvoir contourner les contrôles en exécutant arbitrairement du code lorsqu'une Action contrôlée existe.

---

## 5. AGENT GY

Faire évoluer l'agent.

Aujourd'hui, lorsqu'une demande nécessite un calcul, l'agent peut générer du Python. Conserver cette capacité.

Mais ajouter progressivement :

```
Utilisateur
     ↓
Agent
     ↓
Compréhension de l'intention
     ↓
Recherche Ontology
     ↓
Objects
     ↓
Links
     ↓
Functions
     ↓
Actions
     ↓
Résultat
```

L'agent doit pouvoir comprendre :

« Montre-moi les clients de l'entreprise X qui ont passé une commande supérieure à Y. »

et construire une opération à partir de : Entreprise → Clients → Commandes → filtre → résultat.

Il ne doit pas être obligé de connaître directement les tables SQL.

---

## 6. PYTHON RESTE DISPONIBLE

Ne pas supprimer le système actuel de génération/exécution Python. Il devient une capacité avancée.

Deux chemins doivent exister :

```
Demande
  │
  ├── opération connue
  │        ↓
  │      Action
  │
  └── analyse complexe
           ↓
        Python/IA
           ↓
        Sandbox
```

Cela permet de conserver la puissance actuelle d'Agent GY.

---

## 7. PROVENANCE / LINEAGE

Ajouter une provenance complète.

Pour toute donnée importante, pouvoir répondre : D'où vient cette donnée ? Qui l'a créée ? Quand ? Depuis quelle source ? Quelle transformation ? Quel calcul ? Quelle fonction ? Quel modèle IA ? Quel agent ? Quel document ?

Exemple :

```
Source CSV → Import → TableDynamique → Transformation → Calcul → KPI → Dashboard → Rapport PDF
```

Conserver cet historique. Le lineage doit être exploitable par l'interface et par l'agent.

---

## 8. EVENTS

Ajouter un système d'événements.

Exemples : ObjectCreated, ObjectUpdated, ObjectDeleted, LinkCreated, ActionExecuted, CalculationCompleted, DocumentGenerated, DatasetImported, AgentExecuted.

Utiliser les mécanismes déjà disponibles dans le projet : Django signals, Celery, Channels, WebSocket, transactions.

Ne pas introduire une infrastructure inutile si les composants existants suffisent.

Objectif :

```
Modification → Event → Ontology → Applications → Agent
```

---

## 9. SÉCURITÉ FINE

Faire évoluer les permissions existantes.

Passer progressivement de :

```
Utilisateur → Table
```

à :

```
Utilisateur
    ↓
Entreprise
    ↓
Objet
    ↓
Relation
    ↓
Champ
    ↓
Action
```

Une permission doit pouvoir déterminer : qui peut faire quoi sur quel objet dans quelle entreprise dans quel contexte.

Toutes les Actions doivent passer par ce système. L'agent doit être soumis exactement aux mêmes permissions que l'utilisateur.

---

## 10. APPLICATIONS OBJECT-CENTRIC

Faire évoluer les interfaces Django.

Une application ne devrait pas être obligée de manipuler directement les tables lorsqu'elle peut manipuler l'Ontology.

Exemple :

```
Application Client
       ↓
Client Object
       ├── commandes
       ├── documents
       ├── agents
       ├── paiements
       └── événements
```

L'interface doit pouvoir afficher : propriétés, relations, historique, actions disponibles, calculs, documents, provenance, activités.

---

## 11. TABLES DYNAMIQUES

Conserver le système actuel. Mais établir clairement la séparation :

```
TableDynamique → Stockage → Ontology → Objects / Links → Applications / BI / Agent
```

Une table reste une structure de données. L'Ontology représente ce que ces données signifient.

Ne pas transformer toutes les tables en objets physiques supplémentaires si ce n'est pas nécessaire.

---

## 12. BI ET CALCULS

Conserver : TableCalcul, LigneCalcul, Formules, KPI, Graphiques, DashboardBI — mais les rendre utilisables depuis l'Ontology.

Exemple :

```
Client → Commandes → Fonction chiffre_affaires() → KPI → Dashboard
```

Le même calcul doit pouvoir être utilisé par : Django, BI, agent, rapport, API.

Éviter les implémentations multiples d'une même logique.

---

## 13. AUDIT

Renforcer "JournalAudit".

Toute opération importante doit produire : acteur, type d'acteur, objet, action, ancienne valeur, nouvelle valeur, date, source, IP/session si disponible, agent utilisé, fonction utilisée, résultat.

L'audit doit également couvrir les actions exécutées par l'IA.

---

## 14. ARCHITECTURE CIBLE

```
                   ┌──────────────┐
                   │ UTILISATEUR  │
                   └──────┬───────┘
                          │
                   ┌──────▼───────┐
                   │   AGENT GY   │
                   └──────┬───────┘
                          │
              ┌───────────▼───────────┐
              │       ONTOLOGY        │
              │                       │
              │ Objects               │
              │ Links                 │
              │ Properties            │
              │ Functions             │
              │ Actions               │
              │ Events                │
              └───────────┬───────────┘
                          │
          ┌───────────────┼────────────────┐
          │               │                │
          ▼               ▼                ▼
       DONNÉES         LOGIQUE          ACTIONS
          │               │                │
          ▼               ▼                ▼
      SQL/NoSQL       Python/BI       Services/API
          │               │                │
          └───────────────┼────────────────┘
                          ▼
                    APPLICATIONS
                          │
                          ▼
                       DJANGO

        ┌─────────────────────────────────────┐
        │ SECURITY / AUDIT / LINEAGE / EVENTS │
        └─────────────────────────────────────┘
```

---

## 15. CONTRAINTES ABSOLUES

Ne pas :

- réécrire tout le projet ;
- remplacer Django ;
- remplacer PostgreSQL sans nécessité ;
- remplacer NetworkX sans nécessité ;
- créer une deuxième architecture parallèle ;
- supprimer les fonctionnalités existantes ;
- casser les API existantes ;
- casser les interfaces existantes ;
- dupliquer les modèles ;
- faire dépendre toutes les fonctionnalités de l'IA ;
- permettre à l'IA de contourner les permissions.

Privilégier : extension → adaptation → migration → compatibilité → consolidation.

---

## 16. MÉTHODE DE TRAVAIL

Travaille par phases.

- **Phase 1 — Audit** : cartographier models, services, ontology, tables, relations, calculs, BI, agents, permissions, audit, Celery, Channels, API. Identifier ce qui existe déjà.
- **Phase 2 — Core Ontology** : stabiliser ObjectType, LinkType, Property, Function, Action, Event.
- **Phase 3 — Actions + Security** : faire fonctionner les Actions avec les permissions existantes.
- **Phase 4 — Lineage + Events** : ajouter provenance et événements.
- **Phase 5 — Agent** : connecter Agent GY à l'Ontology.
- **Phase 6 — Applications** : faire progressivement utiliser l'Ontology par les interfaces Django.
- **Phase 7 — Migration** : migrer les fonctionnalités existantes sans casser la compatibilité.

---

## CRITÈRE DE RÉUSSITE

À la fin, un développeur doit pouvoir créer :

```
ObjectType : Client

Properties :
    nom
    email
    téléphone

Links :
    commandes
    agent
    entreprise

Functions :
    chiffre_affaires()

Actions :
    modifier()
    affecter_agent()
    générer_rapport()
```

Puis l'agent doit pouvoir utiliser cette définition pour répondre à une demande opérationnelle.

Exemple :

« Donne-moi les clients de cette entreprise dont le chiffre d'affaires dépasse 1 000 000, puis prépare un rapport. »

Le système doit pouvoir :

```
Agent → Ontology → Client Objects → Link → Commandes → Function → chiffre_affaires
→ Filter → Action → générer_rapport → Audit → Résultat
```

sans que l'agent ait besoin de connaître directement la structure interne des tables.

---

## PRINCIPE FINAL

Ne cherche pas à copier Palantir.

Construis l'équivalent conceptuel propre à Agent GY avec les technologies déjà présentes dans le projet.

Le résultat recherché est :

« Agent GY = plateforme opérationnelle où les données deviennent des objets, les objets deviennent des relations, les relations deviennent de la logique, la logique devient des actions, et l'IA peut utiliser tout cela sous contrôle de la sécurité et de l'audit. »

Tout nouveau code doit renforcer cette architecture centrale et non créer une nouvelle architecture concurrente.
