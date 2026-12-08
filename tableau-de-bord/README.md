# Tableau de bord

Page HTML statique générée à partir de `alerts.json`. Ce choix évite l'indexer et le dashboard
Wazuh, trop gourmands en mémoire pour le serveur du lab.

Depuis ce dossier (remplacer `HOTE` par le serveur du lab) :

```bash
ssh HOTE docker exec goad-purple-wazuh cat /var/ossec/logs/alerts/alerts.json | python3 dashboard.py > dashboard.html
```

## Limites

- La page n'est pas actualisée seule : il faut relancer la commande.
- `alerts.json` ne contient que les alertes du jour, les précédentes sont archivées par le manager.
- Il n'y a ni recherche ni filtre.

![Tableau de bord](../captures/j2-01-tableau-de-bord.png)
