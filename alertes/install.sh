#!/usr/bin/env bash
# Installe les alertes marches (e-mails Gmail) sur le serveur
set -e
cd ~/bot-trading-fictif && git pull -q
~/venv/bin/pip install -q websocket-client requests
if [ ! -f ~/.alertes.env ]; then
  echo
  echo "=== Configuration (tes reponses restent sur ce serveur) ==="
  read -r -p "Ton adresse Gmail : " GU </dev/tty
  read -r -s -p "Mot de passe d'application Google (16 lettres, rien ne s'affiche, c'est normal) : " GP </dev/tty; echo
  read -r -s -p "Cle API Etherscan (rien ne s'affiche) : " EK </dev/tty; echo
  umask 077
  printf 'GMAIL_USER=%s\nGMAIL_APP_PASSWORD=%s\nETHERSCAN_KEY=%s\n' "$GU" "${GP// /}" "$EK" > ~/.alertes.env
  chmod 600 ~/.alertes.env
fi
echo "=== Envoi d'un e-mail de test ==="
cd ~/bot-trading-fictif/alertes && ~/venv/bin/python alertes.py --test 2>&1 | tail -2
sudo tee /etc/systemd/system/alertes.service >/dev/null <<EOF
[Unit]
Description=Alertes marches par e-mail
After=network-online.target
Wants=network-online.target
[Service]
User=$USER
WorkingDirectory=$HOME/bot-trading-fictif/alertes
ExecStart=$HOME/venv/bin/python -u alertes.py
Restart=always
RestartSec=30
MemoryMax=250M
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable -q --now alertes
sudo systemctl restart alertes
( crontab -l 2>/dev/null | grep -v al-update ; echo "27 4 * * * cd $HOME/bot-trading-fictif && git pull -q && sudo systemctl restart alertes # al-update" ) | crontab -
echo
echo "=== ALERTES LANCEES. Tu peux fermer Termius. ==="
