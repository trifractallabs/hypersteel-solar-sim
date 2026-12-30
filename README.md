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

It varies the mutual separation and eccentricity and prints whether Mars stays bound and how much Enyo’s orbit drifts. Hill radius of Enyo at ~19 AU is ~0.27 AU, so separations much larger than ~0.05–0.1 AU start to feel the Sun and the other giants.


## Make a GIF (optional)

After a finite run finishes:

```bash
python make_gif.py
```

This produces `output/hypersteel.gif`. The default trail is short; if outer planets turn into a spirograph, lower the `trail` argument inside `make_gif.py` or raise `OUTPUT_EVERY` in the main script so frames are farther apart.

## Notes

- Units: AU, solar masses, years (`G = 4π²`).
- Default integrator: WHFast with 11th-order symplectic correctors, dt = 0.005 yr.
- enyo–Mars separation is set to 0.01 AU (well inside enyo’s Hill sphere at ~19 AU).
- Inner-belt and main-belt bodies are low-mass markers so they do not dominate the dynamics; increase their masses or number if you want a heavier belt.
- For systems that develop close encounters you may want to switch `INTEGRATOR = "mercurius"` in the script.

## Citation

If you publish results that use this setup, please also cite REBOUND (Rein & Liu 2012, Rein & Spiegel 2015, Rein & Tamayo 2015, etc.).
