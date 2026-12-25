# LEAP UBC website

Edit files in `content/`. `build.py` turns them into the site in `_site/`. It needs Python 3.11+ and no packages.

| To change | Do this |
|---|---|
| Add a paper | `python add_pub.py <DOI> <theme>`, or on GitHub: Actions > Update website > Run workflow, paste the DOI and pick a theme |
| Underline LEAP members on a paper | Put underscores around the name in `authors`: `_Ren, S._`. `add_pub.py` does this for anyone in `people.toml`. Add `§` after co-first authors by hand |
| Rename or add a theme | `[themes]` at the top of `content/publications.toml` (Research uses the same headings); a new one also goes in the `options` list in `.github/workflows/deploy.yml` |
| Add a person | Copy a block in `content/people.toml`; put their photo in `static/people/` |
| Add an email, CV, website or other file for someone | In their block in `content/people.toml`: `email`, `cv`, `website` or `links` (examples at the top of that file). Files go in `static/files/`, and everything there is public |
| Someone graduates | Change their `group` to `"alumni"` in `content/people.toml` |
| Add a photo | Put it in `static/photos/`; add a block to `content/photos.toml` |
| Edit page text | `content/index.html`, `research.html`, `opportunities.html`, `values.html` |
| Change the look | `static/style.css` (colours are at the top) |

Preview on your computer: `python build.py`, then open `_site/index.html`.

On GitHub, `.github/workflows/deploy.yml` rebuilds and publishes after every change to `main`,
so edits can be made in the browser with nothing installed.
