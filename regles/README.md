# Règles d'alerte

Les règles locales sont dans [`local_rules.xml`](local_rules.xml). Les règles `100100` à `100102` viennent du PPE GOAD Purple Team Lab ; `100110`, `100120` et `100130` sont ajoutées pour ce SOC.

| Scénario | Événement Windows | Règle ajoutée | Résultat du test |
|---|---|---|---|
| Password spraying | 4625 | `100110`, niveau 10 : 5 échecs en 120 s, même source, comptes différents | chargée, attaque non testée |
| Mouvement latéral (nouveau service) | 7045 | `100120`, niveau 12 : commande de service suspecte | chargée, attaque non testée |
| DCSync | 4662 | `100130`, niveau 3 : abaisse la priorité d'une réplication par un compte machine (`100102` reste au niveau 10 pour les autres comptes) | chargée, attaque non testée |

La syntaxe est validée par `wazuh-analysisd -t`.

Le manager ne recopie pas `local_rules.xml` à chaque redémarrage : après une modification, il faut copier le fichier dans `/var/ossec/etc/rules/`, puis redémarrer le conteneur.

## Capture

![Règles chargées dans le manager](../captures/j2-02-regles.png)
