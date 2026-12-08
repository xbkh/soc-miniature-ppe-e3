# SOC miniature

PPE du cours *Cybersecurity Operations* (E3), projet 5. Formateur référent : Morrad.

Première capacité de détection et de réponse centralisée pour une PME, avec Wazuh.
Base : le lab GOAD (KVM) du PPE *GOAD Purple Team Lab*.

**État : jour 1 terminé. Trois sources collectées (voir [architecture](architecture/README.md)). Tableau de bord, règles propres et playbooks restent à faire.**

## Planning

| Jour | Travail |
|---|---|
| 1 | Redémarrer le lab, architecture, ajout d'une source Linux |
| 2 | Tableau de bord et 3 règles d'alerte |
| 3 | Simulation des 3 attaques, vérification des alertes, ébauche des playbooks |
| 4 | Playbooks, rapport, diapos, vidéo de démo |
| 5 | Finitions le matin, puis présentation |

## Contenu

| Dossier | Rôle | Critère |
|---|---|---|
| `architecture/` | Sources de logs, centralisation, tableau de bord | 25 % |
| `regles/` | Règles Wazuh et résultats des tests | 30 % |
| `playbooks/` | Réponse aux 3 alertes critiques | 25 % |
| `rapport/`, `captures/` | Documentation et preuves | 20 % |
| `presentation/` | Diapos du jour 5 | |
