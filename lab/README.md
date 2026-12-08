# Configuration du lab

Copie des fichiers ajoutés ou modifiés pour ce PPE. La base du lab (Vagrant, scripts de
provisionnement, `ossec.conf`) vient du dépôt GOAD Purple Team Lab.

| Fichier | Rôle |
|---|---|
| `compose.yml` | Manager Wazuh, sans port publié |
| `compose.linux.yml`, `linux/`, `linux-perms.sh` | Source Linux avec `sshd` |
| `wazuh-relay.py` | Relais des ports 1514 et 1515 depuis le réseau isolé |
| `preuves.sh`, `ssh-alertes.py`, `clock.py` | Commandes qui produisent les preuves |

Les chemins sont ceux de `~/goad-lab/kvm` sur le serveur hôte. Le mot de passe d'enrôlement
(`secrets/authd.pass`) n'est pas versionné. `clock.py` lit le compte du lab dans les variables `LAB_USER`
et `LAB_PASSWORD`.
