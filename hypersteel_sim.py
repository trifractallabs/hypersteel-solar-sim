#!/usr/bin/env python3
"""
Hypersteel Solar System — long-term N-body stability simulation using REBOUND.

Canon summary (from design notes):
- No Mercury. Dense inner asteroid belt occupies the Mercury slot
  (torn planetoid / empty disk slot; noticed only after decent telescopes).
- Venus, Earth roughly standard.
- Mars is a close companion to enyo (binary; daily weather jumpy;
  no Phobos/Deimos, junk at Lagranges; Ceres doubled for flavor).
- enyo: captured/stripped ice-giant core in the real-world Uranus slot.
  ~0.9 Earth mass (compact iron-heavy preferred), strong field.
  Never called Uranus in-universe.
- Jupiter, Saturn, Neptune roughly standard.
- Main belt still present (Ceres flavor).

Units: AU, solar masses, years (G = 4π²).
Integrator: WHFast (symplectic) for long-term; falls back to MERCURIUS if
close encounters are expected. Default run is 20 000 years.
"""

import os
import sys
import numpy as np
import rebound

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
YEARS = 20000.0          # integration time (years)
DT = 0.005               # timestep (years) — ~1/120 of Venus period
OUTPUT_EVERY = 100.0     # save orbital elements every N years
INTEGRATOR = "whfast"    # "whfast" or "mercurius"
SAFE_MODE = False        # set True for debugging (slower)
CORRECTED = 11           # symplectic corrector order for WHFast

# Masses in solar masses
M_SUN = 1.0
M_VENUS = 2.447e-6       # ~0.815 M_Earth
M_EARTH = 3.003e-6
M_MARS = 3.227e-7        # ~0.107 M_Earth
M_JUPITER = 9.545e-4
M_SATURN = 2.858e-4
M_enyo = 0.9 * M_EARTH # ~0.9 M_Earth compact iron-heavy core
M_NEPTUNE = 5.149e-5

# Semi-major axes (AU) — approximate modern values
A_VENUS = 0.7233
A_EARTH = 1.0000
A_JUPITER = 5.2028
A_SATURN = 9.5370
A_enyo = 19.191        # Uranus slot
A_NEPTUNE = 30.069

# Eccentricities (approximate)
E_VENUS = 0.0068
E_EARTH = 0.0167
E_JUPITER = 0.0489
E_SATURN = 0.0565
E_enyo = 0.0472
E_NEPTUNE = 0.0086

# Enyo–Mars binary (game-stable close companion).
# Hill radius of the pair at 19.2 AU is ~0.19 AU.
# 0.015 AU ≈ 0.08 Hill — tight enough for jumpy weather / tidal heat,
# loose enough that the pair stays bound for >>20 kyr under the giants.
# Mutual period ≈ 1.1 years.
A_MARS_AROUND_enyo = 0.015
E_MARS_AROUND_enyo = 0.03

# Representative inner-belt bodies (Mercury slot, ~0.3–0.5 AU).
# Total mass << Mercury so they do not dominate; mainly for visual/stability
# of the belt region. Ceres-class masses are tiny.
INNER_BELT = [
    # (a, m_sun, e, name)
    (0.35, 1e-10, 0.1, "InnerBelt_A"),
    (0.40, 2e-10, 0.15, "InnerBelt_B"),
    (0.45, 1e-10, 0.08, "InnerBelt_C"),
]

# Optional main-belt markers (Ceres doubled for flavor)
MAIN_BELT = [
    (2.77, 9.4e-10, 0.08, "Ceres"),   # ~2× Ceres mass
    (2.36, 1.3e-10, 0.09, "Vesta"),
]

