# Building the profile

`render.py` generates the README and every SVG from local files. The normal render works offline after the Python dependencies are installed. Edit the constants and project list in the script rather than the generated README.

## Preview on Windows

From this repository, with Python 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python render.py
Start-Process .\preview-animated.html
```

For a screenshot of the final frame:

```powershell
$env:STATIC = '1'
.\.venv\Scripts\python render.py
Remove-Item Env:STATIC
Start-Process .\preview\index.html
```

On Linux/macOS, use `STATIC=1 python render.py`. Static cards go in `preview/cards/` so taking a screenshot cannot accidentally replace the animated files. The preview pages use the same image tags as the README. Each animated SVG has its own clock starting when the browser loads it; the delays follow README order rather than scroll position.

## Design inputs

- [Portfolio](https://musa.localplayer.dev/): black and white, Space Grotesk for display, VCR for labels. The local font sources are from the site's `assets/fonts/`; each build subsets them to printable ASCII and embeds WOFF in each SVG. Space Grotesk's license is included alongside it.
- The monochrome project thumbnails come from the site's `assets/projects/`. Each project card links to its public repository. Add a square JPEG at `assets/portrait.jpg` to place a portrait inside the hero's registration marks.

## Daily data

`data/contributions.json` maps ISO dates to GitHub contribution counts. The initial snapshot is from [Musa2609's public contribution calendar](https://github.com/users/Musa2609/contributions). The workflow refreshes it through GitHub GraphQL at **04:27 UTC daily**, using the built-in `GITHUB_TOKEN`, then renders and commits changed files. It can also be run via **Actions → Refresh profile cards → Run workflow** once the workflow is on the default branch. The repository must permit Actions to push commits to that branch.

Both charts use the same 364 completed UTC dates (52 weeks), ending yesterday to exclude a partial day. Monthly totals include only the dates in the window. The streak counts consecutive active days ending on the last date, active days have at least one contribution, and the earliest day wins a tie for busiest. The graph legend gives exact count thresholds. Counts reflect what GitHub exposes to the requesting token.

To refresh locally with a GitHub token already in the environment, run `python render.py --refresh`, then `python render.py`. An incomplete or invalid response fails the refresh before the previous JSON is replaced.
