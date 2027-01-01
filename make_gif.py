#!/usr/bin/env python3
"""
Turn the Hypersteel REBOUND output (output/elements.npz) into an animated GIF
of the planetary orbits.

Usage:
    python make_gif.py                  # uses output/elements.npz → output/hypersteel.gif
    python make_gif.py --config prograde   # labels the GIF; the data comes from the npz
    python make_gif.py path/to/elements.npz path/to/out.gif
"""

import sys

import hypersteel_sim as hs
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter

# Bodies to plot (order and colors)
BODIES = [
    ("Venus",   "orange",  0.4),
    ("Earth",   "dodgerblue", 0.5),
    ("Jupiter", "tan",     1.2),
    ("Saturn",  "gold",    1.0),
    ("enyo",  "crimson", 0.6),
    ("Mars",    "orangered", 0.35),
    ("Neptune", "mediumblue", 0.9),
    # belt markers (smaller)
    ("InnerBelt_A", "gray", 0.2),
    ("Ceres",       "sienna", 0.25),
]

def elements_to_xy(a, e, inc, Omega, omega, f):
    """Project Keplerian elements onto the reference xy plane.
    Returns x, y in AU relative to the primary (Sun for most, enyo for Mars).
    Inclination and node are included so a retrograde Mars (i ~ 180 deg)
    is drawn going the other way around Enyo.
    """
    r = a * (1 - e**2) / (1 + e * np.cos(f))
    u = omega + f
    cO, sO = np.cos(Omega), np.sin(Omega)
    ci = np.cos(inc)
    x = r * (np.cos(u) * cO - np.sin(u) * ci * sO)
    y = r * (np.cos(u) * sO + np.sin(u) * ci * cO)
    return x, y


def load_and_prepare(npz_path):
    data = np.load(npz_path)
    times = data["time"]
    n_frames = len(times)

    # Pre-compute positions for every body at every frame
    # Mars is relative to enyo; everything else relative to Sun
    pos = {}
    for name, _, _ in BODIES:
        if name not in data:
            continue
        els = data[name]  # shape (n_frames, 6): a, e, inc, Omega, omega, f
        xs, ys = [], []
        for i in range(n_frames):
            a, e, inc, Om, om, f = els[i]
            if np.isnan(a):
                xs.append(np.nan)
                ys.append(np.nan)
                continue
            x, y = elements_to_xy(a, e, inc, Om, om, f)
            # If this is Mars, offset by enyo's position
            if name == "Mars" and "enyo" in data:
                aA, eA, _, _, omA, fA = data["enyo"][i]
                if not np.isnan(aA):
                    xA, yA = elements_to_xy(aA, eA, data["enyo"][i][2], data["enyo"][i][3], omA, fA)
                    x += xA
                    y += yA
            xs.append(x)
            ys.append(y)
        pos[name] = (np.array(xs), np.array(ys))

    return times, pos, n_frames


def make_gif(npz_path="output/elements.npz", out_path="output/hypersteel.gif",
             fps=15, xlim=None, ylim=None, trail=50, label=None):
    if not os.path.exists(npz_path):
        print(f"Missing {npz_path}. Run the simulation first.")
        sys.exit(1)

    times, pos, n_frames = load_and_prepare(npz_path)

    # Auto-scale if not given
    if xlim is None or ylim is None:
        all_x = np.concatenate([v[0] for v in pos.values() if len(v[0])])
        all_y = np.concatenate([v[1] for v in pos.values() if len(v[1])])
        max_r = max(np.nanmax(np.abs(all_x)), np.nanmax(np.abs(all_y))) * 1.15
        xlim = ylim = (-max_r, max_r)

    fig, ax = plt.subplots(figsize=(8, 8), facecolor="black")
    ax.set_facecolor("black")
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_aspect("equal")
    ax.set_xlabel("x [AU]", color="white")
    ax.set_ylabel("y [AU]", color="white")
    ax.tick_params(colors="white")
    for spine in ax.spines.values():
        spine.set_color("white")

    # Sun
    ax.scatter([0], [0], s=40, c="yellow", zorder=5, label="Sun")

    # Scatter artists + trails
    scatters = {}
    trails = {}
    for name, color, size in BODIES:
        if name not in pos:
            continue
        scatters[name] = ax.scatter([], [], s=size*40, c=color, zorder=4, label=name)
        # trail line
        (line,) = ax.plot([], [], color=color, alpha=0.35, lw=0.8)
        trails[name] = line

    title = ax.set_title("", color="white", fontsize=12)
    ax.legend(loc="upper right", fontsize=7, facecolor="black",
              edgecolor="white", labelcolor="white")

    def update(frame):
        t = times[frame]
        tag = f"  [{label}]" if label else ""
        title.set_text(f"Hypersteel{tag}  t = {t:.1f} yr")
        for name, color, size in BODIES:
            if name not in pos:
                continue
            xs, ys = pos[name]
            # current point
            scatters[name].set_offsets([[xs[frame], ys[frame]]])
            # trail
            start = max(0, frame - trail)
            trails[name].set_data(xs[start:frame+1], ys[start:frame+1])
        return list(scatters.values()) + list(trails.values()) + [title]

    anim = FuncAnimation(fig, update, frames=n_frames, interval=1000/fps, blit=False)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    print(f"Writing {out_path}  ({n_frames} frames @ {fps} fps)...")
    anim.save(out_path, writer=PillowWriter(fps=fps), dpi=100)
    plt.close()
    print("Done.")


if __name__ == "__main__":
    args = hs.configure_from_argv()
    npz = args[0] if len(args) > 0 else "output/elements.npz"
    gif = args[1] if len(args) > 1 else "output/hypersteel.gif"
    label = None
    if os.path.exists(npz):
        d = np.load(npz)
        if "config" in d:
            label = str(d["config"])
    make_gif(npz, gif, label=label)
