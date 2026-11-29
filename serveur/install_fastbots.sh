#!/usr/bin/env bash
# Passe les bots memecoins + Zero Lag 1h en continu sur le serveur
set -e
echo "== 1/3 Outils (pandas, peut prendre 2 minutes) =="
~/venv/bin/pip install -q pandas numpy requests
echo "== 2/3 Copie du projet =="
export GIT_SSH_COMMAND="ssh -i ~/.ssh/deploy_key -o StrictHostKeyChecking=accept-new"
if [ ! -d ~/fastbots/.git ]; then git clone -q git@github.com:SayaJul31/bot-trading-fictif.git ~/fastbots; else git -C ~/fastbots pull -q --rebase -X theirs; fi
git -C ~/fastbots config user.name "bot-serveur"; git -C ~/fastbots config user.email "bot-serveur@users.noreply.github.com"
echo "== 3/3 Demarrage =="
sudo tee /etc/systemd/system/fastbots.service >/dev/null <<EOF
[Unit]
Description=Bots rapides memecoins + Zero Lag 1h (argent fictif)
After=network-online.target
Wants=network-online.target
[Service]
User=$USER
WorkingDirectory=$HOME/fastbots
ExecStart=$HOME/venv/bin/python -u $HOME/fastbots/serveur/fastbots.py
Restart=always
RestartSec=30
MemoryMax=350M
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable -q --now fastbots
sudo systemctl restart fastbots
sleep 60
journalctl -u fastbots --no-pager -n 6 -o cat
echo
echo "=== BOTS RAPIDES LANCES EN CONTINU. Tu peux fermer Termius. ==="
