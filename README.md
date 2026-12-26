# DuetCopy

A Duet-style arcade game made with pygame. Rotate the two balls so that neither one touches a falling bar.

![Two balls on a ring turning past falling bars](media/gameplay.gif)

## Run

You need Python 3.10 or newer, on Windows, macOS or Linux.

```
git clone https://github.com/jtayped/DuetCopy
cd DuetCopy
```

With [uv](https://docs.astral.sh/uv/):

```
uv run main.py
```

With pip:

```
python -m pip install pygame-ce
python main.py
```

If the original `pygame` is installed in the same environment, uninstall it first (`python -m pip uninstall pygame`). Both packages install under the name `pygame`.

## Play

Bars arrive on the beat of the music, and the ring makes exactly half a turn per beat. If you time it right, holding one direction carries you through a whole run of bars. Then the pattern changes and you have to turn back, wait or find the timing again.

Each wave is the same on every attempt, so you can learn it. The patterns get harder until wave 5 and the tempo rises until wave 8. Paint from your crashes stays on the bars until you go back to the menu.

Passing close to a bar without touching it raises the score multiplier, up to x5. After 8 beats without a near miss it drops back to x1.

The menu lets you start from any wave you have reached. Each starting wave has its own best score.

| Input | Action |
|---|---|
| A, Left, or hold the left half of the window | Rotate counterclockwise |
| D, Right, or hold the right half of the window | Rotate clockwise |
| Left, Right in the menu | Choose the starting wave |
| Esc | Pause (any key or click resumes after a short countdown) |
| Q while paused | Back to the menu |
| M | Mute |
| F11 | Fullscreen |

The game also pauses when its window loses focus. Runs of 15 points or more are saved to `scores.csv` in the game's folder.

## Add a pattern

Obstacles are written as short patterns in `patterns.py`, in beats. Most patterns can be passed by holding one direction. Mark the others with `hold=False`. The tests check that, and use a solver to make sure that every pattern and the first 12 waves can be survived.

## Test

```
uv run -m unittest
```

## Credits

Inspired by [Duet](https://www.duetgame.com/) by Kumobius. This is a fan project, not connected to them, and it uses none of their code, art or music.

## License

[MIT](LICENSE)
