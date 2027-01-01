#!/usr/bin/env python3
"""
Live view of the Hypersteel solar system in a browser.

Starts REBOUND's built-in visualization server, then integrates.
Open http://localhost:1234 in a browser while this is running.

Keyboard controls in the browser (press h for the full list):
    Space   pause / resume integration
    w       toggle orbit lines
    s       toggle spheres vs points
    r       reset camera
    h       help overlay
    q       quit the integration

Usage:
    python live.py                  # runs until you Ctrl-C (default config: retrograde)
    python live.py --config prograde
    python live.py --config legacy
    python live.py 1000             # integrates 1000 years then stops
    python live.py --slow           # slower playback (usleep)
"""

import sys
import rebound
import numpy as np

import hypersteel_sim as hs
from hypersteel_sim import build_sim

# Visual radii (AU) so bodies are easier to distinguish in the web view.
# These are display-only; they do not affect gravity.
RADII = {
    "Sun":      0.05,
    "Venus":    0.008,
    "Earth":    0.009,
    "Jupiter":  0.04,
    "Saturn":   0.035,
    "enyo":     0.012,
    "Mars":     0.006,
    "Neptune":  0.03,
}

def main(years=None, slow=False):
    sim = build_sim()
    sim.move_to_com()

    # Size the particles for the viewer
    for name, r in RADII.items():
        try:
            sim.particles[name].r = r
        except Exception:
            pass

    # Slow the wall-clock rate so you can watch individual orbits
    if slow:
        sim.usleep = 20000   # ~50 steps/sec
        print("Slow mode: usleep=20000")

    port = 1234
    sim.start_server(port=port)
    print(f"\nLive view: http://localhost:{port}")
    print("  Open that in a browser while this process is running.\n")
    print("Browser keys:")
    print("  Space  pause/resume")
    print("  w      toggle orbits")
    print("  s      spheres/points")
    print("  r      reset camera")
    print("  h      full help")
    print("  q      quit")
    print(f"\nConfig: {hs.CONFIG_NAME} — {hs.CONFIG['description']}")
    print(f"Integrator: {hs.INTEGRATOR}, dt={hs.DT} yr, N={sim.N}")
    if years is None:
        print("Integrating forever. Ctrl-C here (or q in the browser) to stop.")
    else:
        print(f"Integrating {years:.0f} years...")
    print("-" * 50)

    try:
        if years is None:
            t_next = 100.0
            while True:
                sim.integrate(sim.t + 50.0, exact_finish_time=0)
                if sim.t >= t_next:
                    print(f"  t = {sim.t:8.0f} yr")
                    t_next += 100.0
        else:
            steps = max(1, int(years / 50))
            for i in range(steps):
                target = (i + 1) * (years / steps)
                sim.integrate(target, exact_finish_time=0)
                print(f"  t = {sim.t:8.0f} yr")
    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        sim.stop_server()
        print("Server stopped.")


if __name__ == "__main__":
    args = hs.configure_from_argv()
    slow = "--slow" in args
    args = [a for a in args if a != "--slow"]
    yrs = float(args[0]) if args else None
    main(years=yrs, slow=slow)
