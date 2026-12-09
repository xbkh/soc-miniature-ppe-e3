# Playbook : mouvement latéral (création de service distant)

Scénario : un attaquant disposant déjà d'identifiants valides (admin local ou domaine) crée un service Windows sur une machine distante pour y exécuter du code (technique classique de type PsExec/SMB admin shares). MITRE T1021.002 / T1569.002.

## Détection

- Alerte Wazuh `100120` (niveau 12) : événement System `7045` (service installé) dont le chemin binaire (`imagePath`) correspond à un motif suspect (`cmd.exe`, `powershell`, `%COMSPEC%`, `ADMIN$`, exécutable à nom aléatoire sous `%systemroot%`).
- Vérifier dans l'alerte : `win.eventdata.serviceName`, `win.eventdata.imagePath`, `win.eventdata.accountName`, la machine (`agent.name`) et l'heure.
- Croiser avec les connexions réseau précédentes (`100101`, logon type 3) pour identifier la source de la connexion ayant permis la création du service.

## Confinement

- Isoler la machine cible du réseau (le service a été créé dessus, donc l'exécution a lieu localement).
- Arrêter et désactiver immédiatement le service suspect (`sc.exe stop <nom>` puis `sc.exe config <nom> start= disabled`) sans le supprimer tant que l'investigation n'est pas terminée (conserver pour analyse).
- Identifier et isoler également la machine source de la connexion (si identifiable via `100101`/logs SMB).

## Éradication

- Supprimer le service (`sc.exe delete <nom>`) après analyse de son binaire/commande.
- Rechercher d'autres services ou tâches planifiées créés dans la même fenêtre de temps sur l'ensemble du parc.
- Réinitialiser les identifiants utilisés pour la création du service (compte admin local ou de domaine compromis).

## Rétablissement

- Remettre la machine sur le réseau une fois le binaire/service supprimé et les identifiants changés.
- Limiter l'usage des partages d'administration (ADMIN$, C$) et des comptes à privilèges élevés aux postes d'administration dédiés (PAW).
- Documenter le service créé, son binaire, le compte utilisé et la chronologie dans le rapport d'incident.
