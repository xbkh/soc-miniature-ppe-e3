# Playbook : password spraying

Scénario : un même poste source tente l'authentification sur plusieurs comptes de domaine différents, avec un petit nombre d'essais par compte (pour éviter le verrouillage), en peu de temps. MITRE T1110.003.

## Détection

- Alerte Wazuh `100111` (niveau 10, comptes de domaine réels, échecs Kerberos `4771`) ou `100110` (niveau 10, comptes inexistants, échecs NTLM `4625`) : 5 échecs en 120 s, même adresse source, comptes cibles différents.
- Vérifier dans l'alerte : `win.eventdata.ipAddress` (source), la liste des `targetUserName` touchés, l'heure.
- Confirmer manuellement avec `docker exec goad-purple-wazuh grep <ip_source> /var/ossec/logs/alerts/alerts.json` pour lister tous les comptes visés sur une fenêtre plus large.

## Confinement

- Isoler la machine source (blocage réseau au niveau du commutateur/pare-feu, ou désactivation du port si poste interne).
- Si la source est un compte de service ou un poste identifié, désactiver temporairement ce compte/poste le temps de l'investigation.
- Ne pas verrouiller tous les comptes ciblés en masse (risque de déni de service interne) ; vérifier d'abord si un des comptes testés a réussi (succès après échecs = compromission probable).

## Éradication

- Si un couple (compte, source) a réussi : forcer la réinitialisation du mot de passe du compte compromis et invalider ses sessions/tickets Kerberos (`klist purge` côté attaquant non applicable, mais réinitialiser le mot de passe invalide les tickets existants côté KDC).
- Vérifier l'absence de persistance ajoutée depuis ce compte (nouvelles tâches planifiées, nouveaux membres de groupes, nouvelles clés SSH/API).

## Rétablissement

- Réactiver les comptes/postes isolés une fois la cause confirmée et corrigée.
- Renforcer la politique de mots de passe (longueur, interdiction des mots de passe communs) et envisager un throttling applicatif ou MFA sur les services exposés.
- Documenter l'IP source, les comptes ciblés et l'horodatage dans le rapport d'incident.
