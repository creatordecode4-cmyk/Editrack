"""Volumetric CO2 'pssht' mist for shot 3 (phase 3, fix item 13).

The can-pop fog is condensed water carried by cold CO2: a fast jet out of the vent, a cap that stalls a few
cm up, then a heavier-than-air plume that settles into the lid well, spills over the double seam and slides
down the cold body. Cards cannot self-shadow or roll over the rim, so this is a REAL volume:

1. simulate(): a small incompressible smoke solver in numpy (semi-Lagrangian advection, RK2 back-trace,
   Jacobi pressure projection, vorticity confinement) in CAN_Root space, 1.25 mm cells. The can (body,
   neck taper, seam, lid well) is a solid obstacle; the vent / tear-drop opening is the inflow. Cold gas is
   negatively buoyant (coldness field T, warming as it mixes), so the plume falls back and rolls over the rim
   instead of floating away. Besides fog density d it advects material coordinates c (where each parcel was
   born) so the sub-cell detail below moves and stretches WITH the flow (wisps), instead of boiling in place.
   Result cached as .npz next to the repo (cache/s03_co2_<key>.npz, ~40 s to rebuild if missing).
2. add_volume(): per-frame fields as attributes on a hidden point mesh -> Geometry Nodes rebuilds a real
   OpenVDB grid every (sub)frame: coarse grids (Volume Cube, exact cell lookup, linear blend between frames)
   -> 2x finer grid = trilinear density x wisp noise in the advected coordinates (fine edges, torn veils).
   Shaded as Principled Volume (forward-scattering, self-shadowing; Cycles volume bounce = 1 from lib).
No Mantaflow: its python bindings are broken in this bpy build (LevelsetGrid.setConst missing -> abort).
"""
import hashlib
import json
import math
import os

import numpy as np

# ------------------------------------------------------------------ simulation
DEFAULTS = dict(
    dx=0.00125, x0=-0.034, nx=54, y0=-0.054, ny=67, nz=76, below=34,   # below: cells under the lid plane
    f_start=243, f_end=300, substeps=3, jacobi=40,
    lid_z=0.12915, rim_z=0.1339, well_r=0.0233,
    # pssht: 4-frame vent jet out of the narrow end of the score (nearest the rivet), wobbling and leaning
    # off the tab toward the near rim; then the whole opening keeps venting heavy fog for ~1.5 s
    jet_v=2.5, jet_tau=2.2, jet_frames=3.0, jet_wobble=0.4, jet_lean=0.42,
    vent_v=0.25, vent_tau=10.0, vent_end=50.0, vent_lean=0.8, src_d=1.0, src_d_tail=1.0, src_tail_tau=20.0,
    # cold CO2-laden air: negatively buoyant (g' up to 10 m/s2 x coldness), warming over ~6 s
    gravity=10.0, heavy_k=5.0, warm_tau=6.0, vel_tau=1.5, d_tau=3.0, mix_tau=1.0, vort=1.5, drift=(-0.01, -0.017, 0.0), seed=7, lean_dir=(-0.5, -0.87),
)


def _key(p):
    import inspect
    src = inspect.getsource(simulate) + inspect.getsource(_sample) + inspect.getsource(_teardrop_mask)
    return hashlib.sha1((json.dumps(p, sort_keys=True) + src).encode()).hexdigest()[:10]


def _profile(z):
    """Outer radius of the can at height z (from CAN_Body: straight wall, neck taper, double seam)."""
    zs = np.array([0.0, 0.1150, 0.1180, 0.1195, 0.1210, 0.1225, 0.1240, 0.1255, 0.1270, 0.1280, 0.1339])
    rs = np.array([0.02653, 0.0265, 0.02642, 0.02627, 0.02599, 0.0256, 0.02517, 0.02474, 0.02445, 0.0250, 0.02512])
    return np.interp(z, zs, rs)


def _teardrop_mask(X, Y, narrow_only=False, narrow_y=-0.0095):
    """Tear-drop opening (same outline as shots.s03._teardrop), narrow end toward the rivet."""
    y_n, y_w, w = -0.0026, -0.0186, 0.0062
    u = np.clip((y_n - Y) / (y_n - y_w), 0.0, 1.0)
    half = w * np.sin(np.arccos(np.clip(1 - 2 * u, -1, 1))) * (0.35 + 0.65 * u ** 0.6)
    m = (Y <= y_n) & (Y >= y_w) & (np.abs(X) <= half * 0.95)
    if narrow_only:
        m &= Y > narrow_y
    return m


def _sample(f, K, J, I):
    """Trilinear sample of f (nz, ny, nx) at fractional cell-index coords (clamped)."""
    nz, ny, nx = f.shape
    K = np.clip(K, 0, nz - 1.001); J = np.clip(J, 0, ny - 1.001); I = np.clip(I, 0, nx - 1.001)
    k0 = K.astype(np.int32); j0 = J.astype(np.int32); i0 = I.astype(np.int32)
    tk = K - k0; tj = J - j0; ti = I - i0
    ff = f.ravel()
    sy, sz = nx, nx * ny
    b = k0 * sz + j0 * sy + i0
    c000 = ff[b]; c001 = ff[b + 1]; c010 = ff[b + sy]; c011 = ff[b + sy + 1]
    c100 = ff[b + sz]; c101 = ff[b + sz + 1]; c110 = ff[b + sz + sy]; c111 = ff[b + sz + sy + 1]
    c00 = c000 + (c001 - c000) * ti; c01 = c010 + (c011 - c010) * ti
    c10 = c100 + (c101 - c100) * ti; c11 = c110 + (c111 - c110) * ti
    c0 = c00 + (c01 - c00) * tj; c1 = c10 + (c11 - c10) * tj
    return c0 + (c1 - c0) * tk


def _grad(f, dx):
    """Central differences, one-sided at the domain faces: returns (d/dz, d/dy, d/dx)."""
    return np.gradient(f, dx)


