#!/usr/bin/env python3
"""
Live view of the Hypersteel solar system in a browser.

Starts REBOUND's built-in visualization server, then integrates.
Open http://localhost:1234 in a browser while this is running.

Usage:
    python live.py                  # runs until you Ctrl-C
    python live.py 1000             # integrates 1000 years then stops
"""

import sys
import time
import rebound
import numpy as np

# Re-use the same system builder from the main script
from hypersteel_sim import build_sim, DT, INTEGRATOR

def main(years=None):
    sim = build_sim()
    # Make sure the server can see the particles cleanly
    sim.move_to_com()

    port = 1234
    sim.start_server(port=port)
    print(f"Live view: http://localhost:{port}")
    print("  (open that in a browser while this process is running)")
    print(f"Integrator: {INTEGRATOR}, dt={DT} yr, N={sim.N}")
    if years is None:
        print("Integrating forever. Ctrl-C to stop.")
    else:
        print(f"Integrating {years:.0f} years...")
    print("-" * 50)

    try:
        if years is None:
            # Run forever, printing status occasionally
            t_next = 100.0
            while True:
                sim.integrate(sim.t + 100.0, exact_finish_time=0)
                if sim.t >= t_next:
                    print(f"  t = {sim.t:8.0f} yr")
                    t_next += 100.0
        else:
            # Finite run with progress
            steps = max(1, int(years / 100))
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
    yrs = float(sys.argv[1]) if len(sys.argv) > 1 else None
    main(years=yrs)
