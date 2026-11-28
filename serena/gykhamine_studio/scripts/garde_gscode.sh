#!/usr/bin/env bash
# garde_gscode.sh — relance le service gscode s'il est GELÉ ou si sa chaîne d'automatisation reste bloquée.
# Lancé toutes les 2 min par gscode-garde.timer (installé par installer_demarrage_auto.sh). Ne touche à rien si le service est arrêté
# ou démarré depuis moins de 4 min. Fichiers écrits par automation.py dans $XDG_RUNTIME_DIR :
#   gscode.battement : date du dernier battement de l'interface (toutes les 30 s) — plus de 3 min = gelé ; aucun battement 10 min après
#                      le démarrage = gel au lancement ; aucun fichier = tout premier lancement, on n'y touche pas.
#   gscode.chaine    : « date écart » de la chaîne d'automatisation ; le logiciel relance d'abord lui-même un thread bloqué ; la garde ne
#                      redémarre le service que si, depuis ce démarrage, la chaîne se tait depuis plus de 3 écarts + 10 min (relance interne sans effet).
set -u
D="${XDG_RUNTIME_DIR:-/tmp}"; F="$D/gscode.battement"; C="$D/gscode.chaine"; now=$(date +%s)
[[ "$(systemctl --user is-active gscode.service 2>/dev/null)" == "active" ]] || exit 0
since=$(systemctl --user show gscode.service -p ActiveEnterTimestamp --value 2>/dev/null)
started=$(date -d "${since:-@$now}" +%s 2>/dev/null || echo "$now")
(( now - started < 240 )) && exit 0
if [[ -f "$C" ]]; then
    read -r cdate climit < "$C" 2>/dev/null || true
    cdate=${cdate:-$now}; climit=${climit:-0}
    if (( climit > 0 && cdate >= started && now - cdate > 3 * climit + 600 )); then
        systemctl --user restart gscode.service; exit 0
    fi
fi
[[ -f "$F" ]] || exit 0                         # jamais de battement (premier démarrage, conditions d'utilisation à accepter) : on n'y touche pas
beat=$(cat "$F" 2>/dev/null || echo "$now")
(( now - beat > 180 && beat >= started )) && systemctl --user restart gscode.service     # a battu depuis ce démarrage, puis s'est tu : gelé
(( beat < started && now - started > 600 )) && systemctl --user restart gscode.service   # n'a jamais battu depuis ce démarrage (gel au lancement)
exit 0
