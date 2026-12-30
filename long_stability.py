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
    """Track a and e over time. Separate bounded oscillation from secular drift."""
    times = []
    a_enyo = []
    e_enyo = []
    a_mars = []
    e_mars = []

    t = 0.0
    while t < years:
        t = min(t + sample_every, years)
        sim.integrate(t, exact_finish_time=0)
        times.append(sim.t)

        try:
            oe = sim.particles["enyo"].orbit(primary=sim.particles["Sun"])
            a_enyo.append(oe.a)
            e_enyo.append(oe.e)
        except Exception:
            return None

        try:
            om = sim.particles["Mars"].orbit(primary=sim.particles["enyo"])
            if om.a <= 0 or om.e >= 1:
                return None
            a_mars.append(om.a)
            e_mars.append(om.e)
        except Exception:
            return None

    times = np.array(times)
    a_enyo = np.array(a_enyo)
    e_enyo = np.array(e_enyo)
    a_mars = np.array(a_mars)
    e_mars = np.array(e_mars)

    def stats(arr):
        # linear trend (fraction per year) + peak-to-peak oscillation
        coef = np.polyfit(times, arr, 1)
        trend_per_yr = coef[0] / np.mean(arr)
        p2p = (arr.max() - arr.min()) / np.mean(arr)
        return trend_per_yr, p2p, arr.max(), arr.min()

    tr_ae, p2p_ae, _, _ = stats(a_enyo)
    tr_am, p2p_am, _, _ = stats(a_mars)

    return {
        "trend_a_enyo": tr_ae,
        "p2p_a_enyo": p2p_ae,
        "max_e_enyo": e_enyo.max(),
        "trend_a_mars": tr_am,
        "p2p_a_mars": p2p_am,
        "max_e_mars": e_mars.max(),
    }


def verdict(res):
    if res is None:
        return "UNSTABLE (lost or unbound)"
    # Drift threshold: |trend| * 1e9 yr < 10%  →  not secularly growing on Gyr scales
    # Oscillation threshold: peak-to-peak < 10% is normal for an outer planet
    enyo_ok = abs(res["trend_a_enyo"]) * 1e9 < 0.1 and res["p2p_a_enyo"] < 0.10
    mars_ok = abs(res["trend_a_mars"]) * 1e9 < 0.1 and res["p2p_a_mars"] < 0.05 and res["max_e_mars"] < 0.2
    if enyo_ok and mars_ok:
        return "STABLE (bounded oscillation, no Gyr drift)"
    if abs(res["trend_a_enyo"]) * 1e9 < 0.5 and abs(res["trend_a_mars"]) * 1e9 < 0.5:
        return "MARGINAL (slow drift or large wobble)"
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

    print(f"Enyo (Sun):  trend = {res['trend_a_enyo']*1e9:+.2f}%/Gyr   p2p = {res['p2p_a_enyo']*100:.2f}%   max e = {res['max_e_enyo']:.4f}")
    print(f"Mars (Enyo): trend = {res['trend_a_mars']*1e9:+.2f}%/Gyr   p2p = {res['p2p_a_mars']*100:.2f}%   max e = {res['max_e_mars']:.4f}")
    print(f"Verdict: {verdict(res)}")
    print("-" * 60)
    print("STABLE = no secular drift on Gyr scales + bounded oscillation.")
    print("A few percent peak-to-peak on Enyo is normal (Jupiter/Saturn forcing).")


if __name__ == "__main__":
    years = float(sys.argv[1]) if len(sys.argv) > 1 else 50000.0
    a = float(sys.argv[2]) if len(sys.argv) > 2 else None
    e = float(sys.argv[3]) if len(sys.argv) > 3 else None
    main(years=years, a_mars=a, e_mars=e)
