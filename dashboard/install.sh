#!/bin/bash
set -e
cd ~/bot-trading-fictif && git pull -q
[ -f ~/.dash.env ] || echo "DASH_PASSWORD=$(tr -dc A-Za-z0-9 </dev/urandom | head -c 12)" > ~/.dash.env
chmod 600 ~/.dash.env
sudo iptables -C INPUT -p tcp --dport 8080 -j ACCEPT 2>/dev/null || sudo iptables -I INPUT 5 -p tcp --dport 8080 -j ACCEPT
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -q iptables-persistent >/dev/null 2>&1 || true
sudo netfilter-persistent save >/dev/null 2>&1 || true
sudo tee /etc/systemd/system/dashboard.service >/dev/null <<EOF
[Unit]
Description=Tableau de bord
After=network.target
[Service]
User=ubuntu
EnvironmentFile=/home/ubuntu/.dash.env
Environment=QA_DATA=/home/ubuntu/live-data
ExecStart=/usr/bin/python3 /home/ubuntu/bot-trading-fictif/dashboard/dash.py
Restart=always
MemoryMax=80M
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload && sudo systemctl enable --now dashboard && sudo systemctl restart dashboard
sleep 2; systemctl is-active dashboard
echo "Identifiant : julien"; grep DASH_PASSWORD ~/.dash.env
echo "Adresse : http://$(curl -s ifconfig.me):8080"
