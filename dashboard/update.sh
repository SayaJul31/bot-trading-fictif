#!/usr/bin/env bash
# Met a jour le tableau de bord, les alertes et Quantum Alpha
set -e
cd ~/bot-trading-fictif && git pull -q
sudo systemctl restart dashboard alertes quantum-alpha
sleep 5
for s in dashboard alertes quantum-alpha fastbots; do echo "$s : $(systemctl is-active $s)"; done
echo
echo "=== TABLEAU DE BORD MIS A JOUR. Rouvre ton icone Mon QG. ==="
