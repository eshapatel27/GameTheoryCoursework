# How to not be shit at Shithead: code

This is the code for the Section 5 of our Game Theory group report.

## Contents

| File | What it does |
|---|---|
| `01_endgame_optimal_play.ipynb` | Sections 5.1 to 5.3: retrograde analysis on a small example, the blunder rate, win rate against an optimal opponent, why $L$ blunders, and the head-to-head tournament |
| `02_facedown_endgames.ipynb` | Section 5.4: endgames with face-down cards as chance nodes |
| `shithead/rules.py` | Cards and legal plays (Section 1.1) |
| `shithead/endgame.py` | The endgame $\mathcal{G}_E$: move generation, the retrograde-analysis solver, and the experiments |
| `shithead/strategies.py` | The strategies $L$, $H$, $P$ (Section 3), $LP$ and $L^{+}$ (Section 5) |
| `shithead/facedown.py` | Endgames with face-down cards: value-iteration solver, strategies and experiments |

The notebooks are saved with their outputs, so they can be read without running anything.
