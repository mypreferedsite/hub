#!/usr/bin/env python3
"""Scan a GitHub account and write repos.json: every repository that has GitHub Pages
enabled, with the address of its start page. Run by the workflow; can also be run by hand:
    OWNER=your-username python update_repos.py
"""
import base64, json, os, sys, urllib.request, urllib.error

OWNER = os.environ.get("OWNER") or os.environ.get("GITHUB_REPOSITORY_OWNER")
HUB = os.environ.get("HUB_REPO") or (os.environ.get("GITHUB_REPOSITORY", "/").split("/")[1] or "")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
INCLUDE_FORKS = os.environ.get("INCLUDE_FORKS", "false").lower() == "true"
if not OWNER:
    sys.exit("Set OWNER to your GitHub user or organisation name.")


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={"Accept": "application/vnd.github+json", "User-Agent": "pages-hub"})
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):
            return None
        raise


def all_repos():
    repos, page = [], 1
    while True:
        batch = api("/users/%s/repos?per_page=100&page=%d&type=owner" % (OWNER, page))
        if not batch:
            break
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    return repos


# Start-page names to look for, in priority order. Edit this list, or set START_NAMES (comma separated).
START_NAMES = [n.strip().lower() for n in os.environ.get(
    "START_NAMES", "index.html,index.htm,start.html,strat.html,main.html,home.html").split(",") if n.strip()]


def start_page(repo):
    """Look in the repository root. Returns None (no page) or a dict:
       main  = the file the card opens ("" for index.html, which the site opens by itself)
       extra = the other start-type pages found (shown as small extra links on the card)
       and the optional settings from a hub.json file in the repository (see README)."""
    root = api("/repos/%s/contents/?ref=%s" % (repo["full_name"], repo["default_branch"]))
    if not isinstance(root, list):
        return None
    names = {f["name"].lower(): f["name"] for f in root if f["type"] == "file"}
    cfg = {}
    if "hub.json" in names:
        meta = api("/repos/%s/contents/%s?ref=%s" % (repo["full_name"], names["hub.json"], repo["default_branch"]))
        try:
            cfg = json.loads(base64.b64decode(meta["content"]).decode("utf-8"))
        except Exception:
            print("  could not read hub.json in", repo["name"])
    if cfg.get("hidden"):
        return None
    present = [names[w] for w in START_NAMES if w in names]
    html = sorted(n for n in names.values() if n.lower().endswith((".html", ".htm")))
    main = (cfg.get("start") if str(cfg.get("start", "")).lower() in names else None) or (present[0] if present else (html[0] if html else None))
    if main is None:
        return None
    main = names[main.lower()]
    extra = [n for n in present if n != main]
    return dict(main="" if main.lower() == "index.html" else main, extra=extra, title=cfg.get("title", ""), description=cfg.get("description", ""))


out = []
for r in all_repos():
    if r["name"] == HUB or r["archived"] or r["disabled"] or (r["fork"] and not INCLUDE_FORKS) or not r.get("has_pages"):
        continue
    sp = start_page(r)
    if sp is None:
        print("skip (no html start page, or hidden):", r["name"])
        continue
    base = "https://%s.github.io/" % OWNER.lower()
    root_url = base if r["name"].lower() == OWNER.lower() + ".github.io" else base + r["name"] + "/"
    out.append(dict(name=sp["title"] or r["name"], repo_name=r["name"], description=sp["description"] or r.get("description") or "", url=root_url + sp["main"],
                    also=[dict(name=n, url=root_url + ("" if n.lower() == "index.html" else n)) for n in sp["extra"]],
                    repo=r["html_url"], created=r["created_at"], pushed=r["pushed_at"]))
    print("added:", r["name"], "->", root_url + sp["main"], ("(also " + ", ".join(sp["extra"]) + ")") if sp["extra"] else "")
out.sort(key=lambda x: x["name"].lower())
json.dump(out, open("repos.json", "w"), indent=2)
print("%d pages written to repos.json" % len(out))
