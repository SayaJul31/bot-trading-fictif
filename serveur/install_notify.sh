#!/usr/bin/env bash
# Notifications sur le telephone (app ntfy) + mise a jour de la veille, des alertes et du tableau de bord
set -e
if [ ! -s ~/.ntfy_topic ]; then echo "qg-$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')" > ~/.ntfy_topic; chmod 600 ~/.ntfy_topic; fi
T=$(cat ~/.ntfy_topic)
echo "== Mise a jour des programmes =="
git -C ~/bot-trading-fictif pull -q || true
export GIT_SSH_COMMAND="ssh -i ~/.ssh/deploy_key -o StrictHostKeyChecking=accept-new"
git -C ~/fastbots fetch -q origin main && git -C ~/fastbots checkout origin/main -- serveur/veille.py || true
sudo systemctl restart alertes veille dashboard || true
echo
echo "================================================================"
echo " TON CODE DE NOTIFICATIONS :  $T"
echo "================================================================"
echo " 1. Installe l'app « ntfy » sur l'App Store (gratuite)."
echo " 2. Ouvre-la, touche + , ecris le code ci-dessus dans « Topic »,"
echo "    laisse le serveur ntfy.sh, puis touche « Subscribe »."
echo " 3. Autorise les notifications quand l'iPhone le demande."
echo " Garde ce code pour toi : c'est lui qui protege tes notifications."
echo
read -p "Quand c'est fait, appuie sur Entree pour recevoir une notification de test... " _ </dev/tty
curl -s -H "Content-Type: application/json" -d "{\"topic\":\"$T\",\"title\":\"Mon QG\",\"message\":\"Les notifications marchent !\",\"priority\":4}" https://ntfy.sh/ >/dev/null
echo "Notification envoyee. Si tu l'as recue, c'est termine. Tu peux fermer Termius."
