# Configuration du lab

Copie des fichiers ajoutés ou modifiés pour ce PPE. La base du lab (Vagrant, scripts de
provisionnement) vient du dépôt GOAD Purple Team Lab.

| Fichier | Rôle |
|---|---|
| `compose.yml` | Manager Wazuh, sans port publié |
| `compose.linux.yml`, `linux/`, `linux-perms.sh` | Source Linux avec `sshd` |
| `wazuh-relay.py` | Relais des ports 1514 et 1515 depuis le réseau isolé |
| `preuves.sh`, `ssh-alertes.py`, `clock.py` | Commandes qui produisent les preuves |
| `agent-ossec.conf` | Collecte des agents Windows (`dc`, `ws`) ; mis à jour jour 3 avec `4776`/`4768`/`4771` pour couvrir les échecs Kerberos (voir [`regles/README.md`](../regles/README.md#découverte-jour-3--collecte-kerberos-manquante)) |
| `ossec.conf` | Configuration du manager ; porte le bloc `<command>`/`<active-response>` du confinement automatique DCSync (jour 4) |
| `disable-ad-account.ps1`, `disable-ad-account.cmd` | Script d'active response (désactivation/réactivation du compte AD à l'origine d'un DCSync), déployé dans `active-response/bin/` de l'agent `dc` |

Les chemins sont ceux de `~/goad-lab/kvm` sur le serveur hôte. Le mot de passe d'enrôlement
(`secrets/authd.pass`) n'est pas versionné. `clock.py` lit le compte du lab dans les variables `LAB_USER`
et `LAB_PASSWORD`.
