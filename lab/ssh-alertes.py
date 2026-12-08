import sys, json
for line in sys.stdin:
    a = json.loads(line)
    if a["agent"]["name"] == "linux" and a["rule"]["id"] in ("5710", "5712"):
        print(a["timestamp"][:19], "UTC | regle", a["rule"]["id"], "niveau", a["rule"]["level"], "|", a["rule"]["description"])
