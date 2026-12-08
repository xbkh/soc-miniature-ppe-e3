#!/usr/bin/env bash
cd "$HOME/goad-lab/kvm"
case "${1:-}" in
  vm) echo "== VM du lab"; virsh -c qemu:///system list --all | grep -E "Name|kvm_"
      echo "== Domaine"; .venv/bin/python scripts/validate-domain.py ;;
  reseau) for n in goad-purple-lab goad-purple-mgmt; do echo "== $n"; virsh -c qemu:///system net-dumpxml $n | grep -E "<name|<forward|<dns|<ip "; done
      echo "(aucune ligne <forward> = reseau isole)" ;;
  agents) echo "== Agents Wazuh"; docker exec goad-purple-wazuh /var/ossec/bin/agent_control -l ;;
  heure) .venv/bin/python "$HOME/goad-lab/clock.py" show ;;
  ssh) echo "== Alertes SSH de la source linux"; docker exec goad-purple-wazuh cat /var/ossec/logs/alerts/alerts.json | python3 "$HOME/goad-lab/ssh-alertes.py" | tail -10 ;;
  *) echo "usage: preuves.sh vm|reseau|agents|heure|ssh"; exit 2 ;;
esac
