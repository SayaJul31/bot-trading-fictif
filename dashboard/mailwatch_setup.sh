#!/usr/bin/env bash
# 📬 Réglage de la lecture des mails d'alerte (eBay, Catawiki, Chrono24…) pour Mon QG. Lecture seule.
set -e
cd ~/bot-trading-fictif && git pull -q
mkdir -p ~/nexus-data
echo
echo "=== Lecture des mails d'alerte pour Mon QG ==="
read -r -p "Ton adresse Gmail : " ADDR < /dev/tty
read -r -s -p "Colle le mot de passe d'application (16 lettres, rien ne s'affiche), puis Entree : " PW < /dev/tty
echo
umask 077
printf '%s\n%s\n' "$ADDR" "$PW" > ~/nexus-data/gmail_imap.txt
chmod 600 ~/nexus-data/gmail_imap.txt
unset PW
echo "Test de connexion a Gmail..."
if ! python3 ~/bot-trading-fictif/dashboard/mailwatch.py --once; then
  echo
  echo "!!! Gmail a refuse la connexion. Verifie le mot de passe d'application puis relance cette commande."
  exit 1
fi
sudo tee /etc/systemd/system/mailwatch.service >/dev/null <<UNIT
[Unit]
Description=Mon QG - lecture des mails d'alerte
After=network-online.target
[Service]
User=$USER
ExecStart=/usr/bin/python3 /home/$USER/bot-trading-fictif/dashboard/mailwatch.py
Restart=always
RestartSec=60
MemoryMax=120M
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now mailwatch >/dev/null 2>&1
sudo systemctl restart dashboard
sleep 3
echo "mailwatch : $(systemctl is-active mailwatch)"
echo
echo "=== C'EST PRET. Les annonces de tes mails arrivent dans Bons plans toutes les 10 minutes. ==="
