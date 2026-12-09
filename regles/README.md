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

## Captures

![Règles chargées dans le manager](../captures/j2-02-regles.png)
![Password spraying détecté](../captures/j3-01-password-spraying.png)
![Service suspect détecté](../captures/j3-02-service-suspect.png)
![DCSync détecté](../captures/j3-03-dcsync.png)
