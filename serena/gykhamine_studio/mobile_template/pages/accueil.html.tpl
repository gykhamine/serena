<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{color-scheme:light dark}
body{font-family:system-ui,sans-serif;margin:1em}
button,input{font:inherit;min-height:3em;border-radius:.6em;border:1px solid #8888;padding:0 1em}
input{box-sizing:border-box;width:100%;margin:.4em 0}
#boutons{display:grid;gap:.6em}
pre{white-space:pre-wrap;overflow-wrap:anywhere;border-top:1px solid #8886;padding-top:.8em}
header{display:flex;align-items:center;gap:.5em;margin:-1em -1em 1em;padding:.35em .6em;border-bottom:1px solid #8886}
header img{width:2.5em;height:2.5em;object-fit:contain}#photo{border-radius:50%;object-fit:cover;border:1px solid #8886}
#qui{margin-right:auto;min-width:0;font-size:.8em;line-height:1.25}#qui b,#qui span{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
</style></head>
<body>
<header data-serena-entete>
  <img id="photo" alt="" hidden>
  <div id="qui"><b id="prenom"></b><span id="profession"></span></div>
  <button type="button" id="retour" hidden></button>
  <img src="/logo.png" alt="Serena">
</header>
<h1>@NAME@</h1>
<p>@DESC@</p>

<!-- Ajouter un bouton : créer actions/nom.py, puis copier une ligne ci-dessous. -->
<div id="boutons">
  <button data-script="actions/bonjour.py">Dire bonjour</button>
  <button data-script="actions/infos.py">Voir le projet ouvert</button>
  <button data-script="actions/recuperer.py">Télécharger un fichier</button>
  <button data-script="actions/demo_serena.py">Découvrir le module Serena</button>
</div>

<p id="statut" role="status"></p>
<form id="question" hidden>
  <label id="invite" for="reponse"></label>
  <input id="reponse" autocomplete="off">
  <button id="envoyer">Envoyer</button>
  <button type="button" id="oui">Oui</button>
  <button type="button" id="non">Non</button>
</form>
<button type="button" id="arreter" hidden>Arrêter</button>
<pre id="journal"></pre>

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
    $("prenom").textContent = m.prenom; $("profession").textContent = m.profession;
    if (m.photo) { $("photo").src = m.photo; $("photo").hidden = false; }
    $("retour").textContent = "← " + m.retour; $("retour").hidden = false;
    return;
  }
  if (e.source !== parent || m?.serena !== "etat") return;
  const cours = m.etat === "cours";
  boutons.forEach(b => b.disabled = cours);
  $("arreter").hidden = !cours;
  $("statut").textContent = libelles[m.etat] || m.etat;
  $("journal").textContent = m.journal;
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
