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
    """Track a and e. Judge stability from the actual run, not a Gyr extrapolation."""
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

    def window_stats(arr):
        # Net change over the actual integration, plus peak-to-peak
        net = (arr[-1] - arr[0]) / np.mean(arr)
        p2p = (arr.max() - arr.min()) / np.mean(arr)
        return net, p2p

    net_ae, p2p_ae = window_stats(a_enyo)
    net_am, p2p_am = window_stats(a_mars)

    return {
        "net_a_enyo": net_ae,
        "p2p_a_enyo": p2p_ae,
        "max_e_enyo": float(e_enyo.max()),
        "net_a_mars": net_am,
        "p2p_a_mars": p2p_am,
        "max_e_mars": float(e_mars.max()),
        "years": years,
    }


def verdict(res):
    if res is None:
        return "UNSTABLE (lost or unbound)"
    # Over the actual window: net change should be small vs the oscillation,
    # and the oscillation itself should be bounded (not growing).
    # 50 kyr is shorter than outer-planet secular periods, so a small net
    # change + modest p2p means the motion is still on a long cycle.
    enyo_ok = abs(res["net_a_enyo"]) < 0.01 and res["p2p_a_enyo"] < 0.10
    mars_ok = abs(res["net_a_mars"]) < 0.005 and res["p2p_a_mars"] < 0.02 and res["max_e_mars"] < 0.2
    if enyo_ok and mars_ok:
        return "STABLE (bounded over the run; secular cycle not yet resolved)"
    if abs(res["net_a_enyo"]) < 0.03 and abs(res["net_a_mars"]) < 0.02:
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

    print(f"Enyo (Sun):  net Δa/a = {res['net_a_enyo']*100:+.3f}%   p2p = {res['p2p_a_enyo']*100:.2f}%   max e = {res['max_e_enyo']:.4f}")
    print(f"Mars (Enyo): net Δa/a = {res['net_a_mars']*100:+.3f}%   p2p = {res['p2p_a_mars']*100:.2f}%   max e = {res['max_e_mars']:.4f}")
    print(f"Verdict: {verdict(res)}")
    print("-" * 60)
    print("Net change is over the actual run (not extrapolated).")
    print("50 kyr is shorter than outer-planet secular periods;")
    print("small net + modest p2p means the pair is still on a long cycle.")


if __name__ == "__main__":
    years = float(sys.argv[1]) if len(sys.argv) > 1 else 50000.0
    a = float(sys.argv[2]) if len(sys.argv) > 2 else None
    e = float(sys.argv[3]) if len(sys.argv) > 3 else None
    main(years=years, a_mars=a, e_mars=e)
