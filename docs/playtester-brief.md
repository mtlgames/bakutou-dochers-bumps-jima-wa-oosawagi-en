# Playtester brief - Bakutou Dochers: Bumps-jima wa Oosawagi

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, a goal, a turn budget (default 80 calls). Stop at the goal or the
  budget, whichever comes first.
- `glossary.md` for names, `docs/bugs.md` for known bugs: don't report an open one again; do report a ticked one that
  is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom ROM --wait 1100         # once: cold boot to the title, step 0000
python -X utf8 tools/skill.py play.py SESSION start                         # press Start, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION "right*45" a                  # hold right 45 frames, then A
python -X utf8 tools/skill.py play.py SESSION --wait 900 --every 60         # watch a scene: contact sheets too
python -X utf8 tools/skill.py play.py SESSION --back 2                      # undo 2 steps
```
Each call prints one or more PNG paths. Read them, then decide the next press. Never read a PNG in the same batch of
tool calls as the command that makes it. Never pipe `play.py` through `tail` or `head`: a hook blocks it.
- One to four presses per call. On a new screen, press once and look; batch only on a screen you understand.
- Scrolling pages and profiles move on by themselves: watch them with `--wait` and `--every 60` and read every sheet.
- Stuck (same screen 3 calls in a row after different inputs): try B, Start, then `--back` and take another path. Note
  it if a real player would get stuck too.

## Win cheat (when the dispatch says it is on)
The session was started with `--script tools/debug/warp.lua --var WIN=1`: player 1 wins the round when ONE call stays
in the battle for 180 frames or more. Shorter calls (`--wait 60`) play the fight normally; `--wait 240` ends it.
A cheated win can catch characters in odd poses: not a bug.

## Watch for (each shot)
- Japanese left on screen (except the big logo and its dim wallpaper, kept on purpose); garbage or missing glyphs; text
  clipped by or spilling out of its box; a line cut mid-word, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the option
  does (check by choosing it), a question whose answers don't match.
- Freezes, black screens that last, a cursor that doesn't move, input that does nothing.

## Genre notes
- A party dodgeball game for up to 4 (computer players fill the rest). No dialogue boxes: every text is a full page or
  a label. Buttons in battle: try A, B, X, Y and L/R and write down what each does.
- Title menu: Story, Password, Battle. The title is up about frame 900 of a cold boot; Start does nothing earlier. Left
  alone, the title goes to the rules and the profiles (attract mode).
- Story: 5 stages. A stage is several rounds; the star table counts them. After a stage comes a password.
- "MATCH POINT", the password notes and the marked stage on the map blink: look at more than one frame before
  calling text missing.

## Report
### Route
What you reached, steps used, last step number.
### Issues
Most severe first, one checklist line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it.
Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage, wrong name), wording (reads badly,
misleading). Write "none" when there are none.
### Notes
Controls and screens learned (which button confirms, how a password is entered).
