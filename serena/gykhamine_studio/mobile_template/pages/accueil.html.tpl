<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header id="tete" data-serena-entete>
  <div id="av" hidden><svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><circle cx="12" cy="9" r="4.2"/><path d="M3.5 22c.6-4.8 4.1-7.5 8.5-7.5s7.9 2.7 8.5 7.5z"/></svg><img id="ph" alt="" hidden></div>
  <div id="qui" hidden><b id="qn"></b><span id="qd"></span></div>
  <div id="barre"><button type="button" id="retour" hidden></button><img class="serena" src="/logo.png" alt="Serena"></div>
</header>
<div class="nom serena">@NAME@</div>

<details class="carte" open>
  <summary>Compétences</summary>
  <p>@DESC@</p>
  <!-- Ajouter un bouton : créer actions/nom.py, puis copier une ligne ci-dessous. -->
  <div class="actions" id="boutons">
    <button type="button" data-script="actions/bonjour.py">Dire bonjour</button>
    <button type="button" data-script="actions/infos.py">Voir le projet ouvert</button>
    <button type="button" data-script="actions/recuperer.py">Télécharger un fichier</button>
    <button type="button" data-script="actions/demo_serena.py">Découvrir le module Serena</button>
  </div>
</details>

<details class="carte" open id="suivi" hidden>
  <summary id="statut" role="status"></summary>
  <form id="question" hidden>
    <label id="invite" for="reponse"></label>
    <input id="reponse" type="text" autocomplete="off">
    <button id="envoyer">Envoyer</button>
    <div class="actions">
      <button type="button" id="oui" data-ton="vert">Oui</button>
      <button type="button" id="non" data-ton="rouge">Non</button>
    </div>
  </form>
  <button type="button" id="arreter" data-ton="rouge" hidden>Arrêter</button>
  <div id="lj" role="log"><p id="journal" hidden></p></div>
</details>

<script>
const $ = id => document.getElementById(id);
const serena = message => parent.postMessage(message, "*");
const boutons = [...document.querySelectorAll("[data-script]")];
const libelles = {cours: "En cours…", reussi: "Terminé", echec: "Échec", arrete: "Arrêté", refuse: "Impossible de lancer"};
let question = null;

boutons.forEach(b => b.onclick = () => serena({serena: "lancer", script: b.dataset.script}));
$("arreter").onclick = () => serena({serena: "arreter"});

function repondre(valeur) {
  $("question").hidden = true;
  serena({serena: "repondre", valeur});
}
$("question").onsubmit = e => { e.preventDefault(); if (question.genre !== "oui_non") repondre($("reponse").value); };
$("oui").onclick = () => repondre(question.oui);
$("non").onclick = () => repondre(question.non);

$("retour").onclick = () => serena({serena: "retour"});
serena({serena: "entete"});   // demande à Serena la photo, le prénom et le libellé du retour

addEventListener("message", e => {
  const m = e.data;
  if (e.source === parent && m?.serena === "entete") {
    $("qn").textContent = m.prenom; $("qd").textContent = m.profession;
    $("qui").hidden = !(m.prenom || m.profession);
    $("av").hidden = false;
    if (m.photo) { $("ph").src = m.photo; $("ph").hidden = false; }
    $("retour").textContent = "← " + m.retour; $("retour").hidden = false;
    return;
  }
  if (e.source !== parent || m?.serena !== "etat") return;
  const cours = m.etat === "cours";
  boutons.forEach(b => b.disabled = cours);
  $("arreter").hidden = !cours;
  $("statut").textContent = libelles[m.etat] || m.etat;
  $("suivi").hidden = false;
  $("journal").textContent = m.journal;
  $("journal").hidden = !m.journal;
  $("journal").className = m.etat === "echec" || m.etat === "refuse" ? "err" : "";
  if (!m.demande) { $("question").hidden = true; question = null; return; }
  if (question?.n === m.demande.n) return;   // ne pas effacer la saisie en cours
  question = m.demande;
  const ouiNon = question.genre === "oui_non";
  $("invite").textContent = question.invite;
  $("reponse").value = "";
  $("reponse").type = question.secret ? "password" : "text";
  $("reponse").hidden = $("envoyer").hidden = ouiNon;
  $("oui").hidden = $("non").hidden = !ouiNon;
  $("question").hidden = false;
});
</script>
</body></html>