def simulate(p=None, cache_dir=None, verbose=True):
    """Run (or load) the mist sim. Returns dict(frames, d[F,nz,ny,nx] f16, c[F,nz,ny,nx,3] f16, grid params)."""
    p = dict(DEFAULTS, **(p or {}))
    key = _key(p)
    path = None
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
        path = os.path.join(cache_dir, f"s03_co2_{key}.npz")
        if os.path.exists(path):
            z = np.load(path)
            return dict(p=p, frames=list(range(p["f_start"], p["f_end"] + 1)), d=z["d"], c=z["c"])
    import time
    t0 = time.time()
    dx, nx, ny, nz = p["dx"], p["nx"], p["ny"], p["nz"]
    z0 = p["lid_z"] - p["below"] * dx
    xs = p["x0"] + (np.arange(nx) + 0.5) * dx
    ys = p["y0"] + (np.arange(ny) + 0.5) * dx
    zs = z0 + (np.arange(nz) + 0.5) * dx
    Z, Y, X = np.meshgrid(zs, ys, xs, indexing="ij")
    R = np.hypot(X, Y)
    solid = (R < _profile(Z)) & (Z < p["rim_z"]) & ~((R < p["well_r"]) & (Z > p["lid_z"]))
    fluid = ~solid
    lid_cell = (Z > p["lid_z"]) & (Z < p["lid_z"] + 1.6 * dx)
    src_jet = _teardrop_mask(X, Y, narrow_only=True, narrow_y=p.get("jet_narrow_y", -0.0095)) & lid_cell
    src_all = _teardrop_mask(X, Y) & lid_cell
    # pressure neighbour rules: solid neighbour -> Neumann (use centre), outside domain -> 0 (open)
    sol_pad = np.pad(solid, 1, constant_values=False)
    nb_solid = [sol_pad[2:, 1:-1, 1:-1], sol_pad[:-2, 1:-1, 1:-1], sol_pad[1:-1, 2:, 1:-1],
                sol_pad[1:-1, :-2, 1:-1], sol_pad[1:-1, 1:-1, 2:], sol_pad[1:-1, 1:-1, :-2]]

    u = np.zeros((3, nz, ny, nx), np.float32)          # (w, v, u) = (z, y, x) velocity, m/s
    d = np.zeros((nz, ny, nx), np.float32)
    T = np.zeros_like(d)                                # coldness (negative buoyancy), warms by mixing
    C = np.stack([Z, Y, X]).astype(np.float32)          # advected birth coordinates (z, y, x)
    C0 = C.copy()
    pr = np.zeros_like(d)
    # fog pooling on the lid (in the well, within lid_band of the panel) evaporates faster: the lid is warmer
    # than the cold core of the plume, and the opening must read again a few frames after the pop
    inv_tau = np.full(d.shape, 1.0 / p["d_tau"], np.float32)
    if p.get("d_tau_lid"):
        band = (R < p["well_r"] + 0.0015) & (Z > p["lid_z"]) & (Z < p["lid_z"] + p.get("lid_band", 0.003))
        inv_tau[band] = 1.0 / p["d_tau_lid"]
    rng = np.random.default_rng(p["seed"])
    kk, jj, ii = np.meshgrid(np.arange(nz), np.arange(ny), np.arange(nx), indexing="ij")
    kk = kk.astype(np.float32); jj = jj.astype(np.float32); ii = ii.astype(np.float32)
    out_d, out_c = [], []
    ld = np.array(p["lean_dir"], float); ld /= np.linalg.norm(ld)
    n_sub = p["substeps"]; dt = 1.0 / 30.0 / n_sub
    # a little inflow turbulence so the jet does not stay a perfect laminar column
    jitter = rng.normal(size=(64, 3)).astype(np.float32)

    qsrc = None
    n_solid = sum(m.astype(np.float32) for m in nb_solid)
    diag = (6.0 - n_solid) * fluid

    def lap(x):
        """Same operator as the Jacobi sweep: (6 - solid nbs) x - sum(fluid nbs), outside the domain = 0."""
        xp = np.pad(x, 1)
        s_ = (xp[2:, 1:-1, 1:-1] + xp[:-2, 1:-1, 1:-1] + xp[1:-1, 2:, 1:-1] + xp[1:-1, :-2, 1:-1]
              + xp[1:-1, 1:-1, 2:] + xp[1:-1, 1:-1, :-2])
        y = diag * x - s_
        y[solid] = 0.0
        return y

    def _cg(b):
        """Matrix-free conjugate gradient (warm-started): Jacobi relaxes ~1 cell per sweep, so a strong vent
        source left an unconverged checkerboard 'ball' of spurious flow ~40 cells wide around the opening."""
        nonlocal pr
        b = b.astype(np.float32); b[solid] = 0.0
        x = pr; x[solid] = 0.0
        r = b - lap(x); z = r / np.maximum(diag, 1.0); q = z.copy()
        rz = float((r * z).sum())
        for _ in range(p["jacobi"]):
            Aq = lap(q); a_ = rz / max(float((q * Aq).sum()), 1e-30)
            x += a_ * q; r -= a_ * Aq
            z = r / np.maximum(diag, 1.0); rz2 = float((r * z).sum())
            q = z + (rz2 / max(rz, 1e-30)) * q; rz = rz2
        pr = x

    def project():
        nonlocal pr
        for a in range(3):
            u[a][solid] = 0.0
        up = [np.pad(u[a], 1, mode="edge") for a in range(3)]
        div = ((up[0][2:, 1:-1, 1:-1] - up[0][:-2, 1:-1, 1:-1]) + (up[1][1:-1, 2:, 1:-1] - up[1][1:-1, :-2, 1:-1])
               + (up[2][1:-1, 1:-1, 2:] - up[2][1:-1, 1:-1, :-2])) / (2 * dx)
        div[solid] = 0.0
        if qsrc is not None:
            div -= qsrc                                   # the vent is a volume source (gas leaving the can)
        rhs = div * dx * dx
        if p.get("solver") == "cg":
            _cg(-rhs)
        for _ in range(p["jacobi"] if p.get("solver") != "cg" else 0):
            pp = np.pad(pr, 1)
            nbs = [pp[2:, 1:-1, 1:-1], pp[:-2, 1:-1, 1:-1], pp[1:-1, 2:, 1:-1],
                   pp[1:-1, :-2, 1:-1], pp[1:-1, 1:-1, 2:], pp[1:-1, 1:-1, :-2]]
            s = np.zeros_like(pr)
            for nb, ms in zip(nbs, nb_solid):
                s += np.where(ms, pr, nb)
            pr = (s - rhs) / 6.0
            pr[solid] = 0.0
        pp = np.pad(pr, 1)
        nbs = [pp[2:, 1:-1, 1:-1], pp[:-2, 1:-1, 1:-1], pp[1:-1, 2:, 1:-1],
               pp[1:-1, :-2, 1:-1], pp[1:-1, 1:-1, 2:], pp[1:-1, 1:-1, :-2]]
        nbs = [np.where(ms, pr, nb) for nb, ms in zip(nbs, nb_solid)]
        u[0] -= (nbs[0] - nbs[1]) / (2 * dx)
        u[1] -= (nbs[2] - nbs[3]) / (2 * dx)
        u[2] -= (nbs[4] - nbs[5]) / (2 * dx)
        for a in range(3):
            u[a][solid] = 0.0
        # no flow INTO a wall (the collocated projection only enforces it weakly -> fog leaked into the lid)
        np.maximum(u[0], 0.0, out=u[0], where=nb_solid[1]); np.minimum(u[0], 0.0, out=u[0], where=nb_solid[0])
        np.maximum(u[1], 0.0, out=u[1], where=nb_solid[3]); np.minimum(u[1], 0.0, out=u[1], where=nb_solid[2])
        np.maximum(u[2], 0.0, out=u[2], where=nb_solid[5]); np.minimum(u[2], 0.0, out=u[2], where=nb_solid[4])

    wall = solid & np.logical_or.reduce([~m for m in nb_solid])   # solid cells touching fluid

    def ghost(f):
        """Fill wall cells with the mean of their fluid neighbours (trilinear samples near a wall no longer
        blend in zeros: the 1.25 mm fog layer pooling on the lid would otherwise evaporate numerically)."""
        g = f.copy(); g[solid] = 0.0
        fp = np.pad(g, 1); fl = np.pad(fluid, 1).astype(np.float32)
        acc = np.zeros_like(f); cnt = np.zeros_like(f)
        for sl in ((slice(2, None), slice(1, -1), slice(1, -1)), (slice(None, -2), slice(1, -1), slice(1, -1)),
                   (slice(1, -1), slice(2, None), slice(1, -1)), (slice(1, -1), slice(None, -2), slice(1, -1)),
                   (slice(1, -1), slice(1, -1), slice(2, None)), (slice(1, -1), slice(1, -1), slice(None, -2))):
            acc += fp[sl]; cnt += fl[sl]
        g[wall] = acc[wall] / np.maximum(cnt[wall], 1.0)
        return g

    def advect_all(fields):
        # RK2 back-trace in cell units
        k1 = [u[a] * (dt / dx) for a in range(3)]
        Km = kk - 0.5 * k1[0]; Jm = jj - 0.5 * k1[1]; Im = ii - 0.5 * k1[2]
        um = [_sample(u[a], Km, Jm, Im) * (dt / dx) for a in range(3)]
        Kb = kk - um[0]; Jb = jj - um[1]; Ib = ii - um[2]
        return [_sample(f, Kb, Jb, Ib) for f in fields]

    for f in range(p["f_start"], p["f_end"] + 1):
        # the vent jet runs at metres per second: finer steps while it blows keep the semi-Lagrangian
        # back-trace within a few cells (at CFL ~40 the source was smeared into a round puff in one step)
        n_sub = p.get("jet_substeps", p["substeps"]) if f - p["f_start"] < p["jet_frames"] + 2 else p["substeps"]
        dt = 1.0 / 30.0 / n_sub
        for s in range(n_sub):
            t = (f - p["f_start"]) + s / n_sub                       # frames since the pop
            # ---- sources
            pin = None
            qsrc = None
            if t < p["vent_end"]:
                jet = p["jet_v"] * math.exp(-t / p["jet_tau"]) if t < p["jet_frames"] + 3 else 0.0
                vent = p["vent_v"] * math.exp(-t / p["vent_tau"])
                dens = p["src_d"] if t < p["jet_frames"] else p["src_d_tail"] * math.exp(-(t - p["jet_frames"]) / p["src_tail_tau"])
                src = src_jet if t < p["jet_frames"] else src_all
                jt = jitter[int(t * 3) % 64]
                if jet > 0.02:
                    # pulsing, wobbling vent (the score tears open unevenly): no laminar column / clean ring
                    # leans off the tab toward the near front rim (lean_dir: CAN_Root xy, toward camera-right)
                    u[0][src_jet] = jet * (1.0 + p["jet_wobble"] * jt[0])
                    u[1][src_jet] = jet * (p["jet_lean"] * ld[1] + 0.5 * p["jet_wobble"] * jt[1])
                    u[2][src_jet] = jet * (p["jet_lean"] * ld[0] + 0.5 * p["jet_wobble"] * jt[2])
                    if p.get("jet_pin"):
                        # the vent is a velocity boundary: re-impose it after each projection so the jet
                        # momentum is carried up as a narrow column (the projection alone spreads it into a puff)
                        pin = [u[a][src_jet].copy() for a in range(3)]
                        if p.get("jet_q"):
                            qsrc = np.zeros_like(d)
                            qsrc[src_jet] = p["jet_q"] * u[0][src_jet] / (2 * dx)
                u[0][src_all & ~src_jet] = np.maximum(u[0][src_all & ~src_jet], vent)
                u[0][src_jet] = np.maximum(u[0][src_jet], vent)
                if t >= p["jet_frames"]:
                    # the panel is pushed down hinged at the rivet end: the venting gas is deflected out over
                    # the wide end of the opening, toward the near rim
                    u[1][src_all] = vent * p["vent_lean"] * ld[1]
                    u[2][src_all] = vent * p["vent_lean"] * ld[0]
                d[src] = np.maximum(d[src], dens)
                T[src] = np.maximum(T[src], 1.0)
                for a in range(3):
                    C[a][src] = C0[a][src]
            # ---- forces: cold heavy gas sinks; a faint room drift; vorticity confinement keeps the curls
            u[0] -= dt * p["gravity"] * T * np.minimum(d * p["heavy_k"], 1.0)
            dvx = p["drift"]
            for a, dv in zip((2, 1, 0), dvx):
                if dv:
                    u[a] += (dv - u[a]) * (1 - math.exp(-dt / 0.5)) * (d > 0.01)
            if p["vort"] > 0:
                gw = _grad(u[0], dx); gv = _grad(u[1], dx); gu = _grad(u[2], dx)
                wx = gw[1] - gv[0]; wy = gu[0] - gw[2]; wz = gv[2] - gu[1]      # curl (x, y, z)
                mag = np.sqrt(wx * wx + wy * wy + wz * wz)
                gm = _grad(mag, dx)
                gl = np.sqrt(gm[0] ** 2 + gm[1] ** 2 + gm[2] ** 2) + 1e-6
                Nz, Ny, Nx = gm[0] / gl, gm[1] / gl, gm[2] / gl
                e = p["vort"] * dx * dt * np.minimum(d * 4.0, 1.0)
                u[2] += e * (Ny * wz - Nz * wy)
                u[1] += e * (Nz * wx - Nx * wz)
                u[0] += e * (Nx * wy - Ny * wx)
            # turbulent mixing / drag: the jet loses momentum within a few cm. With `wind` the drag pulls toward
            # a slow room draught (x, y, z m/s, easing off over wind_decay frames) instead of still air, so the
            # cloud is carried up and away while keeping its own eddies (a relaxed 'drift' would move it rigidly)
            if p.get("wind"):
                wf = p.get("wind_floor", 1.0) + (1.0 - p.get("wind_floor", 1.0)) * math.exp(-t / p.get("wind_decay", 1e9))
                wgt = math.exp(-dt / p["vel_tau"])
                for a, wv in zip((2, 1, 0), p["wind"]):
                    u[a] = wv * wf + (u[a] - wv * wf) * wgt
                    u[a][solid] = 0.0
            else:
                u *= math.exp(-dt / p["vel_tau"])
            if p.get("vmax_down"):
                # a dilute cold-fog gravity current runs at a few cm/s (~sqrt(g' h)), it does not free-fall:
                # cap the sinking speed where there is fog (the jet / room air are untouched)
                fog = d > 0.005
                u[0][fog] = np.maximum(u[0][fog], -p["vmax_down"])
            project()
            if pin is not None:
                for a in range(3):
                    u[a][src_jet] = pin[a]
            nu = advect_all([u[0], u[1], u[2]])
            u[0], u[1], u[2] = nu
            project()
            if pin is not None:
                for a in range(3):
                    u[a][src_jet] = pin[a]
            d, T, C[0], C[1], C[2] = advect_all([ghost(d), ghost(T), ghost(C[0]), ghost(C[1]), ghost(C[2])])
            if p.get("spread"):
                # sub-grid turbulent mixing: the visible condensate cloud grows as it entrains room air
                # (explicit diffusion of fog + coldness, kappa m2/s; split into stable sub-steps)
                lam = p["spread"] * dt / (dx * dx)
                nsp = int(math.ceil(lam / 0.15))
                for _ in range(nsp):
                    for fld in (d, T):
                        fp = np.pad(fld, 1, mode="edge")
                        lp = (fp[2:, 1:-1, 1:-1] + fp[:-2, 1:-1, 1:-1] + fp[1:-1, 2:, 1:-1] + fp[1:-1, :-2, 1:-1]
                              + fp[1:-1, 1:-1, 2:] + fp[1:-1, 1:-1, :-2] - 6.0 * fld)
                        fld += (lam / nsp) * lp * fluid
            # condensate evaporates as the parcel mixes with warm room air: cold cores persist, warmed edges
            # fade fast (wispy margins, no fog bath building up on the lid)
            d *= np.exp(-dt * (inv_tau + np.clip(1.0 - T, 0.0, 1.0) / p["mix_tau"]))
            T *= math.exp(-dt / p["warm_tau"])
            d[solid] = 0.0; T[solid] = 0.0
        out_d.append(d.astype(np.float16))
        out_c.append(np.stack([C[2], C[1], C[0]], -1).astype(np.float16))     # (x, y, z) birth coords
        if verbose:
            print(f"CO2 f{f} max d {float(d.max()):.3f} sum {float(d.sum()):.1f} "
                  f"top z {float(Z[d > 0.05].max()) if (d > 0.05).any() else 0:.4f} ({time.time() - t0:.0f}s)")
    D = np.stack(out_d); Cc = np.stack(out_c)
    if path:
        np.savez_compressed(path, d=D, c=Cc)
    return dict(p=p, frames=list(range(p["f_start"], p["f_end"] + 1)), d=D, c=Cc)


