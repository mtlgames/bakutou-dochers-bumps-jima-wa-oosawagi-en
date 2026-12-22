# Story reviewer brief - <Game title>

You read one chapter of a JP->`<target language>` fan translation straight through, in story order, the way a player
meets it, judging what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before
  judging, in passes (Read with offset/limit) if over ~4 KB, until you reach its last line, `## END - N entries`.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voice per character),
  `glossary.md` (rulings at the top).

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
Everything you need is in this prompt; you can't open files. Game: "Bakutou Dochers: Bumps-jima wa Oosawagi" (Super
Famicom, BPS, 1994), a children's four-player dodgeball-like arena game. Target language: English.
Facts: the text is drawn as pictures at about 7 px a character. Line limits: rules 144 px (4 lines), profiles 200 px
(4 lines, about 27 characters each), stage and character names 64 px, battle setup headings about 118 px, prologue 240 px
(12 lines). A suggested line must fit. `\n` = line break, `[h]..[/h]` = highlighted words. S8 "WINNER" is drawn as WIN and
NER left and right of the winning character, as the Japanese splits 勝 and ち; S7 DRAW and S9 END are one letter per
sprite (4 and 3 sprites); B3 "WINS" is a vertical heading. B2 stays Japanese by the owner's ruling (no official English
logo). Rule: never invent a fact about the game; if you doubt a reading, say why.
A highlighted run starts on an 8-px cell, so a character right after `[/h]` sits up to 7 px away from it.
