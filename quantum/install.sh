#!/usr/bin/env bash
# Installe / met a jour Quantum Alpha (argent FICTIF) et remplace l'ancien bot temps reel
set -e
cd ~/bot-trading-fictif && git pull -q
cd quantum && ~/venv/bin/python tests/test_core.py
sudo systemctl disable --now bot-live 2>/dev/null || true
sudo tee /etc/systemd/system/quantum-alpha.service >/dev/null <<EOF
[Unit]
Description=Quantum Alpha (argent fictif)
After=network-online.target
Wants=network-online.target
[Service]
User=$USER
WorkingDirectory=$HOME/bot-trading-fictif/quantum
Environment=QA_DATA=$HOME/live-data
ExecStart=$HOME/venv/bin/python -u run_qa.py
Restart=always
RestartSec=15
MemoryMax=600M
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable -q --now quantum-alpha
sudo systemctl restart quantum-alpha
( crontab -l 2>/dev/null | grep -v bot-live-update | grep -v qa-update ; echo "17 4 * * * cd $HOME/bot-trading-fictif && git pull -q && sudo systemctl restart quantum-alpha # qa-update" ) | crontab -
sleep 45
journalctl -u quantum-alpha --no-pager -n 8 -o cat
echo
echo "=== QUANTUM ALPHA LANCE (argent fictif). Tu peux fermer Termius. ==="
