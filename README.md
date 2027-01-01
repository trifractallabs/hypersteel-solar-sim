# Hypersteel Solar System — REBOUND N-body

Long-term stability simulation of the Hypersteel solar system using [REBOUND](https://rebound.hanno-rein.de/).

## Canon setup (from Hypersteel design notes)

- **No Mercury.** A dense inner asteroid belt occupies the Mercury slot (torn planetoid or empty disk; the “what the fuck” discovery happened only after decent telescopes ~1950 in-universe).
- Venus and Earth roughly as modern.
- **Enyo and Mars are the Twins**, a binary near Mars's real orbit, captured together ~3.9 Gya (no Phobos/Deimos, junk at the Lagranges).
- **Enyo** is a rocky, light-metal-rich silicate planet from near the frost line (~2.7 AU), captured with Mars. ~0.9 Earth mass, strong field. In-universe never called Uranus.
- Mars is tidally locked to Enyo; Enyo spins freely.
- Jupiter, Saturn, Neptune roughly standard.
- Main belt still present (Ceres “doubled for flavor”).

## Configurations

The Twins setup is chosen with `--config` (on any script) or the `HYPERSTEEL_CONFIG` environment variable. The default is **retrograde**.

| Config | Twins' barycenter | Mars around Enyo | Direction | Timestep |
|---|---|---|---|---|
| `retrograde` (default) | real Mars orbit (a = 1.52380 AU, e = 0.09338, JPL Horizons, 2026-12-31 TDB) | a = 0.007 AU (~1.05 million km), e = 0.02 | retrograde, coplanar with the Twins' orbit (i ≈ 178.15°, node + 180°) | 0.001 yr |
| `prograde` | same | a = 0.007 AU, e = 0.02 | prograde, coplanar (i ≈ 1.85°) | 0.001 yr |
| `legacy` | Enyo itself in the old Uranus slot (a = 19.191 AU, e = 0.0472) | a = 0.04 AU, e = 0.03 | prograde | 0.005 yr |

In the Twins configs the binary is placed with its **barycenter** on the heliocentric orbit: Enyo is put on the real Mars orbit relative to the Sun, Mars is added relative to Enyo, then both are shifted by the mass ratio so their center of mass stays on that orbit. There is only one Mars; it is Enyo's companion. The legacy config keeps the old placement (Enyo itself on the Uranus-slot orbit) exactly as it was.

The binary period at 0.007 AU is 0.3367 yr (123.0 days). The old default dt = 0.005 yr is far too coarse for that, so the Twins configs use dt = 0.001 yr (about 1/340 of the period).

```bash
python hypersteel_sim.py                          # retrograde (default), 20 000 yr
python hypersteel_sim.py --config prograde        # prograde Twins
python hypersteel_sim.py --config legacy 1000     # old Uranus-slot setup, 1000 yr
HYPERSTEEL_CONFIG=prograde python hypersteel_sim.py
```

## Quick start

```bash
pip install -r requirements.txt
python hypersteel_sim.py          # 20 000 years (default)
python hypersteel_sim.py 1000     # shorter run
```

Output lands in `output/elements.npz` (time series of a, e, i, Ω, ω, f for the tracked bodies, plus the config name). Twins configs sample 12 times per binary orbit so the GIF shows Mars looping around Enyo; legacy keeps the old 100 yr cadence.

## Live view (recommended)

```bash
python live.py              # runs until Ctrl-C
python live.py --config prograde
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
python sweep_enyo_mars.py                          # default config, 0.004–0.009 AU, 20 000 yr each
python sweep_enyo_mars.py --config prograde 20000  # same separations, prograde
python sweep_enyo_mars.py --config legacy          # old grid, 1000 yr each
python sweep_enyo_mars.py 20000 0.004 0.009        # years, a_min, a_max
```

The sweep uses the active config's direction and heliocentric orbit, and samples through each run so a pair that breaks up and comes back is still caught.

## Stability results at 0.007 AU

All runs below use IAS15 and start with binary e = 0.02. "Net drift" compares the mean of Mars's semi-major axis around Enyo over the last 5% of samples with the first 5%.

- **retrograde, 0.007 AU, 100 000 yr:** stays bound. Net drift −0.0028%. Peak eccentricity 0.198 (reached near 7 000 yr; it cycles between about 0.0001 and 0.198). Inclination stays within 178.14–178.52°. The barycenter's heliocentric a drifts by +0.0000%. Binary period 0.3367 yr (122.98 days).
- **prograde, 0.007 AU:** does **not** stay bound. Mars is stripped from Enyo after about 1.2 yr (about 3.5 binary orbits), with both IAS15 and WHFast. At 0.007 AU the separation is 0.46 of the Twins' Hill radius (≈0.0153 AU), past the prograde stability limit.

Separation sweep (IAS15):

| Separation (AU) | Fraction of Hill radius | Prograde | Retrograde |
|---|---|---|---|
| 0.002–0.0045 | 0.13–0.29 | bound, 3 000 yr, peak e ≤ 0.10 | — |
| 0.004 | 0.26 | bound, 3 000 yr | bound, 20 000 yr, peak e 0.055 |
| 0.005 | 0.33 | bound, 100 000 yr, net +0.0005%, peak e 0.141 | bound, 20 000 yr, peak e 0.087 |
| 0.0055 | 0.36 | bound, 100 000 yr, net +0.0010%, peak e 0.219 | — |
| 0.0058 | 0.38 | bound over 100 000 yr but ragged: net −0.58%, peak e 0.615 | — |
| 0.006 | 0.39 | unbound at 268 yr | bound, 20 000 yr, peak e 0.134 |
| 0.0065 | 0.43 | unbound at 1.9 yr | — |
| 0.007 | 0.46 | unbound at 1.2 yr | bound, 100 000 yr, peak e 0.198 |
| 0.008 | 0.52 | — | bound, 20 000 yr, peak e 0.291 |
| 0.009 | 0.59 | — | bound, 20 000 yr, peak e 0.399 |
| 0.010 | 0.65 | — | bound, 20 000 yr, peak e 0.528, net −0.012% |

So a prograde binary at 0.007 AU breaks up almost immediately; prograde is clean up to about 0.0055 AU, marginal at 0.0058 AU, and breaks up by 0.006 AU. Retrograde stays bound across the whole 0.004–0.010 AU range over 20 000 yr, but past about 0.008 AU the Sun pumps the eccentricity up strongly.

## Long-term stability check

```bash
python long_stability.py                          # 50 000 yr, default config (retrograde)
python long_stability.py --config prograde        # prograde Twins
python long_stability.py --config legacy 10000    # old Uranus-slot setup
python long_stability.py 50000 0.006 0.02         # years, a_binary, e_binary
python long_stability.py 100000 --integrator ias15 --save run.npz
```

Reports whether Mars stays bound to Enyo, the net drift of Mars's semi-major axis around Enyo (mean of the last 5% of samples vs the first 5%), the peak eccentricity, the inclination range, the binary period, and the drift of the Twins' barycenter around the Sun. Net change is over the actual run, not extrapolated.

Ceres is set to 2× real mass (flavor only; still dynamically irrelevant).

## Make a GIF (optional)

After a finite run finishes:

```bash
python make_gif.py
```

This produces `output/hypersteel.gif`, labeled with the config stored in the npz. The projection includes inclination and node, so a retrograde Mars is drawn going the other way around Enyo. The default trail is short; if outer planets turn into a spirograph, lower the `trail` argument inside `make_gif.py`.

## Notes

- Units: AU, solar masses, years (`G = 4π²`).
- Default integrator: WHFast with 11th-order symplectic correctors. dt = 0.001 yr for the Twins configs, 0.005 yr for legacy. `--integrator ias15` is available in `long_stability.py`.
- The Twins' Hill radius at 1.52 AU is about 0.0153 AU, so 0.007 AU is about 0.46 of it.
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

The chart is hand-maintained, not generated by the sim. It is set to the default `retrograde` config: Enyo follows real Mars's heliocentric elements (JPL Horizons, same epoch), and Mars is the companion at 0.007 AU with i = 178.15°, node 229.48°, a retrograde orbit coplanar with the Twins' orbit. The chart format adds a satellite to its primary's position, so Enyo is drawn on the barycenter orbit; the real barycenter is offset from Enyo by about 0.00074 AU (the sim applies that shift, the chart does not). The chart has no real Mars of its own, so there is only one Mars.
