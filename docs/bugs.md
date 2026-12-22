# Bugs

Playtest reports, one checklist line each. Ticked = fixed or ruled, with the build or the reason.

## 2026-12-22, release candidate d8ca60bc (4 agent playtesters, about 270 turns)

Played: the whole story with Cook, the second quest with Kyoko, Battle mode on Savanna, Coast and Space, the attract
mode, passwords (typed in, wrong, continued), fair fights, continue and game over. Sessions: `work/playtest/rc1_*`.

- [x] status bar in battle: アウト over the portrait of a player who is out; three playtesters found it (fixed: survey row
  B6, "OUT"; warp `battle_out`)
- [x] stage-clear line P7-14 "Going for a perfect!" reads cut off (fixed: "Aiming for perfection!")

The original does the same, checked beside it: about 5 seconds of black before a stage; the balloon covers the F of "Farm";
"The End" stays until a reset; a computer winner is called PLAYER 4; B does nothing on the character select.
