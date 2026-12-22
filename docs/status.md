# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started). Phase 0 done 2026-12-22.
- **Done:** repo wired (hooks, `rom.sha1`, build/check/smoke commands), MesenCE qa-3 and asar 1.91 in `tools/`, emulator
  selfcheck passed on the original dump (`--selfcheck --frames 1100`; the default 900 is too early, Start is ignored).
  `build.py` only copies the dump so far.
- **Next:** phase 1 recon. Seen so far in a cold boot (`work/qa/boot`, `work/qa/smoke`), all Japanese: title logo and
  its 3-line mode menu; story intro text over the island map; character select with name labels and a prompt; attract
  demo (after about frame 2000 with no input): island name label, then rule text in a framed panel.
- **Open bugs:** none.
- **Not verified:** keyboard input in the Mesen window (the desktop was in use, and the test needs focus). Scripted input
  works. `tools/emu-config/mesen-settings.json` maps arrows, X/Z/S/A = A/B/X/Y, Q/W = L/R, Enter = Start, Right
  Shift = Select. ROM hash not compared with No-Intro.
- **Waiting on the user:** nothing.
