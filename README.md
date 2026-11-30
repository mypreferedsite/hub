# Pages hub
One page that lists every repository of this account that has GitHub Pages enabled, and opens its start page.

Setup: 1) create a repository (e.g. `hub`) with these files, 2) Settings > Pages > deploy from branch `main`,
3) Settings > Actions > General > Workflow permissions > "Read and write", 4) Actions > "Update page list" > Run workflow.
The list refreshes every 6 hours and whenever you push. Optional: add a secret `GH_PAT` to include private repositories.

## Choosing the main page of a repository
By default a card opens `index.html`, else `start.html`, `strat.html`, `main.html`, `home.html` (edit START_NAMES in update_repos.py),
else the first .html file. If a repository has several of these, the others appear as "Also:" links on the same card.
To choose explicitly, add a file `hub.json` to the root of that repository:
    {"start": "start.html", "title": "My nice title", "description": "Short text", "hidden": false}
All four keys are optional; `"hidden": true` keeps the repository off the hub.
