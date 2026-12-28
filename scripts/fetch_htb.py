#!/usr/bin/env python3
"""Fetch HTB profile stats (machines/sherlocks/challenges per difficulty)
-> data/htb.json. Auth via HTB API app token (secret HTB_TOKEN)."""
import json, os, sys, urllib.request

HTB_TOKEN = os.environ.get("HTB_TOKEN", "").strip()
HTB_USER_ID = os.environ.get("HTB_USER_ID", "").strip()
OUT = "data/htb.json"

if not HTB_TOKEN:
    print("HTB_TOKEN not set — skipping (keep existing file)")
    sys.exit(0)

def htb(path):
    req = urllib.request.Request(
        f"https://www.hackthebox.com/api/v4/{path}",
        headers={"Authorization": f"Bearer {HTB_TOKEN}",
                 "Accept": "application/json",
                 "User-Agent": "sh1n-chronicles/1.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)

LEVELS = ["very_easy", "easy", "medium", "hard", "insane"]

profile = htb(f"users/profile/summary/{HTB_USER_ID}") if HTB_USER_ID else htb("users/profile/summary")
prof = profile.get("profile", {}).get("stats", {}) or profile.get("stats", {})

def norm(cat_scope, section_key, section_label):
    rows = []
    d = (prof.get(cat_scope) or {}).get(section_key, {}) or prof.get(section_key, {})
    for lvl in LEVELS:
        done = int(d.get(lvl, {}).get("solved", 0) or 0) if isinstance(d.get(lvl), dict) else int(d.get(lvl, 0) or 0)
        total = int(d.get(lvl, {}).get("owned", d.get(lvl, 0)) if isinstance(d.get(lvl), dict) else 0) or 0
        if done or total:
            rows.append({"label": lvl.replace("_", " "), "done": done, "total": total, "hot": done > 0})
    return {"label": section_label, "rows": rows}

sections = [
    norm("machines",        "machines",   "BOXES"),
    norm("sherlocks",       "sherlocks",  "SHERLOCKS"),
    norm("challenges",      "challenges", "CHALLS"),
]
out = {"sections": [s for s in sections if s["rows"]]}

os.makedirs("data", exist_ok=True)
with open(OUT, "w") as f:
    json.dump(out, f, indent=1)
print(f"wrote {OUT}: " + ", ".join(f"{s['label']}={len(s['rows'])} levels" for s in out["sections"]) if out["sections"] else "empty (check token/user id)")
