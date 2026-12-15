#!/usr/bin/env bash
# Met a jour le tableau de bord, les alertes et Quantum Alpha
set -e
cd ~/bot-trading-fictif && git pull -q
sudo systemctl restart dashboard alertes quantum-alpha
if systemctl list-unit-files mailwatch.service 2>/dev/null | grep -q mailwatch; then sudo systemctl restart mailwatch; fi
sleep 5
for s in dashboard alertes quantum-alpha fastbots mailwatch; do echo "$s : $(systemctl is-active $s 2>/dev/null)"; done
echo "Version : $(git -C ~/bot-trading-fictif log -1 --format=%cd --date=format:%d/%m-%Hh%M)"
python3 -c "import json,os;p=json.load(open(os.path.expanduser('~/nexus-data/portfolio.json')));print('Portefeuille :', ', '.join(f\"{x['sym']} {x['qty']}\" for x in p.get('pos',[])) or 'vide (ouvre la page une fois)')" 2>/dev/null || echo "Portefeuille : pas encore cree (ouvre la page Portefeuille une fois)"
echo "Lien du site : http://$(curl -s --max-time 5 ifconfig.me || hostname -I | cut -d' ' -f1):8080"
echo
echo "=== TABLEAU DE BORD MIS A JOUR. Rouvre ton icone Mon QG. ==="