# ------------------------------------------------------------------ art-directed puff cloud (option A)
PUFF_DEFAULTS = dict(
    dx=0.00125, x0=-0.032, nx=64, y0=-0.068, ny=66, nz=60, below=8,
    f_start=243, f_end=300, lid_z=0.12915, rim_z=0.1339, well_r=0.0233, seed=5,
    origin=(0.0, -0.0105, 0.1305),            # tear-drop opening (CAN_Root), a hair above the panel
    right=(0.37, -0.93), back=(0.93, 0.37),  # camera-right / away-from-camera in CAN_Root xy (cdir_l at 22 deg)
    # room draught carrying the cloud up and to camera-right (m/s along right / back / up), easing off
    wind=(0.020, 0.006, 0.012), wind_floor=0.35, wind_decay=1.4,
    groups=[],                                # filled by the shot (list of dicts, see puff_mist)
    sat=1.3, r_ref=0.010, grow_k=0.6, seed_spread=0.012,
    depth_squash=1.0,                         # <1: puffs (and spawn jitter) flattened along 'back' (view depth)
)


def puff_mist(p=None):
    """Volumetric puff cloud on the same grid layout as simulate(): returns dict(p, frames, d, c).

    The pop as a burst of soft spherical puffs born at the opening (jet -> burst -> billow -> stream groups),
    each flying a damped ballistic path that relaxes into a slow draught (up and to camera-right), growing
    and thinning. d = 1 - exp(-sat * sum(puff profiles)) in visual units (0..1, use gamma 1); c = the
    per-puff NOISE coordinate (rides with its puff, scaled down as it grows, so the eroded billow detail
    expands and travels with the cloud instead of boiling in place; use wisp_adv = 1).
    Group dict: n, born=(f0, f1), jit (m), vu/vr/vb=(lo, hi) m/s, tau_v (s), r0, rmax (m), tau_r (s),
    a0=(lo, hi), tau_a (s), up0 (m, spawn height above the origin), stretch (vertical elongation at birth),
    ramp (frames to full amplitude after birth, default 1.5)."""
    p = dict(PUFF_DEFAULTS, **(p or {}))
    rng = np.random.default_rng(p["seed"])
    dx, nx, ny, nz = p["dx"], p["nx"], p["ny"], p["nz"]
    z0 = p["lid_z"] - p["below"] * dx
    xs = p["x0"] + (np.arange(nx) + 0.5) * dx
    ys = p["y0"] + (np.arange(ny) + 0.5) * dx
    zs = z0 + (np.arange(nz) + 0.5) * dx
    Z, Y, X = np.meshgrid(zs, ys, xs, indexing="ij")
    solid = (np.hypot(X, Y) < _profile(Z)) & (Z < p["rim_z"]) & ~((np.hypot(X, Y) < p["well_r"]) & (Z > p["lid_z"]))
    rt = np.array([p["right"][0], p["right"][1], 0.0]); bk = np.array([p["back"][0], p["back"][1], 0.0])
    up = np.array([0.0, 0.0, 1.0])
    O = np.array(p["origin"], float)
    frames = list(range(p["f_start"], p["f_end"] + 1))
    puffs = []
    for g in p["groups"]:
        for i in range(g["n"]):
            born = g["born"][0] + (g["born"][1] - g["born"][0]) * (i / max(g["n"] - 1, 1)) + rng.uniform(-0.4, 0.4)
            jv = rng.uniform(-1, 1, 3) * np.array([g["jit"], g["jit"], g["jit"] * 0.5])
            jv = jv - (1.0 - p["depth_squash"]) * float(jv @ bk) * bk      # less scatter along the view depth
            pos0 = O + up * g.get("up0", 0.0) + jv
            v0 = (up * rng.uniform(*g["vu"]) + rt * rng.uniform(*g["vr"]) + bk * rng.uniform(*g["vb"]))
            puffs.append(dict(born=born, pos0=pos0, v0=v0, tau_v=g["tau_v"] * rng.uniform(0.8, 1.25),
                              r0=g["r0"] * rng.uniform(0.85, 1.15),
                              rmax=g["rmax"] * rng.uniform(1.0 - g.get("rmax_var", 0.2), 1.0 + g.get("rmax_var", 0.2)),
                              tau_r=g["tau_r"] * rng.uniform(0.8, 1.25), a0=rng.uniform(*g["a0"]),
                              tau_a=g["tau_a"] * rng.uniform(0.85, 1.2), stretch=g.get("stretch", 1.0),
                              seed=rng.uniform(-1, 1, 3) * p["seed_spread"], wscale=g.get("wind_scale", 1.0),
                              ramp=g.get("ramp", 1.5)))
    wind = rt * p["wind"][0] + bk * p["wind"][1] + up * p["wind"][2]

    def state(q, f):
        """Position / radius / amplitude / vertical stretch of puff q at (fractional) frame f."""
        t = (f - q["born"]) / 30.0
        if t < 0:
            return None
        # damped flight toward the draught: x(t) = v_rel*tau*(1-e^-t/tau) + integral of wind(t)
        tv = q["tau_v"]
        wd, wf = p["wind_decay"], p["wind_floor"]
        T0 = (q["born"] - p["f_start"]) / 30.0
        wint = wf * t + (1 - wf) * wd * (math.exp(-T0 / wd) - math.exp(-(T0 + t) / wd))
        wnow = wf + (1 - wf) * math.exp(-T0 / wd)
        pos = q["pos0"] + (q["v0"] - wind * wnow * q["wscale"]) * tv * (1 - math.exp(-t / tv)) + wind * wint * q["wscale"]
        r = q["r0"] + (q["rmax"] - q["r0"]) * (1 - math.exp(-t / q["tau_r"]))
        a = q["a0"] * min(1.0, t * 30.0 / q["ramp"] + 0.15) * math.exp(-t / q["tau_a"])
        st = 1.0 + (q["stretch"] - 1.0) * math.exp(-t / 0.08)
        return pos, r, a, st

    out_d, out_c = [], []
    for f in frames:
        acc = np.zeros(X.shape, np.float32)
        wsum = np.zeros(X.shape, np.float32)
        csum = np.zeros((3,) + X.shape, np.float32)
        for q in puffs:
            sq = state(q, f)
            if sq is None or sq[2] < 0.004:
                continue
            pos, r, a, st = sq
            rz = r * st
            # the noise-coordinate weights reach past the visible puff (gaussian, ce x radius) so neighbouring
            # puffs' coordinates blend over a wide overlap: a narrow blend compressed the noise into rings
            ce = p.get("c_ext", 1.0)
            re_, rze = r * ce, rz * ce
            i0 = max(int((pos[0] - re_ - p["x0"]) / dx), 0); i1 = min(int((pos[0] + re_ - p["x0"]) / dx) + 2, nx)
            j0 = max(int((pos[1] - re_ - p["y0"]) / dx), 0); j1 = min(int((pos[1] + re_ - p["y0"]) / dx) + 2, ny)
            k0 = max(int((pos[2] - rze - z0) / dx), 0); k1 = min(int((pos[2] + rze - z0) / dx) + 2, nz)
            if i0 >= i1 or j0 >= j1 or k0 >= k1:
                continue
            sl = (slice(k0, k1), slice(j0, j1), slice(i0, i1))
            ox, oy, oz = X[sl] - pos[0], Y[sl] - pos[1], (Z[sl] - pos[2]) / st
            if p["depth_squash"] != 1.0:
                # puffs thinner along the camera depth axis ('back'): the silhouette is unchanged but less of the
                # cloud sits outside the 85 mm f/5.6 focus slab (keeps lobes / torn edges sharp)
                ob = ox * bk[0] + oy * bk[1]
                q2 = (ox * ox + oy * oy - ob * ob + (ob / p["depth_squash"]) ** 2 + oz * oz) / (r * r)
            else:
                q2 = (ox * ox + oy * oy + oz * oz) / (r * r)
            prof = np.clip(1.0 - q2, 0.0, 1.0) ** 1.5
            w = a * prof
            acc[sl] += w
            if ce > 1.0:
                w2 = a * np.exp(-p.get("c_k", 2.0) * q2) * (q2 < ce * ce)
            else:
                w2 = w ** p.get("cw_pow", 2.0) + 1e-12 * (prof > 0)
            sc_ = (p["r_ref"] / r) ** p["grow_k"]
            csum[0][sl] += w2 * (q["seed"][0] + ox * sc_)
            csum[1][sl] += w2 * (q["seed"][1] + oy * sc_)
            csum[2][sl] += w2 * (q["seed"][2] + oz * st * sc_)
            wsum[sl] += w2
        d = 1.0 - np.exp(-p["sat"] * acc)
        d[solid] = 0.0
        c = csum / np.maximum(wsum, 1e-12)[None]
        out_d.append(d.astype(np.float16))
        out_c.append(np.stack([c[0], c[1], c[2]], -1).astype(np.float16))
    return dict(p=p, frames=frames, d=np.stack(out_d), c=np.stack(out_c))


