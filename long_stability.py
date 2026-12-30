#!/usr/bin/env python3
"""
Long-term stability proxy for the Enyo–Mars binary.

Integrates for a user-specified time (default 50 000 yr) and reports
the maximum fractional drift in semi-major axis and the peak eccentricity
for Enyo (around the Sun) and Mars (around Enyo).

Rule of thumb used here:
  max |Δa|/a < 1%  and  max e < 0.1   →  "stable on Gyr scales"
  (low divergence over 50 kyr is treated as permanent for game purposes)

Usage:
    python long_stability.py              # 50 000 yr, current defaults
    python long_stability.py 10000        # shorter
    python long_stability.py 50000 0.02 0.05   # years, a_mars, e_mars
"""

import sys
import numpy as np
import rebound

from hypersteel_sim import (
    build_sim, A_enyo, DT, INTEGRATOR,
    A_MARS_AROUND_enyo, E_MARS_AROUND_enyo,
)
from sweep_enyo_mars import build_with_binary


def measure(sim, years, sample_every=100.0):
    """Return max fractional Δa and max e for Enyo (Sun) and Mars (Enyo)."""
    a0_enyo = sim.particles["enyo"].orbit(primary=sim.particles["Sun"]).a
    a0_mars = sim.particles["Mars"].orbit(primary=sim.particles["enyo"]).a

    max_da_enyo = 0.0
    max_da_mars = 0.0
    max_e_enyo = 0.0
    max_e_mars = 0.0

    t = 0.0
    while t < years:
        t = min(t + sample_every, years)
        sim.integrate(t, exact_finish_time=0)

        try:
            oe = sim.particles["enyo"].orbit(primary=sim.particles["Sun"])
            max_da_enyo = max(max_da_enyo, abs(oe.a - a0_enyo) / a0_enyo)
            max_e_enyo = max(max_e_enyo, oe.e)
        except Exception:
            return None  # lost

        try:
            om = sim.particles["Mars"].orbit(primary=sim.particles["enyo"])
            if om.a > 0 and om.e < 1:
                max_da_mars = max(max_da_mars, abs(om.a - a0_mars) / a0_mars)
                max_e_mars = max(max_e_mars, om.e)
            else:
                return None
        except Exception:
            return None

    return {
        "da_enyo": max_da_enyo,
        "e_enyo": max_e_enyo,
        "da_mars": max_da_mars,
        "e_mars": max_e_mars,
    }


def verdict(res):
    if res is None:
        return "UNSTABLE (lost or unbound)"
    # Conservative proxy for Gyr stability
    if res["da_enyo"] < 0.01 and res["da_mars"] < 0.01 and res["e_mars"] < 0.1:
        return "STABLE (Gyr proxy)"
    if res["da_enyo"] < 0.05 and res["da_mars"] < 0.05 and res["e_mars"] < 0.3:
        return "MARGINAL"
    return "UNSTABLE"


def main(years=50000.0, a_mars=None, e_mars=None):
    if a_mars is None:
        a_mars = A_MARS_AROUND_enyo
    if e_mars is None:
        e_mars = E_MARS_AROUND_enyo

    print(f"Long-term stability proxy  ({years:.0f} yr)")
    print(f"Enyo–Mars: a={a_mars:.4f} AU  e={e_mars:.3f}")
    print(f"Integrator: {INTEGRATOR}, dt={DT}")
    print("-" * 60)

    sim = build_with_binary(a_mars, e_mars)
    res = measure(sim, years)

    if res is None:
        print("Result: UNSTABLE (particle lost or unbound)")
        return

    print(f"Enyo (around Sun):  max |Δa|/a = {res['da_enyo']*100:.3f}%   max e = {res['e_enyo']:.4f}")
    print(f"Mars (around Enyo): max |Δa|/a = {res['da_mars']*100:.3f}%   max e = {res['e_mars']:.4f}")
    print(f"Verdict: {verdict(res)}")
    print("-" * 60)
    print("Proxy: |Δa|/a < 1% and e < 0.1 over 50 kyr → treat as stable on Gyr scales.")


if __name__ == "__main__":
    years = float(sys.argv[1]) if len(sys.argv) > 1 else 50000.0
    a = float(sys.argv[2]) if len(sys.argv) > 2 else None
    e = float(sys.argv[3]) if len(sys.argv) > 3 else None
    main(years=years, a_mars=a, e_mars=e)
