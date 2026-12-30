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
python live.py          # runs until Ctrl-C
python live.py 5000     # or a finite number of years
```

Then open **http://localhost:1234** in a browser. You get REBOUND’s interactive 3D view while the integration runs. Much clearer than a long-trail GIF.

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
