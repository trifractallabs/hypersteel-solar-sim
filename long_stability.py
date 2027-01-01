#!/usr/bin/env python3
"""
Long-term stability check for the Enyo–Mars binary (the Twins).

Integrates for a user-specified time (default 50 000 yr) and reports whether
Mars stays bound to Enyo, the net drift in Mars's semi-major axis around Enyo,
the peak eccentricity, the binary period, and the drift of the Twins'
barycenter around the Sun.

Usage:
    python long_stability.py                          # 50 000 yr, default config (retrograde)
    python long_stability.py --config prograde        # the prograde Twins
    python long_stability.py --config legacy 10000    # old Uranus-slot setup
    python long_stability.py 50000 0.006 0.02         # years, a_binary, e_binary
    python long_stability.py 100000 --integrator ias15
"""

import sys
import time
import numpy as np

import hypersteel_sim as hs
from hypersteel_sim import build_sim


def measure(sim, years, sample_every):
    """Track the binary and the barycenter. Returns None if the pair breaks up."""
    times, a_b, e_b, i_b = [], [], [], []
    a_bc, e_bc = [], []
    sun = sim.particles["Sun"]
    enyo = sim.particles["enyo"]
    mars = sim.particles["Mars"]

    n = int(np.ceil(years / sample_every))
    for k in range(n + 1):
        t = min(k * sample_every, years)
        try:
            sim.integrate(t, exact_finish_time=1)
        except Exception:
            return None
        try:
            om = mars.orbit(primary=enyo)
        except Exception:
            return None
        if not np.isfinite(om.a) or om.a <= 0 or om.e >= 1:
            return {"unbound_at": sim.t}
        ob = hs.twins_barycenter_orbit(sim)
        times.append(sim.t)
        a_b.append(om.a); e_b.append(om.e); i_b.append(np.degrees(om.inc))
        a_bc.append(ob.a); e_bc.append(ob.e)

    times = np.array(times)
    a_b = np.array(a_b); e_b = np.array(e_b); i_b = np.array(i_b)
    a_bc = np.array(a_bc); e_bc = np.array(e_bc)

    # Net drift: compare the mean of the first and last 5% of samples so the
    # short-period oscillation of the binary does not masquerade as drift.
    w = max(1, len(times) // 20)
    a_start = float(a_b[:w].mean())
    a_end = float(a_b[-w:].mean())
    bc_start = float(a_bc[:w].mean())
    bc_end = float(a_bc[-w:].mean())

    return {
        "years": years,
        "a_start": a_start,
        "a_end": a_end,
        "net_a_mars": (a_end - a_start) / a_start,
        "a_min": float(a_b.min()),
        "a_max": float(a_b.max()),
        "e_start": float(e_b[0]),
        "max_e_mars": float(e_b.max()),
        "min_e_mars": float(e_b.min()),
        "inc_min": float(i_b.min()),
        "inc_max": float(i_b.max()),
        "bc_a_start": bc_start,
        "net_a_bc": (bc_end - bc_start) / bc_start,
        "bc_p2p": float((a_bc.max() - a_bc.min()) / a_bc.mean()),
        "max_e_bc": float(e_bc.max()),
        "series": dict(t=times, a=a_b, e=e_b, inc=i_b, a_bc=a_bc),
    }


def verdict(res):
    if res is None:
        return "UNSTABLE (integration failed or particle lost)"
    if "unbound_at" in res:
        return f"UNSTABLE (Mars unbound from Enyo at t={res['unbound_at']:.1f} yr)"
    if abs(res["net_a_mars"]) < 0.005 and res["max_e_mars"] < 0.2:
        return "BOUND (binary stayed bound and bounded over the run)"
    if abs(res["net_a_mars"]) < 0.02 and res["max_e_mars"] < 0.5:
        return "BOUND but drifting/excited (marginal)"
    return "BOUND at the end, but strongly perturbed"


def main(years=50000.0, a_mars=None, e_mars=None, integrator=None, sample_every=None, save=None):
    if a_mars is None:
        a_mars = hs.A_MARS_AROUND_enyo
    if e_mars is None:
        e_mars = hs.E_MARS_AROUND_enyo
    integrator = integrator or hs.INTEGRATOR
    period = hs.binary_period(a_mars)
    if sample_every is None:
        # ~10 samples per binary orbit, capped so long runs stay light
        sample_every = period / 10.0
        if years / sample_every > 400000:
            sample_every = years / 400000

    print(f"Long-term stability check  ({years:.0f} yr)")
    print(f"Config: {hs.CONFIG_NAME} — {hs.CONFIG['description']}")
    print(f"Enyo–Mars: a={a_mars:.4f} AU  e={e_mars:.3f}  retrograde={hs.CONFIG['retrograde']}")
    dt_txt = "adaptive" if integrator == "ias15" else f"dt={hs.DT}"
    print(f"Integrator: {integrator}, {dt_txt}; binary period {period:.4f} yr ({period*365.25:.1f} d)")
    print("-" * 60)

    sim = build_sim(a_binary=a_mars, e_binary=e_mars, integrator=integrator)
    t0 = time.time()
    res = measure(sim, years, sample_every)
    wall = time.time() - t0

    print(f"Binary period: {period:.4f} yr = {period*365.25:.2f} days")
    if res is None or "unbound_at" in res:
        print(f"Result: {verdict(res)}")
        print(f"Wall time: {wall:.1f} s")
        return res
    print(f"Mars around Enyo: a {res['a_start']:.6f} → {res['a_end']:.6f} AU   "
          f"net Δa/a = {res['net_a_mars']*100:+.4f}%   range {res['a_min']:.6f}–{res['a_max']:.6f}")
    print(f"Mars around Enyo: e start {res['e_start']:.4f}   min e {res['min_e_mars']:.4f}   peak e {res['max_e_mars']:.4f}")
    print(f"Mars around Enyo: inclination range {res['inc_min']:.3f}–{res['inc_max']:.3f} deg")
    print(f"Twins barycenter (Sun): a = {res['bc_a_start']:.5f} AU   net Δa/a = {res['net_a_bc']*100:+.4f}%   "
          f"p2p = {res['bc_p2p']*100:.3f}%   max e = {res['max_e_bc']:.4f}")
    print(f"Verdict: {verdict(res)}")
    print(f"Wall time: {wall:.1f} s")
    if save:
        np.savez(save, **res["series"])
        print(f"Series saved to {save}")
    return res


if __name__ == "__main__":
    args = hs.configure_from_argv()
    integrator = None
    save = None
    pos = []
    i = 0
    while i < len(args):
        if args[i] == "--integrator":
            integrator = args[i + 1]; i += 2; continue
        if args[i] == "--save":
            save = args[i + 1]; i += 2; continue
        pos.append(args[i]); i += 1
    years = float(pos[0]) if len(pos) > 0 else 50000.0
    a = float(pos[1]) if len(pos) > 1 else None
    e = float(pos[2]) if len(pos) > 2 else None
    main(years=years, a_mars=a, e_mars=e, integrator=integrator, save=save)
