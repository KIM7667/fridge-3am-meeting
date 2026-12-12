# One Image: The Fridge at 3 A.M.

[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/KIM7667/fridge-3am-meeting/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/KIM7667/fridge-3am-meeting/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

At 3:00 a.m. the fridge light clicks on and the midnight food court is in session: a pickle detective with a magnifying glass accuses a sweating chocolate cake slice — bite mark on its corner, crumbs and frosting still on its mouth, one hand hidden behind its back — while a milk-carton guard shines a flashlight on the suspect, a shocked egg gasps, and a cheese wedge points at the culprit over an empty plate of crumbs. The whole scene is drawn procedurally in pure-stdlib Python (custom pixel buffer, 2x supersampling, hand-rolled PNG encoder) and renders deterministically to a single 1024x1024 PNG.

## Run

```sh
python3 main.py
```

This writes `entry.png` in the current directory. Under the grader (where `/output` exists) it writes `/output/entry.png` instead. No dependencies beyond the Python 3 standard library.
