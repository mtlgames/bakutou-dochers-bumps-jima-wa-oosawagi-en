# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers in the harness prompt.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-22 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-22 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-22 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-22 | Abbreviations | engine work first (default), abbreviate | Skill default, not asked: full names, engine work before shortening. |
| D5 | 2026-12-22 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). Keep the Japanese logo only if it has no official English version. |
| D6 | 2026-12-22 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-22 | Release | publish, stop at zip | Stop at a built and verified zip; never run `gh release create` or change the repo's visibility. Replaced by D10. |
| D8 | 2026-12-22 | Review agent | claude, codex, opencode, antigravity | `antigravity:gemini-4-neon-high` through the skill's `review_agent.py`. The harness prompt's setting wins over this row. |
| D9 | 2026-12-22 | Logo, applying D5 (the agent's call, the user was not asked) | redraw all, keep the lettering only, keep all | No official English title found, so 爆投ドッチャーズ stays; the ribbon subtitle is English on the title screen; the dim logo wallpaper (B2) stays. |
| D10 | 2026-12-24 | Release v1.0, after the user's own QA session | (the user's order) | "All good": publish v1.0, then clean up. The repo goes public with it. Later versions still wait for the user's word. |
