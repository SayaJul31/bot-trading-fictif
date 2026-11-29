#!/usr/bin/env bash
# Installation du bot temps reel (argent FICTIF) sur le serveur Oracle
set -e
echo "== 1/5 Paquets =="
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-venv git >/dev/null
echo "== 2/5 Memoire d'appoint (swap 1 Go) =="
if [ ! -f /swapfile ]; then
  sudo fallocate -l 1G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile >/dev/null && sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi
echo "== 3/5 Code du bot =="
cd ~
if [ -d bot-trading-fictif ]; then git -C bot-trading-fictif pull -q; else git clone -q https://github.com/SayaJul31/bot-trading-fictif.git; fi
python3 -m venv ~/venv
~/venv/bin/pip install -q --upgrade pip
~/venv/bin/pip install -q websockets requests
echo "== 4/5 Cle pour envoyer les resultats sur GitHub =="
mkdir -p ~/.ssh
[ -f ~/.ssh/deploy_key ] || ssh-keygen -t ed25519 -N "" -f ~/.ssh/deploy_key -C bot-live -q
mkdir -p ~/live-data
cd ~/live-data
if [ ! -d .git ]; then git init -q -b live; git remote add origin git@github.com:SayaJul31/bot-trading-fictif.git; fi
git config user.name "bot-live"; git config user.email "bot-live@users.noreply.github.com"
echo "== 5/5 Demarrage automatique =="
sudo tee /etc/systemd/system/bot-live.service >/dev/null <<EOF
[Unit]
Description=Bot flux acheteurs temps reel (argent fictif)
After=network-online.target
Wants=network-online.target
[Service]
User=$USER
WorkingDirectory=$HOME/bot-trading-fictif/live
ExecStart=$HOME/venv/bin/python -u bot_live.py
Restart=always
RestartSec=15
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable -q bot-live
sudo systemctl restart bot-live
( crontab -l 2>/dev/null | grep -v bot-live-update ; echo "17 4 * * * cd $HOME/bot-trading-fictif && git pull -q && sudo systemctl restart bot-live # bot-live-update" ) | crontab -
sleep 20
echo
sudo systemctl --no-pager -n 5 status bot-live | tail -6
echo
echo "=================================================================="
echo " BOT LANCE. Copie la ligne ci-dessous (ssh-ed25519 ...) et"
echo " envoie-la a Claude pour qu'il puisse lire les resultats :"
echo "=================================================================="
cat ~/.ssh/deploy_key.pub
