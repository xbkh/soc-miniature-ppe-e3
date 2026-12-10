# Règles d'alerte

Les règles locales sont dans [`local_rules.xml`](local_rules.xml). Les règles `100100` à `100102` viennent du PPE GOAD Purple Team Lab ; `100103`, `100110`, `100111`, `100120` et `100130` sont ajoutées pour ce SOC.

| Scénario | Événement Windows | Règle ajoutée | Résultat du test |
|---|---|---|---|
| Password spraying | 4625 (compte inexistant) / 4771 (compte réel, mauvais mot de passe) | `100110`/`100111`, niveau 10 : 5 échecs en 120 s, même source, comptes différents | **testée, détectée** : 5 comptes réels (`alice`,`bob`,`carol`,`dave`,`administrator`) depuis `ws` contre `dc` → `100111` niveau 10 déclenchée |
| Mouvement latéral (nouveau service) | 7045 | `100120`, niveau 12 : commande de service suspecte | **testée, détectée** : service `WinUpdateHlpr` (`cmd.exe /c calc.exe`) créé sur `ws` → `100120` niveau 12 déclenchée |
| DCSync | 4662 | `100102` niveau 10 (compte utilisateur) / `100130` niveau 3 (compte machine `$`) | **testée, détectée** : DCSync réel via `secretsdump.py -just-dc-user` (impacket) contre `dc` → `100102` niveau 10 déclenchée sur `Administrator` ; `100130` non déclenchée (comportement attendu, sujet n'est pas un compte machine) |

La syntaxe est validée par `wazuh-analysisd -t`.

Le manager ne recopie pas `local_rules.xml` à chaque redémarrage : après une modification, il faut copier le fichier dans `/var/ossec/etc/rules/`, puis redémarrer le conteneur.

### Découverte jour 3 : collecte Kerberos manquante

Le premier essai de password spraying contre `dc` ne générait aucune alerte. Cause : les comptes de domaine réels (`carol`, `bob`...) s'authentifient par Kerberos, pas par NTLM. Windows journalise les échecs Kerberos sous les événements `4768`/`4771` (catégorie *Kerberos Authentication Service*), un sous-type d'audit **désactivé par défaut** sur le DC et absent du filtre de collecte initial (`agent-ossec.conf` ne demandait que `4624/4625/4672/4688/4662/4720/4728/4732`). Correction :
- activation de l'audit `auditpol /set /subcategory:"Kerberos Authentication Service" /success:enable /failure:enable` sur `dc` ;
- ajout de `4776`, `4768`, `4771` au filtre `agent-ossec.conf`, redéployé sur `dc` et `ws` ;
- ajout de la règle `100103` (échec `4771`, compte réel) en complément de `100100` (échec `4625`, compte inexistant), et de la règle de corrélation `100111` dédiée aux comptes réels.

Seul un spraying contre des comptes de domaine valides correspond au scénario réaliste (un attaquant cible des comptes existants) ; c'est ce cas, après correction, qui a été démontré.

## Active response : confinement automatique du compte DCSync

Jour 4 : la règle `100102` déclenche une réponse active Wazuh qui désactive automatiquement le compte à l'origine de l'appel DRSUAPI (`subjectUserName`), avec réactivation après 600 s.

- Configuration : bloc `<command>`/`<active-response>` dans [`lab/ossec.conf`](../lab/ossec.conf) (`location=defined-agent`, `agent_id=002` pour `dc`, `rules_id=100102`, `timeout=600`).
- Script : [`lab/disable-ad-account.ps1`](../lab/disable-ad-account.ps1) (+ wrapper `.cmd`), déployé dans `active-response/bin/` de l'agent `dc`. Exclut par sécurité les comptes `krbtgt` et les comptes machine (`*$`).
- **Testé et validé** : rejeu du DCSync (`secretsdump.py -just-dc-user`) → alerte `100102` → confinement : le compte `Administrator` est passé à `Enabled: False` (confirmé par `Get-ADUser`), journalisé dans `active-responses.log` de l'agent.
- Latence observée : ~1 minute entre l'alerte et l'exécution effective, à cause de cycles de reconnexion périodiques de l'agent sur ce lab (relais TCP) ; pas un défaut de la logique d'active response elle-même.
- Chaîne de diagnostic utile en cas de panne similaire : `wazuh-analysisd` (log `Send AR to execd`) → `wazuh-remoted` (log `ar-forward.c: AR_Forward`, confirmant l'envoi vers l'agent) → agent (`active-responses.log`, écrit par le script lui-même).
- **Limite constatée** : le minuteur de réactivation automatique (600 s) est suivi côté agent, pas côté manager. Un redémarrage du service `WazuhSvc` sur l'agent pendant la fenêtre de confinement annule ce minuteur (log agent : `Shutdown received. Deleting responses.`) ; le compte reste alors désactivé et doit être réactivé manuellement (`Enable-ADAccount`).
- **Limite constatée (2)** : sur une connexion agent-manager déjà établie et stable, la commande d'active response dispatchée par le manager met parfois plusieurs minutes à atteindre l'agent, voire n'arrive jamais — reproduit deux fois pendant les tests. Un redémarrage du service `WazuhSvc` sur l'agent force une reconnexion fraîche qui débloque la livraison quasi immédiatement (confirmé deux fois : confinement effectif en quelques secondes après le redémarrage). Cause probable : particularité du relais TCP du lab (`wazuh-relay.py`) entre le réseau isolé et le manager, qui ne fait pas partie de l'architecture Wazuh standard. À surveiller en conditions de production réelles (sans relais).

## Captures

![Règles chargées dans le manager](../captures/j2-02-regles.png)
![Password spraying détecté](../captures/j3-01-password-spraying.png)
![Service suspect détecté](../captures/j3-02-service-suspect.png)
![DCSync détecté](../captures/j3-03-dcsync.png)
![Diagnostic du dispatch active response](../captures/j4-01-diag-dispatch.png)
![Forwarding confirmé vers l'agent](../captures/j4-02-forwarding-confirme.png)
![Confinement automatique réussi](../captures/j4-03-confinement-reussi.png)
![Écran réel de dc, avant DCSync : compte activé](../captures/j4-04-avant-dcsync-ecran-reel.png)
![Écran réel de dc, après DCSync : compte désactivé automatiquement](../captures/j4-05-apres-dcsync-compte-desactive-ecran-reel.png)
