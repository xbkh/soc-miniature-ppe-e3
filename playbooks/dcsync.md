# Playbook : DCSync

Scénario : un compte disposant des droits de réplication AD (`DS-Replication-Get-Changes` / `-All`) est utilisé pour extraire les secrets de l'annuaire (hash NTLM, clés Kerberos) sans passer par un contrôleur de domaine légitime, via le protocole DRSUAPI (technique `secretsdump`/`mimikatz lsadump::dcsync`). MITRE T1003.006.

## Détection

- Alerte Wazuh `100102` (niveau 10) : événement `4662` (accès à un objet d'annuaire) portant le GUID `1131f6aa-9c07-11d1-f79f-00c04fc2dcd2` (DS-Replication-Get-Changes) ou équivalent (`1131f6ad`, `89e95b76`).
- Vérifier `win.eventdata.subjectUserName` : si le compte source **n'est pas** un contrôleur de domaine ni un compte machine (suffixe `$`), c'est un signal fort de compromission — c'est le cas testé (`Administrator`, compte utilisateur réel).
- La règle `100130` (niveau 3) abaisse la priorité seulement quand le sujet est un compte machine (`...$`), cas fréquent de réplication légitime inter-DC ; elle ne s'est pas déclenchée dans le test car le sujet était un compte utilisateur.
- Croiser avec l'IP/la machine source de la session ayant produit l'événement (`100101`) pour savoir d'où provient l'appel DRSUAPI.

## Confinement

- Désactiver immédiatement le compte utilisé pour l'appel DRSUAPI (`Disable-ADAccount`) et terminer ses sessions actives/tickets Kerberos.
- Isoler la machine source de l'appel si elle est identifiée (la réplication peut être lancée depuis n'importe quel poste disposant des droits, pas seulement un DC).
- Ne pas redémarrer ni éteindre le contrôleur de domaine : il n'est pas l'origine de l'attaque, seulement la cible interrogée.

### Confinement automatique (active response)

Ce confinement est automatisé sur `dc` : la règle `100102` déclenche une réponse active Wazuh qui exécute `Disable-ADAccount` sur le compte `subjectUserName` de l'alerte, avec réactivation automatique après 600 s (le temps de l'investigation). Les comptes protégés (`krbtgt`, comptes machine `*$`) sont exclus par le script pour éviter un confinement destructeur.

- Commande : `disable-ad-account` (fichier `active-response/bin/disable-ad-account.ps1`/`.cmd` sur l'agent `dc`).
- Déclaration manager : bloc `<command>`/`<active-response>` dans `ossec.conf` (voir [`lab/ossec.conf`](../lab/ossec.conf)), `location=defined-agent`, `agent_id=002`, `rules_id=100102`, `timeout=600`.
- Journal d'exécution sur l'agent : `C:\Program Files (x86)\ossec-agent\active-responses.log`.
- **Testé et validé** : compte `Administrator` désactivé automatiquement ~1 min après l'alerte (latence liée à la reconnexion périodique de l'agent sur ce lab), puis réactivé automatiquement après le timeout. Voir [`regles/README.md`](../regles/README.md#active-response--confinement-automatique-du-compte-dcsync).

## Éradication

- Réinitialiser le mot de passe du compte `krbtgt` (deux fois, à au moins 24h d'intervalle) si l'extraction a réussi : cela invalide tous les tickets Kerberos émis, y compris les Golden Tickets éventuels.
- Réinitialiser les mots de passe de tous les comptes dont le hash a pu être extrait (prioriser les comptes à privilèges).
- Vérifier et retirer les droits `DS-Replication-Get-Changes`/`-All` accordés de façon anormale (hors contrôleurs de domaine et comptes de service de réplication légitimes) via `dsacls` ou `Get-ADPermission`.

## Rétablissement

- Réactiver les comptes légitimes une fois assainis.
- Mettre en place une alerte dédiée sur tout octroi futur des droits de réplication à un compte non-DC (changement de permissions sur l'objet domaine).
- Documenter le compte utilisé, l'outil (si identifiable), la machine source et la chronologie dans le rapport d'incident.
