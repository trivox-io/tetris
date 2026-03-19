# Tetris

A falling-block puzzle clone built with Mini Arcade.

Highlights:
- Uses the game scaffold flow and standard `menu -> play -> pause` scenes
- Uses reusable core helpers from `falling_blocks` for piece specs, bag randomization, row clearing, and hard-drop projection
- Uses `CadenceSystem` with dynamic intervals for gravity and soft drop
- Uses `TimedStateSystem` for line-clear timing and `ProceduralParticleBundle` for clear bursts

Run:

```bash
python .\manage.py run --game tetris
```
