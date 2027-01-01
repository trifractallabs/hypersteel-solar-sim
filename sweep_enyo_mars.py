#!/usr/bin/env python3
"""
Sweep Enyo–Mars binary parameters to see what stays stable.

Varies the mutual semi-major axis and eccentricity of Mars around Enyo,
integrates each case for a fixed time, and reports whether the pair
remains bound. The direction (prograde/retrograde) and the Twins'
heliocentric orbit come from the active config.

Usage:
    python sweep_enyo_mars.py                          # config's default grid
    python sweep_enyo_mars.py --config prograde 20000  # longer per case
    python sweep_enyo_mars.py 20000 0.004 0.009        # years, a_min, a_max
"""

import sys
import numpy as np

import hypersteel_sim as hs
from hypersteel_sim import build_sim

# Legacy grid (Uranus slot)
A_GRID_LEGACY = [0.002, 0.005, 0.01, 0.02, 0.05, 0.1]
E_GRID_LEGACY = [0.0, 0.05, 0.1, 0.2, 0.4]

# Twins grid: separation around the 0.007 AU candidate
A_GRID_TWINS = [0.004, 0.005, 0.006, 0.007, 0.008, 0.009]
E_GRID_TWINS = [0.02]


def build_with_binary(a_mars, e_mars, integrator=None):
    """Build the active config with a custom Enyo–Mars binary."""
    return build_sim(a_binary=a_mars, e_binary=e_mars, integrator=integrator)


def check_stability(sim, years, sample_every):
    """Integrate, sampling the binary, and return a short status string."""
    enyo = sim.particles["enyo"]
    mars = sim.particles["Mars"]
    a_bc0 = hs.twins_barycenter_orbit(sim).a
    a_vals, e_vals = [], []
    n = max(1, int(np.ceil(years / sample_every)))
    for k in range(n + 1):
        try:
            sim.integrate(min(k * sample_every, years), exact_finish_time=1)
            o = mars.orbit(primary=enyo)
        except Exception as e:
            return f"CRASH/LOST ({e})", False
        if not np.isfinite(o.a) or o.a <= 0 or o.e >= 1.0:
            return f"UNBOUND at t={sim.t:.0f} yr", False
        a_vals.append(o.a)
        e_vals.append(o.e)
    a_vals = np.array(a_vals)
    w = max(1, len(a_vals) // 20)
    drift = (a_vals[-w:].mean() - a_vals[:w].mean()) / a_vals[:w].mean()
    bc = hs.twins_barycenter_orbit(sim)
    dbc = abs(bc.a - a_bc0) / a_bc0 * 100
    ok = abs(drift) < 0.02 and max(e_vals) < 0.5
    return (f"bound  a {a_vals[0]:.5f}→{a_vals[-1]:.5f}  net Δa/a={drift*100:+.3f}%  "
            f"peak e={max(e_vals):.3f}  bary Δa={dbc:.2f}%"), ok


def main(years=None, a_min=None, a_max=None):
    twins = hs.CONFIG["barycenter"] == "mars"
    if years is None:
        years = 20000.0 if twins else 1000.0
    if a_min is not None and a_max is not None:
        a_list = list(np.linspace(a_min, a_max, 6))
    else:
        a_list = A_GRID_TWINS if twins else A_GRID_LEGACY
    e_list = E_GRID_TWINS if twins else E_GRID_LEGACY

    print(f"Enyo–Mars stability sweep  ({years:.0f} yr per case)")
    print(f"Config: {hs.CONFIG_NAME} — {hs.CONFIG['description']}")
    print(f"a grid: {[round(float(a), 4) for a in a_list]}")
    print(f"e grid: {e_list}")
    print("-" * 70)

    for a in a_list:
        sample = hs.binary_period(float(a)) / 8.0
        for e in e_list:
            sim = build_with_binary(float(a), e)
            status, ok = check_stability(sim, years, sample)
            flag = "OK " if ok else "BAD"
            print(f"a={a:6.4f} AU  e={e:4.2f}  →  {flag}  {status}", flush=True)

    print("-" * 70)
    print("Done. OK = stayed bound with |net Δa/a| < 2% and peak e < 0.5.")


if __name__ == "__main__":
    args = hs.configure_from_argv()
    years = float(args[0]) if len(args) > 0 else None
    a_min = float(args[1]) if len(args) > 1 else None
    a_max = float(args[2]) if len(args) > 2 else None
    main(years=years, a_min=a_min, a_max=a_max)
