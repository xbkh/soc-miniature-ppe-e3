# SOC miniature

PPE du cours *Cybersecurity Operations* (E3), projet 5. Formateur référent : Morrad.

**État : jours 1 à 4 en cours. Trois sources collectées, règles chargées et testées, tableau de bord léger, trois attaques simulées et détectées, playbooks rédigés, confinement automatique (active response) validé sur le DCSync. Rapport et diapos restent à faire.**

## Sommaire

- [Contexte](#contexte)
- [Architecture](#architecture)
- [Sources de journaux](#sources-de-journaux)
- [Centralisation](#centralisation)
- [Isolation et sécurité](#isolation-et-sécurité)
- [Règles d'alerte](#règles-dalerte)
- [Attaques simulées](#attaques-simulées)
- [Confinement automatique](#confinement-automatique)
- [Tableau de bord](#tableau-de-bord)
- [Vérifier le lab](#vérifier-le-lab)
- [Problèmes rencontrés et corrections](#problèmes-rencontrés-et-corrections)
- [Limites](#limites)
- [Planning et contenu du dépôt](#planning-et-contenu-du-dépôt)

## Contexte

Une PME veut une première capacité de détection et de réponse centralisée, sans budget pour un SOC externalisé. Ce prototype utilise Wazuh 4.14.0 sur le lab GOAD (KVM) du PPE *GOAD Purple Team Lab*, un Active Directory volontairement vulnérable.

## Architecture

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

![VM en marche et jointes au domaine](captures/j1-01-vm-domaine.png)

## Sources de journaux

| Agent | Système | Journaux collectés | Intérêt |
|---|---|---|---|
| `dc` | Windows Server 2019, contrôleur de domaine | Journaux d'événements Windows, dont Sécurité (authentification, accès à l'annuaire) | Comptes du domaine, DCSync |
| `ws` | Windows Server 2019, membre du domaine | Journaux d'événements Windows, dont PowerShell | Mouvement latéral |
| `linux` | Amazon Linux 2023, conteneur | `/var/log/sshd.log` | Force brute SSH |

La configuration des agents Windows est dans `agent-ossec.conf` du dépôt GOAD Purple Team Lab.

![Les trois agents actifs](captures/j1-05-agent-linux.png)

Source Linux : des tentatives SSH avec des utilisateurs inexistants déclenchent les règles intégrées `5710` et `5712`.

![Alertes SSH 5710 et 5712](captures/j1-06-alertes-ssh.png)

## Centralisation

- Les agents s'enrôlent sur le port 1515 avec un mot de passe, puis envoient leurs événements sur le port 1514.
- Le manager applique les règles intégrées et les règles locales, puis écrit les alertes dans `/var/ossec/logs/alerts/alerts.json`.
- Seul le manager est déployé : il n'y a ni indexer ni dashboard.

![Horloges des VM à l’heure UTC](captures/j1-04-horloges.png)

## Isolation et sécurité

- Les deux réseaux libvirt du lab n'ont ni transfert vers l'extérieur ni relais DNS.
- Le pare-feu de l'hôte n'ouvre au lab que les ports TCP 1514 et 1515 du manager.
- Le serveur SSH du conteneur `linux` n'a aucun port publié, refuse les mots de passe et la connexion `root`.
- Le mot de passe d'enrôlement n'est pas dans Git.

![Réseaux du lab sans transfert extérieur](captures/j1-02-reseaux-isoles.png)

## Règles d'alerte

Les règles locales sont dans [`local_rules.xml`](regles/local_rules.xml). Les règles `100100` à `100102` viennent du PPE GOAD Purple Team Lab ; `100103`, `100110`, `100111`, `100120` et `100130` sont ajoutées pour ce SOC.

| Scénario | Événement Windows | Règle ajoutée | Résultat du test |
|---|---|---|---|
| Password spraying | 4625 (compte inexistant) / 4771 (compte réel) | `100110`/`100111`, niveau 10 : 5 échecs en 120 s, même source, comptes différents | **détecté** |
| Mouvement latéral (nouveau service) | 7045 | `100120`, niveau 12 : commande de service suspecte | **détecté** |
| DCSync | 4662 | `100102` niveau 10 (compte utilisateur) / `100130` niveau 3 (compte machine `$`) | **détecté** |

Détails et captures de chaque test : [`regles/README.md`](regles/README.md#découverte-jour-3--collecte-kerberos-manquante).

La syntaxe est validée par `wazuh-analysisd -t`.

Le manager ne recopie pas `local_rules.xml` à chaque redémarrage : après une modification, il faut copier le fichier dans `/var/ossec/etc/rules/`, puis redémarrer le conteneur.

![Règles chargées dans le manager](captures/j2-02-regles.png)

### Observations avant les attaques

- La règle intégrée `91823` (niveau 14) se déclenche chaque minute sur `dc` à cause de `C:\bot.ps1`, un script du scénario GOAD qui simule un utilisateur. Ce bruit peut masquer de vraies alertes.
- Le premier essai de password spraying contre des comptes réels n'a généré aucune alerte : ces comptes s'authentifient par Kerberos, dont l'audit des échecs (`4768`/`4771`) est désactivé par défaut et n'était pas collecté. Voir la correction détaillée dans [`regles/README.md`](regles/README.md#découverte-jour-3--collecte-kerberos-manquante).

## Attaques simulées

Trois scénarios rejoués dans le lab isolé, chacun vérifié dans `alerts.json` et capturé :

1. **Password spraying** — 5 comptes réels du domaine (`alice`, `bob`, `carol`, `dave`, `administrator`) visés depuis `ws` contre `dc` avec un mot de passe erroné. Règle `100111` (niveau 10) déclenchée.
2. **Mouvement latéral** — création d'un service Windows (`WinUpdateHlpr`, commande `cmd.exe /c calc.exe`) sur `ws` via `sc.exe create`. Règle `100120` (niveau 12) déclenchée.
3. **DCSync** — extraction réelle du hash `krbtgt` depuis `dc` avec `secretsdump.py -just-dc-user` (impacket), technique identique à celle utilisée par les attaquants réels (DRSUAPI `GetNCChanges`). Règle `100102` (niveau 10) déclenchée sur le compte `Administrator` ; la règle `100130` (dé-escalade des comptes machine) ne s'est pas déclenchée, comme attendu puisque le sujet n'est pas un compte machine.

Playbooks de réponse : [`playbooks/password-spraying.md`](playbooks/password-spraying.md), [`playbooks/mouvement-lateral.md`](playbooks/mouvement-lateral.md), [`playbooks/dcsync.md`](playbooks/dcsync.md).

![Password spraying détecté](captures/j3-01-password-spraying.png)
![Service suspect détecté](captures/j3-02-service-suspect.png)
![DCSync détecté](captures/j3-03-dcsync.png)

## Confinement automatique

Jour 4 : la détection ne se contente plus d'alerter sur le DCSync, elle réagit. La règle `100102` déclenche une **réponse active Wazuh** qui désactive automatiquement le compte AD à l'origine de l'appel de réplication (`Disable-ADAccount`), puis le réactive 600 s plus tard le temps de l'investigation. Les comptes protégés (`krbtgt`, comptes machine) sont exclus du script pour éviter un confinement destructeur.

Chaîne : alerte `100102` → `wazuh-analysisd` → `wazuh-remoted` (envoi à l'agent `dc`) → script PowerShell sur l'agent → `Disable-ADAccount`.

**Testé et validé** : rejeu du DCSync → le compte `Administrator` passe à `Enabled: False`, confirmé par `Get-ADUser` et journalisé dans `active-responses.log`. Détails, diagnostic et captures : [`regles/README.md`](regles/README.md#active-response--confinement-automatique-du-compte-dcsync).

![Confinement automatique réussi](captures/j4-03-confinement-reussi.png)

## Tableau de bord

Page HTML statique générée à partir de `alerts.json`, à la place du dashboard Wazuh, trop gourmand en mémoire pour le serveur du lab. Depuis la racine du dépôt (remplacer `HOTE` par le serveur du lab) :

```bash
ssh HOTE docker exec goad-purple-wazuh cat /var/ossec/logs/alerts/alerts.json | python3 tableau-de-bord/dashboard.py > tableau-de-bord/dashboard.html
```

![Tableau de bord](captures/j2-01-tableau-de-bord.png)

## Vérifier le lab

Sur le serveur hôte, les scripts de [`lab/`](lab/README.md) produisent les preuves. Ils attendent le lab dans `~/goad-lab/kvm` et `preuves.sh` dans `~/goad-lab/`.

```bash
bash ~/goad-lab/preuves.sh agents
```

Autres arguments : `vm`, `reseau`, `heure`, `ssh`, `regles`.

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
- La page du tableau de bord n'est pas actualisée seule : il faut relancer la commande.
- `alerts.json` ne contient que les alertes du jour, les précédentes sont archivées par le manager.
- Le tableau de bord n'offre ni recherche ni filtre.

## Planning et contenu du dépôt

| Jour | Travail |
|---|---|
| 1 | Redémarrer le lab, architecture, ajout d'une source Linux |
| 2 | Tableau de bord et 3 règles d'alerte |
| 3 | Simulation des 3 attaques, vérification des alertes, ébauche des playbooks |
| 4 | Playbooks, rapport, diapos, vidéo de démo |
| 5 | Finitions le matin, puis présentation |

| Dossier | Rôle | Critère |
|---|---|---|
| `architecture/` | Sources de logs, centralisation, tableau de bord | 25 % |
| `regles/` | Règles Wazuh et résultats des tests | 30 % |
| `playbooks/` | Réponse aux 3 alertes critiques | 25 % |
| `rapport/`, `captures/` | Documentation et preuves | 20 % |
| `presentation/` | Diapos du jour 5 | |
| `tableau-de-bord/` | Script et page du tableau de bord | |
| `lab/` | Configuration du lab | |