# ------------------------------------------------------------------ Blender side
def _gn_math(N, L, op, a=None, b=None, c=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L(v, n.inputs[i])
    return n.outputs[0]


def add_volume(ctx, sim, name="FX_S3_CO2", density=110.0, color=(0.95, 0.94, 0.93), anisotropy=0.35,
               wisp_scale=240.0, fine=2, show_from=None, gamma=0.55, spill_gain=1.0, wisp_thr=0.40,
               edge_cells=4.0, lid_fade=1.0, wisp_adv=0.35, core_mod=0.0, wisp_base=0.56, billow_scale=None,
               erode=0.0, erode_scale=45.0, erode_gain=1.0, dnorm=0.0, erode_rel=0.0, wisp_dist=0.35,
               wisp_soft=0.12, erode_dist=0.25, root_keep=None, root_gain=0.0):
    """Hidden data mesh (per-frame d / c attributes) + a GN-built volume object parented to CAN_Root."""
    import bpy
    p = sim["p"]; frames = sim["frames"]
    nx, ny, nz, dx = p["nx"], p["ny"], p["nz"], p["dx"]
    z0 = p["lid_z"] - p["below"] * dx
    c0 = (p["x0"] + 0.5 * dx, p["y0"] + 0.5 * dx, z0 + 0.5 * dx)                # centre of cell (0, 0, 0)
    c1 = (c0[0] + (nx - 1) * dx, c0[1] + (ny - 1) * dx, c0[2] + (nz - 1) * dx)
    n = nx * ny * nz
    me = bpy.data.meshes.new(name + "_Data")
    me.vertices.add(n)
    gains = np.ones(len(frames), np.float32)
    if dnorm > 0:
        # visible condensate outlives the sim's dilution: the solver spreads the cloud over ~30x the volume of
        # the jet cap within a second (mixing + numerical diffusion), which would leave a faint glow. Rescale
        # each frame by (1 / its 99th-percentile density) ** dnorm (running min, so the gain only rises and
        # the cloud still thins out slowly), capped at 14x
        ref = 1.0
        for i in range(len(frames)):
            di = sim["d"][i].astype(np.float32); m_ = di > 0.01
            if m_.any():
                ref = min(ref, max(float(np.percentile(di[m_], 99)), 1e-3))
            gains[i] = min((1.0 / ref) ** dnorm, 14.0)
    for i, f in enumerate(frames):
        a = me.attributes.new(f"d{f}", "FLOAT", "POINT")
        a.data.foreach_set("value", (sim["d"][i].astype(np.float32) * gains[i]).ravel())
        a = me.attributes.new(f"c{f}", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", sim["c"][i].astype(np.float32).reshape(-1))
    data = bpy.data.objects.new(name + "_Data", me); ctx.sc.collection.objects.link(data)
    data.hide_render = True

    ng = bpy.data.node_groups.new(name + "_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links.new
    M = lambda *a: _gn_math(N, L, *a)
    out = N.new("NodeGroupOutput")
    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = data
    st = N.new("GeometryNodeInputSceneTime")
    F = st.outputs["Frame"]
    f0 = M("MINIMUM", M("MAXIMUM", M("FLOOR", F), frames[0]), frames[-1] - 1)
    tt = M("MINIMUM", M("MAXIMUM", M("SUBTRACT", F, f0), 0.0), 1.0)
    f1 = M("ADD", f0, 1.0)

    def name_of2(prefix, fv):
        vs = N.new("FunctionNodeValueToString"); L(fv, vs.inputs["Value"])
        sp = N.new("FunctionNodeInputString"); sp.string = prefix
        js = N.new("GeometryNodeStringJoin")          # multi-input: the LAST linked string comes first
        L(vs.outputs["String"], js.inputs["Strings"]); L(sp.outputs[0], js.inputs["Strings"])
        return js
    # cell index of a coarse voxel (Volume Cube samples exactly at cell centres)
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ"); L(pos.outputs[0], sep.inputs[0])
    ix = M("ROUND", M("DIVIDE", M("SUBTRACT", sep.outputs[0], c0[0]), dx))
    iy = M("ROUND", M("DIVIDE", M("SUBTRACT", sep.outputs[1], c0[1]), dx))
    iz = M("ROUND", M("DIVIDE", M("SUBTRACT", sep.outputs[2], c0[2]), dx))
    idx_f = M("ADD", ix, M("MULTIPLY", nx, M("ADD", iy, M("MULTIPLY", ny, iz))))
    fi = N.new("FunctionNodeFloatToInt"); fi.rounding_mode = "ROUND"; L(idx_f, fi.inputs[0])
    joins = {}

    def sampled(prefix, dtype):
        vals = []
        for fv in (f0, f1):
            js = name_of2(prefix, fv)
            na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = dtype
            L(js.outputs[0], na.inputs["Name"])
            si = N.new("GeometryNodeSampleIndex"); si.data_type = dtype; si.domain = "POINT"
            L(oi.outputs["Geometry"], si.inputs["Geometry"]); L(na.outputs["Attribute"], si.inputs["Value"])
            L(fi.outputs[0], si.inputs["Index"])
            vals.append(si.outputs[0])
            joins.setdefault(prefix, []).append(js)
        mx = N.new("ShaderNodeMix"); mx.data_type = "FLOAT" if dtype == "FLOAT" else "VECTOR"
        L(tt, mx.inputs["Factor"])
        if dtype == "FLOAT":
            L(vals[0], mx.inputs[2]); L(vals[1], mx.inputs[3]); return mx.outputs[0]
        L(vals[0], mx.inputs[4]); L(vals[1], mx.inputs[5]); return mx.outputs[1]

    def cube(field, res, name_):
        vc = N.new("GeometryNodeVolumeCube"); vc.label = name_
        vc.inputs["Min"].default_value = c0; vc.inputs["Max"].default_value = c1
        vc.inputs["Resolution X"].default_value = res[0]; vc.inputs["Resolution Y"].default_value = res[1]
        vc.inputs["Resolution Z"].default_value = res[2]
        L(field, vc.inputs["Density"])
        g = N.new("GeometryNodeGetNamedGrid"); g.data_type = "FLOAT"; g.inputs["Name"].default_value = "density"
        L(vc.outputs[0], g.inputs["Volume"])
        return vc, g.outputs["Grid"]

    d_field = sampled("d", "FLOAT")
    c_field = sampled("c", "FLOAT_VECTOR")
    cs = N.new("ShaderNodeSeparateXYZ"); L(c_field, cs.inputs[0])
    res0 = (nx, ny, nz)
    _, gd = cube(d_field, res0, "coarse d")
    _, gx = cube(cs.outputs[0], res0, "coarse cx")
    _, gy = cube(cs.outputs[1], res0, "coarse cy")
    _, gz = cube(cs.outputs[2], res0, "coarse cz")
    # fine grid: trilinear density x wisp noise in the advected birth coordinates
    pos2 = N.new("GeometryNodeInputPosition")

    def samp(g):
        sg = N.new("GeometryNodeSampleGrid"); sg.data_type = "FLOAT"
        L(g, sg.inputs["Grid"]); L(pos2.outputs[0], sg.inputs["Position"])
        return sg.outputs[0]
    # visual density: d ** gamma. The sim dilutes the cap ~4x within 5 frames (expansion + 1.25 mm advection
    # diffusion); real condensate veils stay visible while they thin, so the thin end is lifted
    dd = M("POWER", M("MAXIMUM", samp(gd), 0.0), gamma)
    if spill_gain != 1.0:
        # the plume that rolls off the rim is a thin sheet over a bright body: give it more optical weight
        # below the lid line so it reads against the frosted can (art-directed gain, sim untouched)
        sz = N.new("ShaderNodeSeparateXYZ"); L(pos2.outputs[0], sz.inputs[0])
        sg_ = N.new("ShaderNodeMapRange"); sg_.interpolation_type = "SMOOTHSTEP"
        L(sz.outputs[2], sg_.inputs["Value"])
        sg_.inputs["From Min"].default_value = p["lid_z"] - 0.004; sg_.inputs["From Max"].default_value = p["lid_z"]
        sg_.inputs["To Min"].default_value = spill_gain; sg_.inputs["To Max"].default_value = 1.0
        dd = M("MULTIPLY", dd, sg_.outputs["Result"])
    # fade to zero over the last `edge_cells` cells of every domain face: fog that drifts out of the sim
    # box must thin out, not end on a straight planar cut
    if edge_cells > 0:
        se = N.new("ShaderNodeSeparateXYZ"); L(pos2.outputs[0], se.inputs[0])
        m_ = None
        for a in range(3):
            lo = M("SUBTRACT", se.outputs[a], c0[a]); hi = M("SUBTRACT", c1[a], se.outputs[a])
            v_ = M("MINIMUM", lo, hi)
            m_ = v_ if m_ is None else M("MINIMUM", m_, v_)
        ef = N.new("ShaderNodeMapRange"); ef.interpolation_type = "SMOOTHSTEP"
        L(m_, ef.inputs["Value"]); ef.inputs["From Min"].default_value = 0.0
        ef.inputs["From Max"].default_value = edge_cells * dx
        dd = M("MULTIPLY", dd, ef.outputs["Result"])
    if lid_fade != 1.0:
        # the thin fog layer lying in the lid well (between panel and seam): optically thinner, so the
        # dark opening and the tab foot keep reading through it (sim untouched)
        sw = N.new("ShaderNodeSeparateXYZ"); L(pos2.outputs[0], sw.inputs[0])
        rr = M("SQRT", M("ADD", M("MULTIPLY", sw.outputs[0], sw.outputs[0]), M("MULTIPLY", sw.outputs[1], sw.outputs[1])))
        inr = N.new("ShaderNodeMapRange"); inr.interpolation_type = "SMOOTHSTEP"
        L(rr, inr.inputs["Value"]); inr.inputs["From Min"].default_value = p["well_r"] - 0.0015
        inr.inputs["From Max"].default_value = p["well_r"]
        inz = N.new("ShaderNodeMapRange"); inz.interpolation_type = "SMOOTHSTEP"
        L(sw.outputs[2], inz.inputs["Value"]); inz.inputs["From Min"].default_value = p["lid_z"] + 0.0035
        inz.inputs["From Max"].default_value = p["lid_z"] + 0.0065
        keep_ = M("MAXIMUM", inr.outputs["Result"], inz.outputs["Result"])        # 1 outside the well layer
        dd = M("MULTIPLY", dd, M("ADD", lid_fade, M("MULTIPLY", 1.0 - lid_fade, keep_)))
    cc = N.new("ShaderNodeCombineXYZ")
    L(samp(gx), cc.inputs[0]); L(samp(gy), cc.inputs[1]); L(samp(gz), cc.inputs[2])
    # noise coordinates: Eulerian position dragged part-way toward the advected birth coordinates. Pure birth
    # coordinates gave a featureless cap (every parcel of the jet is born at the same few vent cells -> one
    # noise value); the blend keeps detail inside the cap and still stretches it along the flow
    pv2 = N.new("GeometryNodeInputPosition")
    vm = N.new("ShaderNodeVectorMath"); vm.operation = "SUBTRACT"
    L(cc.outputs[0], vm.inputs[0]); L(pv2.outputs[0], vm.inputs[1])
    vs_ = N.new("ShaderNodeVectorMath"); vs_.operation = "SCALE"; L(vm.outputs[0], vs_.inputs[0])
    vs_.inputs["Scale"].default_value = wisp_adv
    va = N.new("ShaderNodeVectorMath"); va.operation = "ADD"; L(pv2.outputs[0], va.inputs[0]); L(vs_.outputs[0], va.inputs[1])
    nvec = va.outputs[0]
    rk = None
    if root_keep is not None:
        # the young jet / stream column just above the opening: every parcel there is born at the same few vent
        # cells, so it shares one noise value and the erosion / wisp mask could cut the whole root away (a
        # plume floating free of the can). Below root_keep[0] (m above the lid) the masks are off, fading in
        # by root_keep[1]
        sr = N.new("ShaderNodeSeparateXYZ"); L(pos2.outputs[0], sr.inputs[0])
        rkm = N.new("ShaderNodeMapRange"); rkm.interpolation_type = "SMOOTHSTEP"
        L(sr.outputs[2], rkm.inputs["Value"])
        rkm.inputs["From Min"].default_value = p["lid_z"] + root_keep[0]
        rkm.inputs["From Max"].default_value = p["lid_z"] + root_keep[1]
        rkm.inputs["To Min"].default_value = 1.0; rkm.inputs["To Max"].default_value = 0.0
        rk = rkm.outputs["Result"]
        if len(root_keep) > 2:
            # ... only in a column over the opening (root_keep[2] .. [3] m from its axis), not the whole low cloud
            ox_, oy_ = p["origin"][0], p["origin"][1]
            ddx_ = M("SUBTRACT", sr.outputs[0], ox_); ddy_ = M("SUBTRACT", sr.outputs[1], oy_)
            rr_ = M("SQRT", M("ADD", M("MULTIPLY", ddx_, ddx_), M("MULTIPLY", ddy_, ddy_)))
            rkr = N.new("ShaderNodeMapRange"); rkr.interpolation_type = "SMOOTHSTEP"
            L(rr_, rkr.inputs["Value"])
            rkr.inputs["From Min"].default_value = root_keep[2]; rkr.inputs["From Max"].default_value = root_keep[3]
            rkr.inputs["To Min"].default_value = 1.0; rkr.inputs["To Max"].default_value = 0.0
            rk = M("MULTIPLY", rk, rkr.outputs["Result"])
        if len(root_keep) > 4:
            # partial: the root keeps some lumps / torn edges (a smooth unmasked root reads as cotton wool)
            rk = M("MULTIPLY", rk, root_keep[4])
    dd_raw = dd
    if erode > 0:
        # cloud erosion: the smooth sim density is carved by a cauliflower fbm (cm-scale lobes riding the
        # flow): thin haze is cut away, what survives is lumpy billows with crisp-ish rounded margins and
        # optically deep cores the key light can self-shadow (a diluted sim alone reads as flat glow)
        ne = N.new("ShaderNodeTexNoise"); ne.noise_dimensions = "4D"; ne.name = "Billow"
        ne.inputs["Scale"].default_value = erode_scale; ne.inputs["Detail"].default_value = 4.0
        ne.inputs["Roughness"].default_value = 0.6; ne.inputs["Distortion"].default_value = erode_dist
        L(nvec, ne.inputs["Vector"]); L(M("ADD", M("MULTIPLY", F, 0.02), 3.1), ne.inputs["W"])
        cut = M("MULTIPLY", erode, M("SUBTRACT", 1.0, ne.outputs["Fac"]))
        if erode_rel > 0:
            # erosion relative to the local density (x d ** erode_rel): thin wisps fray instead of vanishing
            cut = M("MULTIPLY", cut, M("POWER", M("MAXIMUM", dd, 1e-4), erode_rel))
        dd = M("MULTIPLY", M("MAXIMUM", M("SUBTRACT", dd, cut), 0.0), erode_gain)
        if rk is not None:
            dd = M("ADD", dd, M("MULTIPLY", rk, M("SUBTRACT", M("MULTIPLY", dd_raw, erode_gain), dd)))
    nz_ = N.new("ShaderNodeTexNoise"); nz_.noise_dimensions = "4D"
    nz_.inputs["Scale"].default_value = wisp_scale; nz_.inputs["Detail"].default_value = 3.0
    nz_.inputs["Roughness"].default_value = 0.55; nz_.inputs["Distortion"].default_value = wisp_dist
    L(nvec, nz_.inputs["Vector"])
    L(M("MULTIPLY", F, 0.035), nz_.inputs["W"])              # evolves: the veils curl and tear frame to frame
    nz_.name = "Wisp"
    # dense core keeps body, thin fog tears into veils: threshold rises as the density drops
    thr = M("SUBTRACT", wisp_base, M("MULTIPLY", wisp_thr, M("MINIMUM", M("MULTIPLY", dd, 3.0), 1.0)))
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
    L(nz_.outputs["Fac"], mr.inputs["Value"])
    L(M("SUBTRACT", thr, wisp_soft), mr.inputs["From Min"]); L(M("ADD", thr, wisp_soft), mr.inputs["From Max"])
    wm = mr.outputs["Result"] if rk is None else M("MAXIMUM", mr.outputs["Result"], rk)
    dfine = M("MULTIPLY", M("MULTIPLY", dd, wm), 1.35)
    if rk is not None and root_gain > 0:
        # fresh condensate right at the vent is optically denser than the mixed cloud: the root reads as a
        # column of fog even against the bright lid
        dfine = M("MULTIPLY", dfine, M("ADD", 1.0, M("MULTIPLY", rk, root_gain)))
    if core_mod > 0:
        # billows inside the cap: a second, coarser noise modulates the dense core (0.25x .. 1.25x) so it has
        # lumps and lanes that the key light can shade, instead of one uniform optical-depth ball
        n2 = N.new("ShaderNodeTexNoise"); n2.noise_dimensions = "4D"
        n2.inputs["Scale"].default_value = billow_scale or wisp_scale * 1.1; n2.inputs["Detail"].default_value = 2.0
        n2.inputs["Roughness"].default_value = 0.5
        L(nvec, n2.inputs["Vector"]); L(M("ADD", M("MULTIPLY", F, 0.03), 7.3), n2.inputs["W"])
        m2 = N.new("ShaderNodeMapRange"); m2.interpolation_type = "SMOOTHSTEP"
        L(n2.outputs["Fac"], m2.inputs["Value"])
        m2.inputs["From Min"].default_value = 0.32; m2.inputs["From Max"].default_value = 0.68
        m2.inputs["To Min"].default_value = 1.0 - core_mod; m2.inputs["To Max"].default_value = 1.0 + 0.25 * core_mod
        dfine = M("MULTIPLY", dfine, m2.outputs["Result"])
    resf = tuple(fine * (r - 1) + 1 for r in res0)
    vcf, _ = cube(dfine, resf, "fine density")
    sm = N.new("GeometryNodeSetMaterial")
    L(vcf.outputs[0], sm.inputs["Geometry"]); L(sm.outputs[0], out.inputs[0])

    holder = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, holder); ctx.sc.collection.objects.link(obj)
    obj.parent = ctx.can; obj.matrix_parent_inverse.identity()
    md = obj.modifiers.new("Mist", "NODES"); md.node_group = ng
    # material
    m = bpy.data.materials.new(name + "_MAT"); m.use_nodes = True
    nt = m.node_tree; NN = nt.nodes; LL = nt.links.new
    NN.remove(NN["Principled BSDF"])
    pv = NN.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*color, 1); pv.inputs["Anisotropy"].default_value = anisotropy
    pv.inputs["Absorption Color"].default_value = (1, 1, 1, 1)
    at = NN.new("ShaderNodeAttribute"); at.attribute_name = "density"
    mul = NN.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = density
    mul.name = "DensityScale"
    LL(at.outputs["Fac"], mul.inputs[0]); LL(mul.outputs[0], pv.inputs["Density"])
    LL(pv.outputs[0], NN["Material Output"].inputs["Volume"])
    holder.materials.append(m)
    sm.inputs["Material"].default_value = m
    if show_from is not None:
        for f_, v in ((0, True), (show_from, False)):
            obj.hide_render = v; obj.keyframe_insert("hide_render", frame=f_)
    return obj, data


def bake_volume(vol, directory, frames, stamp):
    """Bake the GN volume to OpenVDB (Bake node, disk) once and read it back on every later build.

    Without it Cycles' motion-blur steps re-run the whole field -> grid build 3x per frame (+~10 s/frame).
    The bake is keyed by `stamp` (sim params + code); a stale or partial bake is rebuilt (~1-2 s / frame)."""
    import shutil
    import bpy
    md = vol.modifiers["Mist"]; ng = md.node_group
    out = [n for n in ng.nodes if n.bl_idname == "NodeGroupOutput"][0]
    lk = out.inputs[0].links[0]; src = lk.from_socket
    bk = ng.nodes.new("GeometryNodeBake"); bk.bake_items.new("GEOMETRY", "Geometry")
    ng.links.remove(lk); ng.links.new(src, bk.inputs[0]); ng.links.new(bk.outputs[0], out.inputs[0])
    b = md.bakes[0]
    b.use_custom_path = True; b.directory = directory
    b.use_custom_simulation_frame_range = True; b.frame_start = frames[0]; b.frame_end = frames[-1]
    b.bake_mode = "ANIMATION"; b.bake_target = "DISK"
    sfile = os.path.join(directory, "STAMP")
    ok = os.path.exists(sfile) and open(sfile).read().strip() == stamp and all(
        os.path.exists(os.path.join(directory, "meta", f"{f:05d}_00000.json")) for f in frames)
    if not ok:
        if os.path.isdir(directory):
            shutil.rmtree(directory)
        os.makedirs(directory, exist_ok=True)
        sc = bpy.context.scene; keep = sc.frame_current
        with bpy.context.temp_override(object=vol, active_object=vol, selected_objects=[vol]):
            bpy.ops.object.geometry_node_bake_single(session_uid=vol.session_uid, modifier_name=md.name,
                                                     bake_id=b.bake_id)
        sc.frame_set(keep)
        with open(sfile, "w") as fh:
            fh.write(stamp + "\n")
    return ok


def add_mist(ctx, sim_params=None, cache_root=None, puff_params=None, **vol_kw):
    """simulate (cached) or puff_mist -> GN volume -> disk bake (cached). Returns the volume object."""
    import inspect
    import bpy
    root = cache_root or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "cache")
    os.makedirs(root, exist_ok=True)
    gi = os.path.join(root, ".gitignore")
    if not os.path.exists(gi):
        with open(gi, "w") as fh:
            fh.write("# simulation / GN bakes, rebuilt automatically by the shot build\n*\n")
    if puff_params is not None:
        sim = puff_mist(puff_params)
        skey = hashlib.sha1((json.dumps(sim["p"], sort_keys=True) + inspect.getsource(puff_mist)).encode()).hexdigest()[:10]
    else:
        sim = simulate(sim_params, cache_dir=root, verbose=False)
        skey = _key(sim["p"])
    vol, data = add_volume(ctx, sim, **vol_kw)
    stamp = hashlib.sha1((skey + json.dumps({k: v for k, v in vol_kw.items() if k in ("wisp_scale", "fine", "gamma", "spill_gain", "wisp_thr", "edge_cells", "lid_fade", "wisp_adv", "core_mod", "wisp_base", "billow_scale", "erode", "erode_scale", "erode_gain", "dnorm", "erode_rel", "wisp_dist", "wisp_soft", "erode_dist", "root_keep", "root_gain")}, sort_keys=True)
                          + inspect.getsource(add_volume)).encode()).hexdigest()[:12]
    keep = {f"s03_co2_{skey}.npz", f"s03_co2_vdb_{stamp}"}
    import shutil
    for fn in os.listdir(root):                       # drop stale sims / bakes of earlier parameter sets
        if fn.startswith("s03_co2_") and fn not in keep:
            pth = os.path.join(root, fn)
            shutil.rmtree(pth) if os.path.isdir(pth) else os.remove(pth)
    bdir = os.path.join(root, f"s03_co2_vdb_{stamp}")
    bake_volume(vol, bdir, sim["frames"], stamp)
    # the data mesh is only needed to (re)bake: drop the ~250 MB of per-frame attributes from the scene
    me = data.data
    bpy.data.objects.remove(data); bpy.data.meshes.remove(me)
    return _vdb_sequence(ctx, vol, bdir, sim["frames"], vol_kw.get("show_from"))


