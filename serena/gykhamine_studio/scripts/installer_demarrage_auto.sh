#!/usr/bin/env bash
# installer_demarrage_auto.sh — le logiciel démarre tout seul à l'ouverture de la session et se relance s'il plante OU s'il gèle (service systemd UTILISATEUR).
# Usage : scripts/installer_demarrage_auto.sh [--maintenant] [--sans-veille] [--session-auto] | --retirer | --session-auto-retirer
#   --maintenant  démarre aussi le service tout de suite ;  --sans-veille  désactive la mise en veille automatique de GNOME (PC sur secteur) ;
#   --session-auto  active l'ouverture de session automatique de GDM pour l'utilisateur courant (sudo ; voir activer_session_auto.py ;
#                   sans elle rien ne démarre après une coupure de courant) ;  --session-auto-retirer  la retire.
#   --retirer     supprime le service.
set -euo pipefail
PKGDIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PKG="$(basename "$PKGDIR")"; PARENT="$(dirname "$PKGDIR")"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"; UNIT="$UNIT_DIR/gscode.service"

if [[ "${1:-}" == "--retirer" ]]; then
    systemctl --user disable --now gscode-garde.timer gscode.service 2>/dev/null || true
    rm -f "$UNIT" "$UNIT_DIR/gscode-garde.service" "$UNIT_DIR/gscode-garde.timer"; systemctl --user daemon-reload
    echo "Service gscode retiré."; exit 0
fi

if [[ "${1:-}" == "--session-auto-retirer" ]]; then
    sudo python3 "$PKGDIR/scripts/activer_session_auto.py" --utilisateur "$USER" --retirer; exit $?
fi

mkdir -p "$UNIT_DIR"
cat > "$UNIT" <<UNITE
[Unit]
Description=Serena (gscode)
After=graphical-session.target
PartOf=graphical-session.target

[Service]
WorkingDirectory=$PARENT
Environment=PYTHONPATH=$PARENT
ExecStart=$(command -v python3) -m $PKG.app
Restart=on-failure
RestartSec=10

[Install]
WantedBy=graphical-session.target
UNITE
cat > "$UNIT_DIR/gscode-garde.service" <<UNITE
[Unit]
Description=Garde de gscode (relance si l'interface est gelée)

[Service]
Type=oneshot
ExecStart=$PKGDIR/scripts/garde_gscode.sh
UNITE
cat > "$UNIT_DIR/gscode-garde.timer" <<UNITE
[Unit]
Description=Garde de gscode, toutes les 2 minutes

[Timer]
OnBootSec=5min
OnUnitActiveSec=2min

[Install]
WantedBy=timers.target
UNITE
systemctl --user daemon-reload
systemctl --user enable gscode.service gscode-garde.timer
systemctl --user start gscode-garde.timer
for a in "$@"; do
    [[ "$a" == "--maintenant" ]] && systemctl --user restart gscode.service
    [[ "$a" == "--sans-veille" ]] && gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 'nothing'
    [[ "$a" == "--session-auto" ]] && sudo python3 "$PKGDIR/scripts/activer_session_auto.py" --utilisateur "$USER"
done
echo "Service gscode installé : $UNIT (démarre à l'ouverture de session, relancé 10 s après un plantage)."
if grep -qsiE '^[[:space:]]*AutomaticLogin(Enable)?[[:space:]]*=[[:space:]]*(true|yes|1)' /etc/gdm/custom.conf /etc/gdm3/custom.conf 2>/dev/null; then
    echo "Ouverture de session automatique : OK."
else
    echo "ATTENTION : ouverture de session automatique non détectée — sans elle rien ne démarre après une coupure de courant."
    echo "  Relancer avec --session-auto (sudo), ou GNOME : Paramètres → Système → Utilisateurs → Ouverture de session automatique."
fi
veille=$(gsettings get org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 2>/dev/null || echo "?")
[[ "$veille" == "'nothing'" ]] && echo "Mise en veille sur secteur : désactivée." || echo "ATTENTION : mise en veille sur secteur = $veille — relancer avec --sans-veille."
