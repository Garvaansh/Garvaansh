# Third-party notices

## YourTomo

- Repository: https://github.com/knowprasad/YourTomo
- License: MIT License, Copyright (c) 2026 Shubham Prasad (prsdx)
- Reviewed: 2026-12-31 (`src/state.ts`, `src/sprites.ts`, `src/render.ts`, `LICENSE`)

Use in this repository:

- The footer's animation states are modelled on YourTomo's state machine
  (`VALID_STATES`: overheat, release, zoomies, sleeping, hibernating, sick,
  content, hungry, grumpy) and its general behaviour ideas: an activity-driven
  cat, discrete frame poses, and pure SMIL animation for GitHub README images.
- No YourTomo source code, sprite art, SVG markup or banner layout is copied
  or vendored. `scripts/update_footer.py` and the footer pixel sprites are
  original work for the Midnight Plum design.
- Because no substantial portion of YourTomo is reused, its license does not
  impose a notice requirement here. The MIT notice is reproduced below for
  reference and good practice. This file is the attribution record; the footer
  SVG has no visible credit strip.

```
MIT License

Copyright (c) 2026 Shubham Prasad (prsdx)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Font outlines in assets/header.svg

- Jost — SIL Open Font License 1.1
- Playfair Display — SIL Open Font License 1.1

The headline uses locally generated glyph outlines embedded in the SVG. No
remote font files are loaded. Footer text uses a local monospace stack with no
embedded font.

## Technology badge marks

The 23 Simple Icons marks are sourced from the Simple Icons SVG catalog at
commit [`bdb4f106a53f2468024038146b41b590200caa87`](https://github.com/simple-icons/simple-icons/tree/bdb4f106a53f2468024038146b41b590200caa87/icons).
The original vector paths and viewBoxes are retained. All marks use the rose
palette fill `#EAB8D2`, except Next.js and NumPy, which use white for contrast
on the dark plum surface. Inclusion is not a statement of proficiency,
sponsorship or endorsement.

Simple Icons is under CC0, but its [disclaimer](https://github.com/simple-icons/simple-icons/blob/develop/DISCLAIMER.md) says that this does **not** mean every included brand icon is CC0. The pinned catalog metadata identifies JavaScript as MIT and Git as CC-BY-3.0; most other badge marks have no individual license value in that snapshot. The marks remain owned by their respective brand owners. Review current brand terms before publishing or making an endorsement claim; palette recolors are visual samples and are not owner-approved artwork.

| Badge | Simple Icons slug | Catalog license metadata |
| --- | --- | --- |
| C++ | `cplusplus` | Not specified |
| Go | `go` | Not specified |
| TypeScript | `typescript` | Not specified |
| JavaScript | `javascript` | MIT; notice below |
| Python | `python` | Not specified |
| React | `react` | Not specified |
| Next.js | `nextdotjs` | Not specified |
| Tailwind CSS | `tailwindcss` | Not specified |
| Vite | `vite` | Not specified |
| Node.js | `nodedotjs` | Not specified |
| Express | `express` | Not specified |
| FastAPI | `fastapi` | Not specified |
| PostgreSQL | `postgresql` | Not specified |
| MongoDB | `mongodb` | Not specified |
| Redis | `redis` | Not specified |
| TensorFlow | `tensorflow` | Not specified |
| OpenCV | `opencv` | Not specified |
| Pandas | `pandas` | Not specified |
| NumPy | `numpy` | Not specified |
| Docker | `docker` | Not specified |
| Git | `git` | CC-BY-3.0; attribution below |
| Nginx | `nginx` | Not specified |
| Electron | `electron` | Not specified |

Notable brand references include [Go](https://go.dev/brand), [TypeScript](https://www.typescriptlang.org/branding), [Next.js](https://vercel.com/geist/brands), [Tailwind CSS](https://tailwindcss.com/brand), [Node.js](https://nodejs.org/en/about/branding), [PostgreSQL](https://www.postgresql.org/about/policies/trademarks/), [OpenCV](https://opencv.org/media-kit/), and [NumPy](https://github.com/numpy/numpy/blob/main/branding/logo/logoguidelines.md).

### JavaScript icon notice

The JavaScript icon's catalog source is [`logo.js`](https://github.com/voodootikigod/logo.js/tree/1544bdeed6d618a6cfe4f0650d04ab8d9cfa76d9), licensed under MIT.

```
The MIT License (MIT)

Copyright (c) 2011 Christopher Williams <chris@iterativedesigns.com>

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### Git icon attribution

The Git logo is by Jason Long, sourced via Simple Icons from [git-scm.com/community/logos](https://git-scm.com/community/logos), licensed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The badge keeps the logo geometry and changes its fill to the rose theme color.

## Fiber fallback

No Fiber entry exists in the pinned Simple Icons catalog. Fiber's repository README says its official logo is by Vic Shóstak and licensed CC BY-SA 4.0; the code has a separate MIT license. The badge is text-only and does not copy or modify that mark.

## Social marks

- **Portfolio:** the simple globe outline is an original generic symbol.
- **LinkedIn:** the black and white `InBug` PNGs are from LinkedIn's [official downloads](https://brand.linkedin.com/downloads). The guidelines permit members to use the `[in]` mark as a hyperlink to their own profile and in social-icon lineups; the supplied colors are used unchanged.
- **Discord:** the black and white symbols are official SVGs from [Discord's brand page](https://discord.com/branding); the supplied versions are used unchanged.
