#!/usr/bin/env python3
"""Tableau de bord statique : lit alerts.json (stdin), écrit une page HTML (stdout).

Seuls des champs de synthèse sont repris (agent, règle, niveau, date) : ni message brut,
ni ligne de commande, ni nom de compte.
"""
import html
import json
import sys
from collections import Counter
from datetime import datetime, timezone

WATCHED = {
    '100110': 'Password spraying',
    '100120': 'Service suspect (mouvement latéral)',
    '100102': 'Réplication AD par un compte utilisateur (DCSync)',
    '100130': 'Réplication AD par un compte machine',
    '5712': 'Force brute SSH (règle intégrée)',
}

def is_audit(rule_id):
    """Résultats de l'audit de configuration (SCA), séparés des événements."""
    return rule_id.startswith('190')

def table(title, head, rows):
    cells = lambda tag, row: ''.join(f'<{tag}>{html.escape(str(v))}</{tag}>' for v in row)
    body = ''.join(f'<tr>{cells("td", r)}</tr>' for r in rows)
    if not rows:
        body = f'<tr><td colspan="{len(head)}">Aucune</td></tr>'
    return f'<section><h2>{title}</h2><table><tr>{cells("th", head)}</tr>{body}</table></section>'

def main():
    alerts, skipped = [], 0
    for line in sys.stdin:
        try:
            a = json.loads(line)
            alerts.append((a['timestamp'][:19], a['agent']['name'], str(a['rule']['id']),
                           int(a['rule']['level']), a['rule']['description']))
        except (ValueError, KeyError):
            skipped += 1
    events = [a for a in alerts if not is_audit(a[2])]
    by_agent = Counter(a[1] for a in events)
    high = Counter(a[1] for a in events if a[3] >= 10)
    by_rule = Counter((a[2], a[3], a[4]) for a in events)
    hits = Counter(a[2] for a in events)
    period = f'{min(a[0] for a in alerts)} à {max(a[0] for a in alerts)} UTC' if alerts else 'aucune donnée'
    now = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')
    print(f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>SOC miniature</title>
<style>
body{{font:15px system-ui,sans-serif;margin:24px auto;max-width:960px;padding:0 16px;color:#1b1f24}}
table{{border-collapse:collapse;width:100%}} td,th{{border:1px solid #d0d7de;padding:5px 9px;text-align:left}}
th{{background:#f6f8fa}} h2{{font-size:1.1rem;margin-top:28px}}
</style></head><body><h1>SOC miniature</h1>
<p>Période : {period}. Généré le {now} UTC.<br>
{len(events)} alertes d'événements, {len(alerts) - len(events)} résultats d'audit de configuration (exclus des tableaux), {skipped} lignes illisibles.</p>''')
    print(table('Alertes par source', ['Source', 'Alertes', 'Niveau 10 et plus'],
                [(n, c, high[n]) for n, c in by_agent.most_common()]))
    print(table('Scénarios surveillés', ['Règle', 'Scénario', 'Déclenchements'],
                [(r, label, hits[r]) for r, label in WATCHED.items()]))
    print(table('Dernières alertes de niveau 10 et plus', ['Date (UTC)', 'Source', 'Règle', 'Niveau', 'Description'],
                sorted((a for a in events if a[3] >= 10), reverse=True)[:15]))
    print(table('Règles les plus déclenchées', ['Règle', 'Niveau', 'Description', 'Alertes'],
                [(*k, c) for k, c in by_rule.most_common(10)]))
    print('</body></html>')

if __name__ == '__main__':
    main()
