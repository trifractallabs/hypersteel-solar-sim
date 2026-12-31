# Hypersteel Solar System — REBOUND N-body

Long-term stability simulation of the Hypersteel solar system using [REBOUND](https://rebound.hanno-rein.de/).

## Canon setup (from Hypersteel design notes)

- **No Mercury.** A dense inner asteroid belt occupies the Mercury slot (torn planetoid or empty disk; the “what the fuck” discovery happened only after decent telescopes ~1950 in-universe).
- Venus and Earth roughly as modern.
- **Mars is a close companion of enyo** (binary pair; weather on enyo is jumpy because of it; no Phobos/Deimos, junk at the Lagranges).
- **enyo** is a captured/stripped ice-giant core sitting in the real-world Uranus orbital slot. ~0.9 Earth mass, compact iron-heavy, strong field. In-universe never called Uranus.
- Jupiter, Saturn, Neptune roughly standard.
- Main belt still present (Ceres “doubled for flavor”).

## Quick start

```bash
pip install -r requirements.txt
python hypersteel_sim.py          # 20 000 years (default)
python hypersteel_sim.py 1000     # shorter run
```

Output lands in `output/elements.npz` (time series of a, e, i, Ω, ω, f for the tracked bodies).

## Live view (recommended)

```bash
python live.py              # runs until Ctrl-C
python live.py --slow       # slower wall-clock so you can watch orbits
python live.py 5000         # or a finite number of years
```

Then open **http://localhost:1234** in a browser.

**Browser keys** (press `h` for the full list):
- `Space` — pause / resume
- `w` — toggle orbit lines
- `s` — spheres vs points
- `r` — reset camera
- `q` — quit

Particle sizes are set so the gas giants are larger; the web viewer uses its own coloring.

## Try different Enyo–Mars orbits

```bash
python sweep_enyo_mars.py           # default grid, 1000 yr each
python sweep_enyo_mars.py 2000      # longer per case
python sweep_enyo_mars.py 500 0.005 0.05   # years, a_min, a_max
```

## Recommended stable binary (for the game)

Current defaults in `hypersteel_sim.py`:

- Mutual separation: **0.015 AU** (~2.2 million km)
- Mutual eccentricity: **0.03**
- Mutual period: **~1.1 years**

This is ~0.08 of the pair’s Hill radius at 19 AU (~0.19 AU). Close enough that weather on Enyo is jumpy and Mars feels tidal heat; far enough that the pair stays bound for tens of thousands of years under Jupiter/Saturn/Neptune. Use `sweep_enyo_mars.py` if you want to probe the edges.

## Billion-year stability proxy

Roche (fluid, iron-heavy Enyo) is ~0.0001 AU. Hill radius of the pair is ~0.19 AU.  
Anything from ~0.005–0.03 AU with low eccentricity sits in the safe band.

Earth feels a fractional tug of order 10⁻⁸ from Enyo at conjunction — negligible for orbits, only a tiny secular wobble.

```bash
python long_stability.py                 # 50 000 yr, current defaults
python long_stability.py 10000           # shorter check
python long_stability.py 50000 0.02 0.05 # custom a, e
```

Reports max |Δa|/a and max e.  
**Rule:** max |Δa|/a < 1% and max e < 0.1 over 50 kyr → treat as stable on Gyr scales for the game.

Ceres is set to 2× real mass (flavor only; still dynamically irrelevant).




## Make a GIF (optional)

After a finite run finishes:

```bash
python make_gif.py
```

This produces `output/hypersteel.gif`. The default trail is short; if outer planets turn into a spirograph, lower the `trail` argument inside `make_gif.py` or raise `OUTPUT_EVERY` in the main script so frames are farther apart.

## Notes

- Units: AU, solar masses, years (`G = 4π²`).
- Default integrator: WHFast with 11th-order symplectic correctors, dt = 0.005 yr.
- enyo–Mars separation is set to 0.015 AU (well inside enyo’s Hill sphere at ~19 AU).
- Inner-belt and main-belt bodies are low-mass markers so they do not dominate the dynamics; increase their masses or number if you want a heavier belt.
- For systems that develop close encounters you may want to switch `INTEGRATOR = "mercurius"` in the script.

## Citation

If you publish results that use this setup, please also cite REBOUND (Rein & Liu 2012, Rein & Spiegel 2015, Rein & Tamayo 2015, etc.).

## Chart

The encyclopedia and the realtime sky live in [`system.json`](system.json). Open it on GitHub, or fetch it:

```
https://raw.githubusercontent.com/trifractallabs/hypersteel-solar-sim/main/system.json
```

`clock` is `realtime`. There is no sped-up simulation in this file. Elements are for 2026-12-31 00:00 TDB (JD 2461405.5), ecliptic J2000, astronomical units.

```
jd = unix_ms/86400000 + 2440587.5
mean anomaly (deg) = ma + nDay * (jd - epoch.jd)
```

Enyo uses Uranus’s elements. Mars is the fictional companion at 0.04 AU, not the real Mars orbit. The chart on the site is this same file, drawn at the current time.
