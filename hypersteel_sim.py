#!/usr/bin/env python3
"""
Hypersteel Solar System — long-term N-body stability simulation using REBOUND.

Canon summary (from design notes):
- No Mercury. Dense inner asteroid belt occupies the Mercury slot
  (torn planetoid / empty disk slot; noticed only after decent telescopes).
- Venus, Earth roughly standard.
- Enyo and Mars are "the Twins": a binary near Mars's real orbit, captured
  together ~3.9 Gya. No Phobos/Deimos, junk at the Lagranges.
- Enyo: a rocky, light-metal-rich silicate planet from near the frost line
  (~2.7 AU), captured with Mars. ~0.9 Earth mass, strong field.
  Never called Uranus in-universe.
- Jupiter, Saturn, Neptune roughly standard.
- Main belt still present (Ceres flavor).

Configurations (see CONFIGS):
  retrograde  (default) Twins' barycenter on Mars's real heliocentric orbit;
              Mars orbits Enyo at 0.007 AU, retrograde (i ~ 180 deg).
  prograde    same, but Mars orbits Enyo prograde.
  legacy      old setup: Enyo in the Uranus slot (19.191 AU) with Mars at 0.04 AU.

Pick one with --config NAME on any script, or the HYPERSTEEL_CONFIG env var.

Units: AU, solar masses, years (G = 4π²).
Integrator: WHFast (symplectic) for long-term; IAS15 is available for checks.
Default run is 20 000 years.
"""

import os
import sys
import numpy as np
import rebound

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
YEARS = 20000.0          # integration time (years)
INTEGRATOR = "whfast"    # "whfast", "ias15" or "mercurius"
SAFE_MODE = False        # set True for debugging (slower)
CORRECTED = 11           # symplectic corrector order for WHFast

# Masses in solar masses
M_SUN = 1.0
M_VENUS = 2.447e-6       # ~0.815 M_Earth
M_EARTH = 3.003e-6
M_MARS = 3.227e-7        # ~0.107 M_Earth
M_JUPITER = 9.545e-4
M_SATURN = 2.858e-4
M_enyo = 0.9 * M_EARTH   # ~0.9 M_Earth rocky, light-metal-rich silicate planet
M_NEPTUNE = 5.149e-5

# Semi-major axes (AU) — approximate modern values
A_VENUS = 0.7233
A_EARTH = 1.0000
A_JUPITER = 5.2028
A_SATURN = 9.5370
A_NEPTUNE = 30.069

# Eccentricities (approximate)
E_VENUS = 0.0068
E_EARTH = 0.0167
E_JUPITER = 0.0489
E_SATURN = 0.0565
E_NEPTUNE = 0.0086

# Real Mars heliocentric elements, JPL Horizons, 2026-12-31 00:00 TDB
# (JD 2461405.5), ecliptic J2000. The Twins' barycenter rides this orbit.
# Angles in degrees.
MARS_HELIO = dict(
    a=1.523801315648906,
    e=0.09337515970022572,
    inc=1.847407344695389,
    Omega=49.47822655239012,
    omega=286.6931001251137,
    M=146.5072016289222,
)

# Legacy: Enyo in the real-world Uranus slot (old lore).
A_enyo_LEGACY = 19.191
E_enyo_LEGACY = 0.0472

CONFIGS = {
    "retrograde": dict(
        barycenter="mars",
        a_binary=0.007,       # ~1.05 million km
        e_binary=0.02,
        retrograde=True,
        barycenter_correct=True,
        dt=0.001,             # ~1/340 of the ~123-day binary period
        description="Twins at Mars's orbit, Mars retrograde around Enyo at 0.007 AU",
    ),
    "prograde": dict(
        barycenter="mars",
        a_binary=0.007,
        e_binary=0.02,
        retrograde=False,
        barycenter_correct=True,
        dt=0.001,
        description="Twins at Mars's orbit, Mars prograde around Enyo at 0.007 AU",
    ),
    "legacy": dict(
        barycenter="uranus-slot",
        a_binary=0.04,
        e_binary=0.03,
        retrograde=False,
        # Old placement: Enyo itself on the heliocentric orbit, Mars added
        # relative to Enyo. Kept exactly as it was.
        barycenter_correct=False,
        dt=0.005,
        description="Legacy: Enyo in the Uranus slot, Mars at 0.04 AU around Enyo",
    ),
}
DEFAULT_CONFIG = "retrograde"


