#!/usr/bin/env bash
# Veille 24h/24 vols, promos, sneakers et montres sur le serveur
set -e
echo "== 1/2 Recuperation =="
export GIT_SSH_COMMAND="ssh -i ~/.ssh/deploy_key -o StrictHostKeyChecking=accept-new"
git -C ~/fastbots fetch -q origin main
git -C ~/fastbots checkout origin/main -- serveur/veille.py
echo "== 2/2 Demarrage =="
sudo tee /etc/systemd/system/veille.service >/dev/null <<EOF
[Unit]
Description=Veille vols, promos, sneakers et montres
After=network-online.target
Wants=network-online.target
[Service]
User=$USER
ExecStart=$HOME/venv/bin/python -u $HOME/fastbots/serveur/veille.py
Restart=always
RestartSec=20
MemoryMax=150M
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable -q --now veille
sudo systemctl restart veille
echo "Premiere lecture des sites (1 minute)..."
sleep 70
journalctl -u veille --no-pager -n 4 -o cat
echo
echo "=== VEILLE LANCEE. Tu vas recevoir un e-mail de confirmation. Tu peux fermer Termius. ==="
