#!/usr/bin/env bash
cd "$HOME/goad-lab/kvm"
case "${1:-}" in
  vm) echo "== VM du lab"; virsh -c qemu:///system list --all | grep -E "Name|kvm_"
      echo "== Domaine"; .venv/bin/python scripts/validate-domain.py ;;
  reseau) for n in goad-purple-lab goad-purple-mgmt; do echo "== $n"; virsh -c qemu:///system net-dumpxml $n | grep -E "<name|<forward|<dns|<ip "; done
      echo "(aucune ligne <forward> = reseau isole)" ;;
  agents) echo "== Agents Wazuh"; docker exec goad-purple-wazuh /var/ossec/bin/agent_control -l ;;
  heure) .venv/bin/python "$HOME/goad-lab/clock.py" show ;;
  regles) echo "== Regles SOC chargees dans le manager"; docker exec goad-purple-wazuh grep -E "rule id=|<description>SOC" /var/ossec/etc/rules/local_rules.xml; echo "== Syntaxe"; docker exec goad-purple-wazuh sh -c "/var/ossec/bin/wazuh-analysisd -t >/dev/null 2>&1 && echo valide || echo ERREUR" ;;
  ssh) echo "== Alertes SSH de la source linux"; docker exec goad-purple-wazuh cat /var/ossec/logs/alerts/alerts.json | python3 "$HOME/goad-lab/ssh-alertes.py" | tail -10 ;;
  *) echo "usage: preuves.sh vm|reseau|agents|heure|ssh|regles"; exit 2 ;;
esac