def resolve_config_name(name=None):
    if name is None:
        name = os.environ.get("HYPERSTEEL_CONFIG", DEFAULT_CONFIG)
    name = name.strip().lower()
    if name not in CONFIGS:
        raise SystemExit(
            f"Unknown config {name!r}. Choose one of: {', '.join(CONFIGS)}"
        )
    return name


def extract_config_arg(argv):
    """Pull --config NAME / --config=NAME out of argv. Returns (name or None, rest)."""
    argv = list(argv)
    name = None
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--config":
            if i + 1 >= len(argv):
                raise SystemExit("--config needs a value: " + ", ".join(CONFIGS))
            name = argv[i + 1]
            i += 2
            continue
        if a.startswith("--config="):
            name = a.split("=", 1)[1]
            i += 1
            continue
        rest.append(a)
        i += 1
    return name, rest


def apply_config(name=None):
    """Set the active configuration and the module-level values derived from it."""
    global CONFIG_NAME, CONFIG, DT, A_enyo, E_enyo
    global A_MARS_AROUND_enyo, E_MARS_AROUND_enyo
    CONFIG_NAME = resolve_config_name(name)
    CONFIG = CONFIGS[CONFIG_NAME]
    DT = CONFIG["dt"]
    if CONFIG["barycenter"] == "mars":
        A_enyo = MARS_HELIO["a"]
        E_enyo = MARS_HELIO["e"]
    else:
        A_enyo = A_enyo_LEGACY
        E_enyo = E_enyo_LEGACY
    A_MARS_AROUND_enyo = CONFIG["a_binary"]
    E_MARS_AROUND_enyo = CONFIG["e_binary"]
    return CONFIG_NAME


def configure_from_argv(argv=None):
    """Apply --config from argv (or env / default). Returns remaining argv."""
    name, rest = extract_config_arg(sys.argv[1:] if argv is None else argv)
    apply_config(name)
    return rest


apply_config()

OUTPUT_EVERY = 100.0     # save orbital elements every N years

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


def binary_period(a=None):
    """Kepler period (years) of Mars around Enyo."""
    if a is None:
        a = A_MARS_AROUND_enyo
    return float(np.sqrt(a**3 / (M_enyo + M_MARS)))


def binary_orientation():
    """(inc, Omega) in radians for Mars's orbit around Enyo.

    Prograde: coplanar with the Twins' heliocentric orbit.
    Retrograde: coplanar but reversed, i.e. inc = 180 - i, Omega = node + 180,
    so the relative angular momentum is exactly opposite the heliocentric one.
    Legacy keeps the old zero-inclination placement.
    """
    if CONFIG["barycenter"] != "mars":
        return 0.0, 0.0
    inc = np.radians(MARS_HELIO["inc"])
    Om = np.radians(MARS_HELIO["Omega"])
    if CONFIG["retrograde"]:
        return np.pi - inc, Om + np.pi
    return inc, Om


def _setup_integrator(sim, integrator, dt):
    sim.integrator = integrator
    sim.dt = dt
    if integrator == "whfast":
        sim.integrator.safe_mode = 1 if SAFE_MODE else 0
        sim.integrator.corrector = CORRECTED


def _put_barycenter_on_orbit(sim):
    """Shift Enyo and Mars so their barycenter sits where Enyo was placed."""
    enyo = sim.particles["enyo"]
    mars = sim.particles["Mars"]
    f = mars.m / (enyo.m + mars.m)
    dx, dy, dz = mars.x - enyo.x, mars.y - enyo.y, mars.z - enyo.z
    dvx, dvy, dvz = mars.vx - enyo.vx, mars.vy - enyo.vy, mars.vz - enyo.vz
    for p in (enyo, mars):
        p.x -= f * dx
        p.y -= f * dy
        p.z -= f * dz
        p.vx -= f * dvx
        p.vy -= f * dvy
        p.vz -= f * dvz