# ---------------------------------------------------------------------------
# Build simulation
# ---------------------------------------------------------------------------
def build_sim():
    sim = rebound.Simulation()
    sim.G = 4.0 * np.pi**2   # AU, Msun, years
    sim.integrator = INTEGRATOR
    sim.dt = DT
    if INTEGRATOR == "whfast":
        sim.integrator.safe_mode = 1 if SAFE_MODE else 0
        sim.integrator.corrector = CORRECTED
    elif INTEGRATOR == "mercurius":
        # MERCURIUS settings if needed
        pass

    # Sun
    sim.add(m=M_SUN, name="Sun")

    # Venus
    sim.add(m=M_VENUS, a=A_VENUS, e=E_VENUS, name="Venus")

    # Earth
    sim.add(m=M_EARTH, a=A_EARTH, e=E_EARTH, name="Earth")

    # Inner asteroid belt (Mercury slot)
    for a, m, e, name in INNER_BELT:
        sim.add(m=m, a=a, e=e, name=name)

    # Main belt markers
    for a, m, e, name in MAIN_BELT:
        sim.add(m=m, a=a, e=e, name=name)

    # Jupiter
    sim.add(m=M_JUPITER, a=A_JUPITER, e=E_JUPITER, name="Jupiter")

    # Saturn
    sim.add(m=M_SATURN, a=A_SATURN, e=E_SATURN, name="Saturn")

    # enyo (Uranus slot)
    sim.add(m=M_enyo, a=A_enyo, e=E_enyo, name="enyo")

    # Mars as close companion of enyo
    # primary= references the last-added body (enyo)
    sim.add(
        primary=sim.particles["enyo"],
        m=M_MARS,
        a=A_MARS_AROUND_enyo,
        e=E_MARS_AROUND_enyo,
        name="Mars",
    )

    # Neptune
    sim.add(m=M_NEPTUNE, a=A_NEPTUNE, e=E_NEPTUNE, name="Neptune")

    sim.move_to_com()
    return sim


# ---------------------------------------------------------------------------
# Run and record
# ---------------------------------------------------------------------------
def run(years=YEARS, out_dir="output"):
    os.makedirs(out_dir, exist_ok=True)
    sim = build_sim()

    # Named bodies we care about for stability metrics
    names = ["Venus", "Earth", "Jupiter", "Saturn", "enyo", "Mars", "Neptune"]
    # Also track a couple of belt particles
    names += [b[3] for b in INNER_BELT[:1]] + [b[3] for b in MAIN_BELT[:1]]

    times = np.arange(0.0, years + OUTPUT_EVERY, OUTPUT_EVERY)
    records = {n: [] for n in names}
    records["time"] = []

    print(f"Hypersteel solar system — integrating {years:.0f} yr")
    print(f"Integrator: {INTEGRATOR}, dt={DT} yr, N={sim.N}")
    print(f"Output every {OUTPUT_EVERY:.0f} yr → {out_dir}/")
    print("-" * 60)

    for t in times:
        sim.integrate(t, exact_finish_time=0)
        records["time"].append(sim.t)
        for n in names:
            try:
                p = sim.particles[n]
                o = p.orbit(primary=sim.particles["Sun"] if n != "Mars" else sim.particles["enyo"])
                records[n].append((o.a, o.e, o.inc, o.Omega, o.omega, o.f))
            except Exception:
                records[n].append((np.nan, np.nan, np.nan, np.nan, np.nan, np.nan))

        if t % (OUTPUT_EVERY * 10) == 0 or t == times[-1]:
            print(f"  t = {t:8.0f} yr   (N={sim.N})")

    # Save
    np.savez(
        os.path.join(out_dir, "elements.npz"),
        time=np.array(records["time"]),
        **{n: np.array(records[n]) for n in names},
    )

    # Simple stability report
    print("-" * 60)
    print("Stability summary (final a, e relative to initial):")
    for n in names:
        arr = np.array(records[n])
        if np.any(np.isnan(arr[:, 0])):
            print(f"  {n:12s}  LOST or error")
            continue
        a0, e0 = arr[0, 0], arr[0, 1]
        af, ef = arr[-1, 0], arr[-1, 1]
        da = (af - a0) / a0 * 100 if a0 else 0
        de = ef - e0
        print(f"  {n:12s}  a={af:8.4f} AU  (Δa={da:+6.2f}%)  e={ef:.4f}  (Δe={de:+.4f})")

    print(f"\nData written to {out_dir}/elements.npz")
    print("Done.")
    return records


if __name__ == "__main__":
    years = float(sys.argv[1]) if len(sys.argv) > 1 else YEARS
    run(years=years)
