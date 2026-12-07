```text
════════════════════════════════════════════════════════════════════
              BASE D'AUDIT FREELANCE
     Data Science · Automatisation · Intelligence des Données
              À remplir dès le premier contact client
════════════════════════════════════════════════════════════════════

 Client          : ___________________________________________
 Secteur         : ___________________________________________
 Date d'audit    : ___________________________________________
 Version         : ___________________________________________
 Statut          : [ ] Découverte [ ] En cours [ ] Validé


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  SECTION 0 — CONTEXTE & QUALIFICATION DU CLIENT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

 0.1   QUI PREND LA DÉCISION ?
       Interlocuteur principal     : ___________________________
       Poste / rôle                : ___________________________
       Est-il le décisionnaire ?   : [ ] Oui [ ] Non
       Si non, qui l'est ?         : ___________________________

 0.2   MATURITÉ DATA DE L'ORGANISATION
       [ ] Aucune — pas de données structurées, tout est dans
           des têtes ou des emails
       [ ] Basique — fichiers Excel éparpillés, pas de process
       [ ] Intermédiaire — outils en place mais non exploités
       [ ] Avancée — données centralisées, équipe dédiée
       [ ] Experte — pipelines, BI, culture data établie

 0.3   BUDGET & URGENCE
       Budget estimé              : ___________________________
       Niveau d'urgence           : [ ] Faible [ ] Moyen [ ] Fort
       Délai souhaité             : ___________________________
       Avez-vous déjà tenté de résoudre ce problème ?
       [ ] Oui → résultat : _________________________________
       [ ] Non

 0.4   SIGNAUX D'ALERTE (cocher si présents)
       [ ] Le client ne sait pas définir le succès du projet
       [ ] Le budget n'est pas encore validé
       [ ] Plusieurs interlocuteurs avec des avis opposés
       [ ] "On a déjà essayé avec quelqu'un d'autre"
       [ ] Délai irréaliste imposé sans négociation possible
       [ ] Demande de devis avant toute discussion de besoin

       NOTE : 2 signaux cochés = discuter franchement avant
              de proposer quoi que ce soit.
              3+ signaux = risque élevé, tarifer en conséquence.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  SECTION 1 — AUDIT DES DONNÉES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

 1.1   SOURCES DE DONNÉES EXISTANTES
       ┌──────────────────────┬────────────┬────────────┬────────┐
       │ Source               │ Format     │ Fréquence │ Fiable │
       ├──────────────────────┼────────────┼────────────┼────────┤
       │                      │            │            │ O / N │
       │                      │            │            │ O / N │
       │                      │            │            │ O / N │
       │                      │            │            │ O / N │
       │                      │            │            │ O / N │
       └──────────────────────┴────────────┴────────────┴────────┘

 1.2   QUALITÉ DES DONNÉES
       Données manquantes ?        [ ] Oui [ ] Non
       Doublons connus ?           [ ] Oui [ ] Non
       Formats incohérents ?       [ ] Oui [ ] Non
       Données non étiquetées ?    [ ] Oui [ ] Non
       Dernière mise à jour ?      : ___________________________
       Qui est responsable des données aujourd'hui ?


                                                                       audit-base-freelance — page 1/5

       ___________________________________________________________

 1.3   STOCKAGE & ACCÈS
       Où vivent les données ?
       [ ] Excel / Google Sheets   [ ] Base de données SQL
       [ ] Cloud (AWS/GCP/Azure)   [ ] CRM / ERP
       [ ] Fichiers locaux         [ ] API externe
       [ ] Autre : _______________________________________________

       Qui a accès ?              : ___________________________
       Données sensibles / RGPD ? : [ ] Oui [ ] Non
       Si oui, précisions         : ___________________________

 1.4   VOLUME ESTIMÉ
       Nombre de lignes (ordre de grandeur) : __________________
       Nombre de tables / fichiers          : __________________
       Historique disponible (en mois/ans) : __________________

 1.5   QUESTIONS CLÉS À POSER AU CLIENT
       → "Si vous pouviez répondre à une seule question grâce
         à vos données, ce serait laquelle ?"
         Réponse : ____________________________________________

       → "Qu'est-ce qui vous coûte le plus de temps/argent
         aujourd'hui à cause d'un manque de visibilité ?"
         Réponse : ____________________________________________

       → "Avez-vous une intuition sur le problème que vous
         n'arrivez pas à confirmer avec les données ?"
         Réponse : ____________________________________________


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  SECTION 2 — AUDIT DES PROCESSUS À AUTOMATISER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

 2.1   CARTOGRAPHIE DES TÂCHES RÉPÉTITIVES
       ┌──────────────────────┬──────────┬──────────┬───────────┐
       │ Tâche                │ Fréquence│ Temps    │ Priorité │
       │                      │          │ passé    │ Auto.     │
       ├──────────────────────┼──────────┼──────────┼───────────┤
       │                      │          │          │ H / M / L │
       │                      │          │          │ H / M / L │
       │                      │          │          │ H / M / L │
       │                      │          │          │ H / M / L │
       │                      │          │          │ H / M / L │
       └──────────────────────┴──────────┴──────────┴───────────┘
       (H=Haute M=Moyenne L=Faible)

 2.2   CRITÈRES D'AUTOMATISABILITÉ
       Pour chaque tâche identifiée, vérifier :
       [ ] Elle est répétée au moins 1x par semaine
       [ ] Elle suit des règles claires et stables
       [ ] Elle ne nécessite pas de jugement humain complexe
       [ ] Elle prend plus de 30 min par occurrence
       [ ] Les données d'entrée sont accessibles numériquement

       → Seules les tâches répondant à 3+ critères méritent
         d'être automatisées en priorité.

 2.3   OUTILS ACTUELLEMENT UTILISÉS
       [ ] Excel / Google Sheets    [ ] Notion / Airtable
       [ ] Zapier / Make            [ ] Gmail / Outlook
       [ ] Slack / Teams            [ ] Trello / Asana / Jira
       [ ] CRM (lequel ?) : _________________________________
       [ ] ERP (lequel ?) : _________________________________
       [ ] Autre : _________________________________________

       Ces outils ont-ils des API ?   [ ] Oui [ ] Non [ ] NSP
       Existe-t-il déjà des tentatives d'automatisation ?
       [ ] Oui → lesquelles : ________________________________
       [ ] Non

 2.4   PROCESSUS PRIORITAIRE IDENTIFIÉ
       Nom du processus   : ___________________________________


                                                                     audit-base-freelance — page 2/5

       Description courte : ___________________________________
       ___________________________________________________________
       Déclencheur        : ___________________________________
       Entrée(s)          : ___________________________________
       Sortie(s) attendue : ___________________________________
       Acteur(s) impliqué : ___________________________________
       Temps actuel/mois : ___________________________________
       Coût estimé/mois   : ___________________________________

 2.5   ROI ESTIMÉ DE L'AUTOMATISATION
       Temps économisé par mois       : ________ heures
       Coût horaire interne           : ________ €/h
       Économie mensuelle estimée     : ________ €
       Coût du développement estimé : ________ €
       Retour sur investissement      : ________ mois


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  SECTION 3 — AUDIT DATA SCIENCE / ANALYSE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

 3.1   TYPE DE PROBLÈME DATA SCIENCE
       [ ] Analyse descriptive    — "Que s'est-il passé ?"
       [ ] Analyse diagnostique   — "Pourquoi c'est arrivé ?"
       [ ] Analyse prédictive     — "Que va-t-il se passer ?"
       [ ] Analyse prescriptive   — "Que doit-on faire ?"
       [ ] Classification         — catégoriser des éléments
       [ ] Détection d'anomalies — trouver ce qui sort du lot
       [ ] Recommandation         — suggérer la prochaine action
       [ ] NLP / Texte            — analyser du langage

 3.2   VARIABLE CIBLE (ce qu'on cherche à prédire/expliquer)
       Variable cible             : ___________________________
       Type                       : [ ] Numérique [ ] Catégorie
       Disponible dans les données: [ ] Oui [ ] Non
       Fréquence de mise à jour   : ___________________________

 3.3   DÉFINITION DU SUCCÈS
       KPI principal du projet    : ___________________________
       Valeur actuelle (baseline) : ___________________________
       Objectif cible             : ___________________________
       Qui valide les résultats ? : ___________________________
       Comment seront utilisés les résultats ?
       ___________________________________________________________
       ___________________________________________________________

 3.4   CONTRAINTES TECHNIQUES
       Environnement de déploiement : ________________________
       Contraintes de performance   : ________________________
       Fréquence de mise à jour     : ________________________
       Maintenance prévue par qui ? : ________________________

 3.5   LIVRABLES ATTENDUS
       [ ] Rapport d'analyse (PDF / slides)
       [ ] Dashboard interactif
       [ ] Modèle ML déployé (API / script)
       [ ] Pipeline de données automatisé
       [ ] Documentation technique
       [ ] Formation de l'équipe
       [ ] Autre : __________________________________________


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  SECTION 4 — ÉVALUATION DE FAISABILITÉ
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

 4.1   SCORE DE FAISABILITÉ TECHNIQUE
       Coter de 1 (mauvais) à 5 (excellent) :

       Qualité des données disponibles       : _____ / 5
       Accès aux systèmes / API              : _____ / 5
       Clarté du problème à résoudre         : _____ / 5
       Maturité technique du client          : _____ / 5
       Faisabilité dans le délai demandé     : _____ / 5



                                                                     audit-base-freelance — page 3/5

       TOTAL                                 : _____ / 25

       < 10 → Projet à risque élevé. Revoir le périmètre.
       10-17 → Faisable avec des ajustements. Clarifier.
       18-25 → Bonne base. Aller de l'avant.

 4.2   RISQUES IDENTIFIÉS
       ┌──────────────────────┬─────────────┬────────────────────┐
       │ Risque               │ Probabilité │ Plan d'atténuation │
       ├──────────────────────┼─────────────┼────────────────────┤
       │                      │ H / M / L   │                    │
       │                      │ H / M / L   │                    │
       │                      │ H / M / L   │                    │
       └──────────────────────┴─────────────┴────────────────────┘

 4.3   CE QUI N'EST PAS DANS LE PÉRIMÈTRE (à clarifier)
       ___________________________________________________________
       ___________________________________________________________
       ___________________________________________________________


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  SECTION 5 — SYNTHÈSE & PROCHAINES ÉTAPES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

 5.1   PROBLÈME RÉEL IDENTIFIÉ (en 2 phrases max)
       ___________________________________________________________
       ___________________________________________________________

 5.2   SOLUTION PROPOSÉE (en 2 phrases max)
       ___________________________________________________________
       ___________________________________________________________

 5.3   VALEUR DÉLIVRÉE (en 1 phrase — ce que le client gagne)
       ___________________________________________________________

 5.4   DÉCOUPAGE EN PHASES RECOMMANDÉ
       Phase 1 (quick win, < 2 semaines) :
       ___________________________________________________________
       Phase 2 (livrable principal)      :
       ___________________________________________________________
       Phase 3 (optimisation / scale)    :
       ___________________________________________________________

 5.5   PROCHAINES ACTIONS IMMÉDIATES
       ┌────┬──────────────────────────────────┬──────┬─────────┐
       │ N° │ Action                           │ Qui │ Délai    │
       ├────┼──────────────────────────────────┼──────┼─────────┤
       │ 1 │                                   │      │         │
       │ 2 │                                   │      │         │
       │ 3 │                                   │      │         │
       │ 4 │                                   │      │         │
       └────┴──────────────────────────────────┴──────┴─────────┘

 5.6   DÉCISION FINALE
       [ ] GO — Envoyer la proposition commerciale
       [ ] GO conditionnel — Clarifier : ____________________
       [ ] NO GO — Raison : ________________________________
       [ ] À reprendre dans : _____________________________


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  NOTES LIBRES & OBSERVATIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

 ___________________________________________________________________
 ___________________________________________________________________
 ___________________________________________________________________
 ___________________________________________________________________
 ___________________________________________________________________
 ___________________________________________________________________
 ___________________________________________________________________
 ___________________________________________________________________




                                                                       audit-base-freelance — page 4/5

════════════════════════════════════════════════════════════════════
  RAPPELS AVANT DE PROPOSER QUOI QUE CE SOIT
════════════════════════════════════════════════════════════════════

 → Le vrai problème est rarement le problème formulé.
 → Un audit mal fait coûte plus cher qu'un projet annulé.
 → Si tu ne peux pas définir le succès, ne commence pas.
 → La donnée la plus importante : savoir dire NON à temps.

════════════════════════════════════════════════════════════════════




                                                                       audit-base-freelance — page 5/5
```
