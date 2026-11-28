// Icônes d'agentgy — FICHIER GÉNÉRÉ par patchs/agentgy_icones.py (carte emoji → icône symbolique Adwaita,
// la même que GSCode). Remplace chaque emoji affiché par l'icône du sprite static/engine/icons/icones.svg,
// y compris dans le contenu ajouté plus tard par le JavaScript (MutationObserver). Les listes déroulantes,
// info-bulles, titres et boîtes natives (alert/confirm) ne peuvent pas contenir d'image : l'emoji y est retiré.
(() => {
  if (window.gyIcones) return;
  const CARTE = /*CARTE*/{};
  const cles = Object.keys(CARTE).sort((a, b) => b.length - a.length)
    .map(k => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!cles.length) return;
  const RE = new RegExp("(" + cles.join("|") + ")\\uFE0F?", "gu");
  const script = document.currentScript;
  const SPRITE = new URL("../icons/icones.svg", script ? script.src : location.href).pathname;
  const NS = "http://www.w3.org/2000/svg";
  const TEXTE_SEUL = new Set(["OPTION", "OPTGROUP", "TITLE", "TEXTAREA"]);
  const IGNORER = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "CODE", "PRE", "svg", "SVG"]);
  const ATTRS = ["title", "placeholder", "aria-label", "alt"];

  const nettoyer = t => t.replace(RE, "").replace(/\s{2,}/g, " ").trim();
  function icone(emoji) {
    const s = document.createElementNS(NS, "svg");
    s.setAttribute("class", "gy-ic");
    s.setAttribute("aria-hidden", "true");
    const u = document.createElementNS(NS, "use");
    u.setAttribute("href", SPRITE + "#" + CARTE[emoji.replace("️", "")]);
    s.appendChild(u);
    return s;
  }
  function traiterTexte(n) {
    const t = n.nodeValue;
    if (!t || !RE.test(t)) return;
    RE.lastIndex = 0;
    const p = n.parentNode;
    if (!p) return;
    if (TEXTE_SEUL.has(p.nodeName)) { n.nodeValue = nettoyer(t); return; }
    if (IGNORER.has(p.nodeName) || p.isContentEditable) return;
    const frag = document.createDocumentFragment();
    let dernier = 0;
    t.replace(RE, (m, e, pos) => {
      if (pos > dernier) frag.appendChild(document.createTextNode(t.slice(dernier, pos)));
      frag.appendChild(icone(e));
      dernier = pos + m.length;
      return m;
    });
    if (dernier < t.length) frag.appendChild(document.createTextNode(t.slice(dernier)));
    p.replaceChild(frag, n);
  }
  function traiterAttributs(el) {
    for (const a of ATTRS) {
      const v = el.getAttribute && el.getAttribute(a);
      if (v && RE.test(v)) { RE.lastIndex = 0; el.setAttribute(a, nettoyer(v)); }
      RE.lastIndex = 0;
    }
  }
  function traiter(racine) {
    if (racine.nodeType === 3) { traiterTexte(racine); return; }
    if (racine.nodeType !== 1 || IGNORER.has(racine.nodeName)) return;
    traiterAttributs(racine);
    const w = document.createTreeWalker(racine, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    const textes = [];
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      if (n.nodeType === 3) textes.push(n); else traiterAttributs(n);
    }
    textes.forEach(traiterTexte);
  }
  let fige = false;
  const obs = new MutationObserver(ms => {
    if (fige) return;
    fige = true;
    for (const m of ms) {
      if (m.type === "characterData") traiterTexte(m.target);
      else if (m.type === "attributes") traiterAttributs(m.target);
      else m.addedNodes.forEach(traiter);
    }
    fige = false;
  });
  function demarrer() {
    document.title = nettoyer(document.title);
    traiter(document.body);
    obs.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  }
  const alerte = window.alert.bind(window), confirmer = window.confirm.bind(window), demander = window.prompt.bind(window);
  window.alert = m => alerte(nettoyer(String(m ?? "")));
  window.confirm = m => confirmer(nettoyer(String(m ?? "")));
  window.prompt = (m, d) => demander(nettoyer(String(m ?? "")), d);
  window.gyIcones = { icone, traiter, carte: CARTE };
  if (document.body) demarrer(); else document.addEventListener("DOMContentLoaded", demarrer);
})();
