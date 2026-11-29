#!/usr/bin/env bash
# Remet les bots rapides (3 memecoins + Zero Lag 1h) a 1000 EUR fictifs, en archivant les anciens resultats
set -e
D=$(date +%Y-%m-%d)
export GIT_SSH_COMMAND="ssh -i ~/.ssh/deploy_key -o StrictHostKeyChecking=accept-new"
sudo systemctl stop fastbots
cd ~/fastbots
git add -A state_memes*.json state_zl1h.json 2>/dev/null || true
git commit -q -m "derniere sauvegarde avant remise a zero" || true
git pull -q --rebase -X theirs || true
mkdir -p archives/$D
for f in state_memes.json state_memes_v2.json state_memes_safe.json state_zl1h.json; do
  if [ -f "$f" ]; then git mv -f "$f" "archives/$D/$f"; echo "archive : $f"; fi
done
git commit -q -m "Bots rapides remis a 1000 EUR (anciens resultats dans archives/$D)" || true
git push -q || (git pull -q --rebase -X theirs && git push -q)
sudo systemctl start fastbots
echo "Redemarrage des bots, 60 secondes..."
sleep 60
journalctl -u fastbots --no-pager -n 5 -o cat
echo
echo "=== BOTS RAPIDES REMIS A 1000 EUR. Anciens resultats sauvegardes dans archives/$D ==="
