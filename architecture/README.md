# Architecture

SOC miniature : trois sources de journaux envoyées à un manager Wazuh 4.14.0. Tout le lab tourne sur un serveur hôte Linux.

## Schéma

```mermaid
flowchart LR
    subgraph hote["Serveur hôte (KVM et Docker)"]
        subgraph lab["Réseau libvirt isolé goad-purple-lab 192.168.56.0/24"]
            DC["dc (Windows Server 2019)<br/>192.168.56.30<br/>contrôleur de domaine mini.lab"]
            WS["ws (Windows Server 2019)<br/>192.168.56.31<br/>serveur membre"]
        end
        RELAIS["Relais TCP Python<br/>192.168.56.1:1514 et 1515"]
        subgraph docker["Réseau Docker goad-purple_default"]
            LINUX["linux (conteneur)<br/>sshd et agent Wazuh"]
            MGR["Manager Wazuh<br/>analyse et alerts.json"]
        end
    end
    DC -->|agent Wazuh| RELAIS
    WS -->|agent Wazuh| RELAIS
    RELAIS --> MGR
    LINUX -->|agent Wazuh| MGR
```

## Sources de journaux

| Agent | Système | Journaux collectés | Intérêt |
|---|---|---|---|
| `dc` | Windows Server 2019, contrôleur de domaine | Journaux d'événements Windows, dont Sécurité (authentification, accès à l'annuaire) | Comptes du domaine, DCSync |
| `ws` | Windows Server 2019, membre du domaine | Journaux d'événements Windows, dont PowerShell | Mouvement latéral |
| `linux` | Amazon Linux 2023, conteneur | `/var/log/sshd.log` | Force brute SSH |

La configuration des agents Windows est dans `agent-ossec.conf` du dépôt GOAD Purple Team Lab.

## Centralisation (Wazuh)

- Les agents s'enrôlent sur le port 1515 avec un mot de passe, puis envoient leurs événements sur le port 1514.
- Le manager applique les règles intégrées et les règles locales, puis écrit les alertes dans `/var/ossec/logs/alerts/alerts.json`.
- Seul le manager est déployé : il n'y a ni indexer ni dashboard.

## Tableau de bord

Page HTML statique générée à partir de `alerts.json`, à la place du dashboard Wazuh : voir [`tableau-de-bord/`](../tableau-de-bord/README.md).

## Isolation et sécurité

- Les deux réseaux libvirt du lab n'ont ni transfert vers l'extérieur ni relais DNS.
- Le pare-feu de l'hôte n'ouvre au lab que les ports TCP 1514 et 1515 du manager.
- Le serveur SSH du conteneur `linux` n'a aucun port publié, refuse les mots de passe et la connexion `root`.
- Le mot de passe d'enrôlement n'est pas dans Git.

## Problèmes rencontrés et corrections

| Problème | Cause | Correction |
|---|---|---|
| Agents Windows incapables de joindre le manager | libvirt rejette le trafic routé hors d'un réseau isolé, donc vers un port publié par Docker | Relais TCP sur l'hôte et règle UFW limitée |
| Horloges des VM décalées de 8 heures | Horloge matérielle en UTC lue comme heure locale | Fuseau UTC, `RealTimeIsUniversal`, synchronisation de `ws` sur `dc` |
| Mot de passe d'enrôlement refusé pour `linux` | Fichier `authd.pass` illisible par l'utilisateur `wazuh` | Droits `root:wazuh` 640 au démarrage |
| Agent `linux` refusé après reconstruction du conteneur | Clé non conservée, nom d'agent en double | Volume persistant, suppression de l'ancien agent |

## Limites

- Le relais ne redémarre pas automatiquement après un redémarrage de l'hôte.
- Le manager voit l'adresse du relais, et non celle des machines Windows.
- Le conteneur n'a pas de service syslog : un script ajoute l'en-tête syslog aux messages de `sshd`.
- Les tentatives SSH de test sont lancées depuis l'hôte avec des utilisateurs inexistants.

## Preuves

| Fichier dans `../captures/` | Montre |
|---|---|
| `j1-01-vm-domaine.png` | VM en marche et jointes au domaine |
| `j1-02-reseaux-isoles.png` | Réseaux du lab sans transfert extérieur |
| `j1-03-agents-wazuh.png` | Agents `dc` et `ws` actifs |
| `j1-04-horloges.png` | Horloges des VM à l'heure UTC |
| `j1-05-agent-linux.txt` | Trois agents actifs |
| `j1-06-alertes-ssh.txt` | Règles intégrées 5710 et 5712 déclenchées |

## Captures

### VM et domaine

![VM et domaine](../captures/j1-01-vm-domaine.png)

### Réseaux isolés

![Réseaux isolés](../captures/j1-02-reseaux-isoles.png)

### Agents Windows actifs

![Agents Windows actifs](../captures/j1-03-agents-wazuh.png)

### Horloges des VM

![Horloges des VM](../captures/j1-04-horloges.png)

### Trois agents actifs

![Trois agents actifs](../captures/j1-05-agent-linux.png)

### Alertes SSH

![Alertes SSH](../captures/j1-06-alertes-ssh.png)