# ---------------------------------------------------------------------------
# Build simulation
# ---------------------------------------------------------------------------
def build_sim(a_binary=None, e_binary=None, integrator=None, dt=None):
    """Build the active configuration. a_binary/e_binary override the binary."""
    if a_binary is None:
        a_binary = A_MARS_AROUND_enyo
    if e_binary is None:
        e_binary = E_MARS_AROUND_enyo
    integrator = integrator or INTEGRATOR
    dt = DT if dt is None else dt

    sim = rebound.Simulation()
    sim.G = 4.0 * np.pi**2   # AU, Msun, years
    _setup_integrator(sim, integrator, dt)

    sim.add(m=M_SUN, name="Sun")
    sim.add(m=M_VENUS, a=A_VENUS, e=E_VENUS, name="Venus")
    sim.add(m=M_EARTH, a=A_EARTH, e=E_EARTH, name="Earth")

    for a, m, e, name in INNER_BELT:
        sim.add(m=m, a=a, e=e, name=name)
    for a, m, e, name in MAIN_BELT:
        sim.add(m=m, a=a, e=e, name=name)

    sim.add(m=M_JUPITER, a=A_JUPITER, e=E_JUPITER, name="Jupiter")
    sim.add(m=M_SATURN, a=A_SATURN, e=E_SATURN, name="Saturn")

    # The Twins. There is exactly one Mars: it is the companion of Enyo.
    # For the Twins configs the heliocentric orbit below is the pair's
    # barycenter (real Mars orbit); for legacy it is Enyo's Uranus-slot orbit.
    if CONFIG["barycenter"] == "mars":
        h = MARS_HELIO
        sim.add(
            primary=sim.particles["Sun"],
            m=M_enyo, a=h["a"], e=h["e"],
            inc=np.radians(h["inc"]), Omega=np.radians(h["Omega"]),
            omega=np.radians(h["omega"]), M=np.radians(h["M"]),
            name="enyo",
        )
    else:
        sim.add(m=M_enyo, a=A_enyo_LEGACY, e=E_enyo_LEGACY, name="enyo")

    inc_b, Om_b = binary_orientation()
    sim.add(
        primary=sim.particles["enyo"],
        m=M_MARS,
        a=a_binary,
        e=e_binary,
        inc=inc_b,
        Omega=Om_b,
        name="Mars",
    )
    if CONFIG["barycenter_correct"]:
        _put_barycenter_on_orbit(sim)

    sim.add(m=M_NEPTUNE, a=A_NEPTUNE, e=E_NEPTUNE, name="Neptune")

    sim.move_to_com()
    return sim


def twins_barycenter_orbit(sim):
    """Heliocentric orbit of the Enyo–Mars barycenter."""
    enyo = sim.particles["enyo"]
    mars = sim.particles["Mars"]
    mt = enyo.m + mars.m
    b = rebound.Particle(
        m=mt,
        x=(enyo.m * enyo.x + mars.m * mars.x) / mt,
        y=(enyo.m * enyo.y + mars.m * mars.y) / mt,
        z=(enyo.m * enyo.z + mars.m * mars.z) / mt,
        vx=(enyo.m * enyo.vx + mars.m * mars.vx) / mt,
        vy=(enyo.m * enyo.vy + mars.m * mars.vy) / mt,
        vz=(enyo.m * enyo.vz + mars.m * mars.vz) / mt,
    )
    return b.orbit(primary=sim.particles["Sun"], G=sim.G)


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

    # Twins configs: sample several times per binary orbit so the GIF shows
    # Mars looping around Enyo. Legacy keeps the old 100 yr cadence.
    every = OUTPUT_EVERY if CONFIG_NAME == "legacy" else binary_period() / 12.0
    times = np.arange(0.0, years + every, every)
    records = {n: [] for n in names}
    records["time"] = []

    print(f"Hypersteel solar system — integrating {years:.0f} yr")
    print(f"Config: {CONFIG_NAME} — {CONFIG['description']}")
    print(f"Integrator: {INTEGRATOR}, dt={DT} yr, N={sim.N}")
    print(f"Output every {every:.4g} yr → {out_dir}/")
    print("-" * 60)

    next_print = 0.0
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

        if t >= next_print or t == times[-1]:
            print(f"  t = {t:8.1f} yr   (N={sim.N})")
            next_print += max(every * 10, years / 20.0)

    np.savez(
        os.path.join(out_dir, "elements.npz"),
        time=np.array(records["time"]),
        config=np.array(CONFIG_NAME),
        **{n: np.array(records[n]) for n in names},
    )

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
    args = configure_from_argv()
    years = float(args[0]) if args else YEARS
    run(years=years)