def _vdb_sequence(ctx, gn_obj, bdir, frames, show_from=None):
    """Swap the GN object for a plain OpenVDB sequence Volume reading the bake (a GN Bake node is not
    re-read by a fresh in-memory build, so the bake is consumed like any VDB cache)."""
    import bpy
    sdir = os.path.join(bdir, "seq"); os.makedirs(sdir, exist_ok=True)
    for i, f in enumerate(frames):
        dst = os.path.join(sdir, f"mist_{i + 1:04d}.vdb")
        if not os.path.lexists(dst):
            os.symlink(os.path.join("..", "blobs", f"{f:05d}_00000_file_1.vdb"), dst)
    name = gn_obj.name
    mat = gn_obj.data.materials[0]
    parent, mpi, mw = gn_obj.parent, gn_obj.matrix_parent_inverse.copy(), gn_obj.matrix_basis.copy()
    ng = gn_obj.modifiers["Mist"].node_group; me = gn_obj.data
    bpy.data.objects.remove(gn_obj); bpy.data.meshes.remove(me); bpy.data.node_groups.remove(ng)
    vd = bpy.data.volumes.new(name)
    vd.filepath = os.path.join(sdir, "mist_0001.vdb")
    vd.is_sequence = True; vd.frame_start = frames[0]; vd.frame_duration = len(frames)
    vd.frame_offset = 0; vd.sequence_mode = "CLIP"
    vd.materials.append(mat)
    obj = bpy.data.objects.new(name, vd); ctx.sc.collection.objects.link(obj)
    obj.parent = parent; obj.matrix_parent_inverse = mpi; obj.matrix_basis = mw
    if show_from is not None:
        for f_, v in ((0, True), (show_from, False)):
            obj.hide_render = v; obj.keyframe_insert("hide_render", frame=f_)
    return obj
