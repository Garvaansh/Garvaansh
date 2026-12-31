# Garvaansh profile README — setup and maintenance

The profile is the root `README.md` plus local assets in `assets/`. To publish, copy `README.md`, `assets/`, `scripts/`, `.github/`, `.gitignore`, `THIRD_PARTY_NOTICES.md`, `SETUP.md` and the project docs into the root of `Garvaansh/Garvaansh` and push.

## Header

- `assets/header.svg` is a self-contained 900 x 276 SVG, generated from `scripts/header-template.svg` by `scripts/update_header.py`. It has outlined headline fonts (Jost and Playfair Display), native SMIL motion and a reduced-motion static layer.
- The bundled header shows fixture repository names marked `sample fixture · not live pins`. The workflow `Refresh profile header` runs every Monday and on manual dispatch, fetches up to six public pinned repositories in pin order, and commits `assets/header.svg` only when it changes.
- The default `GITHUB_TOKEN` is tried first. If it cannot read the user's pins, add a minimally scoped token as the `PROFILE_READ_TOKEN` repository secret. On API failure the last good header is kept.
- Regenerate locally:
  - `python scripts/update_header.py --fixture` (default; `--count 0..6` for other fixture sizes)
  - `python scripts/update_header.py --preview RepoA RepoB`
  - Edit the template for visual changes, then regenerate. Do not edit `assets/header.svg` by hand; automation replaces it.
- GitHub may cache images, so updates are not instant.

## Footer

- `assets/footer.svg` is a self-contained 900 x 168 SVG, generated from `scripts/footer-template.svg` by `scripts/update_footer.py`. It shows an orange cat playing with yarn, a grey tabby eating from a bowl, and a typewriter speech bubble that says "tell your cat I said pspsps.". The 26 s loop uses native SMIL with a reduced-motion static layer.
- The footer is offline and decorative: no live activity data, no footer workflow and no YourTomo assets. State fixtures in `scripts/footer-fixtures.json` exist only for local rendering.
- Regenerate with `python scripts/update_footer.py --state content`. Preview other states with `--state idle|sleeping|zoomies|hungry|release`, or render every fixture with `--all-fixtures DIR`.

## Checks

Run the tests from `scripts/`:

```
python -m unittest test_update_header test_update_footer
```

Validate `.github/workflows/header.yml` with `actionlint` when it is available. Pushes, workflow runs and the live GitHub rendering (camo caching, light/dark icons, reduced motion) must be checked manually on GitHub.

## Attribution and docs

- `THIRD_PARTY_NOTICES.md`: YourTomo inspiration, font outlines, Simple Icons badges, JavaScript and Git notices, Fiber and social marks.
- `DESIGN.md`: approved Midnight Plum visual specification. `TASKS.md`: phase history and verification results. `AGENTS.md`: working rules.
- Future local previews and caches are ignored by `.gitignore`.
