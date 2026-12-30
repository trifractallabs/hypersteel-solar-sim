#!/usr/bin/env python3
"""
Sweep Enyo–Mars binary parameters to see what stays stable.

Varies the mutual semi-major axis and eccentricity of Mars around Enyo,
integrates each case for a fixed time, and reports whether the pair
remains bound and whether the outer system stays quiet.

Usage:
    python sweep_enyo_mars.py                 # default grid, 1000 yr each
    python sweep_enyo_mars.py 2000            # longer per run
    python sweep_enyo_mars.py 500 0.005 0.05  # years, a_min, a_max
"""

import sys
import numpy as np
import rebound

# Import the base builder pieces
from hypersteel_sim import (
    M_SUN, M_VENUS, M_EARTH, M_MARS, M_JUPITER, M_SATURN, M_enyo, M_NEPTUNE,
    A_VENUS, A_EARTH, A_JUPITER, A_SATURN, A_enyo, A_NEPTUNE,
    E_VENUS, E_EARTH, E_JUPITER, E_SATURN, E_enyo, E_NEPTUNE,
    INNER_BELT, MAIN_BELT, DT, INTEGRATOR,
)

# Default grid
A_GRID = [0.002, 0.005, 0.01, 0.02, 0.05, 0.1]   # AU separation
E_GRID = [0.0, 0.05, 0.1, 0.2, 0.4]               # mutual eccentricity


def build_with_binary(a_mars, e_mars):
    """Build the system with a custom Enyo–Mars binary."""
    sim = rebound.Simulation()
    sim.G = 4.0 * np.pi**2
    sim.integrator = INTEGRATOR
    sim.dt = DT
    if INTEGRATOR == "whfast":
        sim.integrator.safe_mode = 0
        sim.integrator.corrector = 11

    sim.add(m=M_SUN, name="Sun")
    sim.add(m=M_VENUS, a=A_VENUS, e=E_VENUS, name="Venus")
    sim.add(m=M_EARTH, a=A_EARTH, e=E_EARTH, name="Earth")
    for a, m, e, name in INNER_BELT:
        sim.add(m=m, a=a, e=e, name=name)
    for a, m, e, name in MAIN_BELT:
        sim.add(m=m, a=a, e=e, name=name)
    sim.add(m=M_JUPITER, a=A_JUPITER, e=E_JUPITER, name="Jupiter")
    sim.add(m=M_SATURN, a=A_SATURN, e=E_SATURN, name="Saturn")
    sim.add(m=M_enyo, a=A_enyo, e=E_enyo, name="enyo")
    sim.add(
        primary=sim.particles["enyo"],
        m=M_MARS,
        a=a_mars,
        e=e_mars,
        name="Mars",
    )
    sim.add(m=M_NEPTUNE, a=A_NEPTUNE, e=E_NEPTUNE, name="Neptune")
    sim.move_to_com()
    return sim


def check_stability(sim, years):
    """Integrate and return a short status string."""
    try:
        sim.integrate(years, exact_finish_time=0)
    except Exception as e:
        return f"CRASH ({e})"

    # Mars still bound to Enyo?
    try:
        mars = sim.particles["Mars"]
        enyo = sim.particles["enyo"]
        o = mars.orbit(primary=enyo)
        if o.a <= 0 or o.e >= 1.0:
            mars_status = "UNBOUND"
        else:
            mars_status = f"a={o.a:.4f} e={o.e:.3f}"
    except Exception:
        mars_status = "LOST"

    # Enyo still near its starting slot?
    try:
        oe = sim.particles["enyo"].orbit(primary=sim.particles["Sun"])
        da = abs(oe.a - A_enyo) / A_enyo * 100
        enyo_status = f"Δa={da:.1f}%"
    except Exception:
        enyo_status = "LOST"

    return f"Mars {mars_status} | Enyo {enyo_status}"


def main(years=1000.0, a_min=None, a_max=None):
    a_list = A_GRID
    if a_min is not None and a_max is not None:
        a_list = list(np.linspace(a_min, a_max, 6))

    print(f"Enyo–Mars stability sweep  ({years:.0f} yr per case)")
    print(f"a grid: {a_list}")
    print(f"e grid: {E_GRID}")
    print("-" * 70)

    results = []
    for a in a_list:
        for e in E_GRID:
            sim = build_with_binary(a, e)
            status = check_stability(sim, years)
            line = f"a={a:6.3f} AU  e={e:4.2f}  →  {status}"
            print(line)
            results.append((a, e, status))

    print("-" * 70)
    print("Done. Look for cases where Mars stays bound (a>0, e<1)")
    print("and Enyo’s Δa stays small (a few percent).")


if __name__ == "__main__":
    years = float(sys.argv[1]) if len(sys.argv) > 1 else 1000.0
    a_min = float(sys.argv[2]) if len(sys.argv) > 2 else None
    a_max = float(sys.argv[3]) if len(sys.argv) > 3 else None
    main(years=years, a_min=a_min, a_max=a_max)
