"""Elastic buckling of thin-walled open sections by the semi-analytical finite
strip method (AISI S100-16 Appendix 2, Section 2.2 "Numerical Solutions").

Each strip is a flat plate strip with membrane and plate-bending stiffness,
simply supported ends and a single longitudinal half-wave of length ``a``:

    u = [N_lin] {u} sin(pi y / a),   v = [N_lin] {v} cos(pi y / a),
    w = [N_herm] {w, theta} sin(pi y / a)

(u transverse in the strip plane, v longitudinal, w out of plane). The
elastic stiffness comes from the membrane strains (ex, ey, gxy) and plate
curvatures (kx, ky, kxy) of an isotropic plate; the geometric stiffness from
the work of the longitudinal stress on (du/dy)^2 + (dv/dy)^2 + (dw/dy)^2.
Integrals across the strip are evaluated by Gauss quadrature, exact for the
polynomials involved. The result over a range of half-wavelengths is the
signature curve; its first minimum is local buckling and the second
distortional buckling (AISI S100-16 Commentary, Appendix 2.2).

Units: mm, N, MPa. Compression is positive in the reference stress.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.linalg import eigh

_GAUSS_X, _GAUSS_W = np.polynomial.legendre.leggauss(6)


@dataclass(frozen=True)
class Strip:
    i: int
    j: int
    t: float


@dataclass(frozen=True)
class CrossSection:
    """Centreline nodes (x horizontal, z vertical), strips and material."""

    nodes: np.ndarray  # (n, 2)
    strips: tuple[Strip, ...]
    E: float
    nu: float = 0.3
    restraints: tuple[tuple[int, int], ...] = ()  # (node, dof 0..3) held at zero


def _shape(x: float, b: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Linear (N, dN) and Hermite (H, dH, ddH) shape functions at x in [0, b]."""
    s = x / b
    n = np.array([1 - s, s])
    dn = np.array([-1 / b, 1 / b])
    h = np.array([1 - 3 * s**2 + 2 * s**3, x * (1 - s) ** 2, 3 * s**2 - 2 * s**3, x * (s**2 - s)])
    dh = np.array(
        [
            (-6 * s + 6 * s**2) / b,
            1 - 4 * s + 3 * s**2,
            (6 * s - 6 * s**2) / b,
            3 * s**2 - 2 * s,
        ]
    )
    ddh = np.array([(-6 + 12 * s) / b**2, (-4 + 6 * s) / b, (6 - 12 * s) / b**2, (6 * s - 2) / b])
    return n, dn, h, dh, ddh


# local strip DOF order: u1, v1, w1, th1, u2, v2, w2, th2
_U = [0, 4]
_V = [1, 5]
_W = [2, 3, 6, 7]


def strip_matrices(
    b: float, t: float, E: float, nu: float, a: float, s1: float, s2: float
) -> tuple[np.ndarray, np.ndarray]:
    """Elastic and geometric stiffness (8 x 8, local axes) of one strip.

    s1, s2: longitudinal stress (compression positive) at the strip edges.
    The common factor a/2 from the longitudinal integrals is kept.
    """
    km = math.pi / a
    dm = E * t / (1 - nu**2) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
    db = E * t**3 / (12 * (1 - nu**2)) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
    ke = np.zeros((8, 8))
    kg = np.zeros((8, 8))
    for gx, gw in zip(_GAUSS_X, _GAUSS_W, strict=True):
        x = (gx + 1) * b / 2
        wgt = gw * b / 2
        n, dn, h, dh, ddh = _shape(x, b)
        bm = np.zeros((3, 8))
        bm[0, _U] = dn  # ex = du/dx (sin)
        bm[1, _V] = -km * n  # ey = dv/dy (sin)
        bm[2, _U] = km * n  # gxy = du/dy + dv/dx (cos)
        bm[2, _V] = dn
        bb = np.zeros((3, 8))
        bb[0, _W] = -ddh  # kx = -d2w/dx2 (sin)
        bb[1, _W] = km**2 * h  # ky = -d2w/dy2 (sin)
        bb[2, _W] = -2 * km * dh  # kxy = -2 d2w/dxdy (cos)
        ke += wgt * (bm.T @ dm @ bm + bb.T @ db @ bb)
        sig = s1 * (1 - x / b) + s2 * x / b
        g = np.zeros((3, 8))
        g[0, _U] = n
        g[1, _V] = n
        g[2, _W] = h
        kg += wgt * sig * t * km**2 * (g.T @ g)
    return ke * a / 2, kg * a / 2


def _rotation(c: float, s: float) -> np.ndarray:
    """Global (X, V, Z, theta) per node -> local (u, v, w, theta)."""
    r = np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]])
    out = np.zeros((8, 8))
    out[:4, :4] = r
    out[4:, 4:] = r
    return out


def load_factor(sec: CrossSection, stress: np.ndarray, a: float) -> float:
    """Smallest positive buckling factor on the nodal reference stresses at
    half-wavelength a (inf if the stresses cannot cause buckling)."""
    n = len(sec.nodes)
    k = np.zeros((4 * n, 4 * n))
    g = np.zeros((4 * n, 4 * n))
    for st in sec.strips:
        p, q = sec.nodes[st.i], sec.nodes[st.j]
        b = float(np.hypot(*(q - p)))
        c, s = (q - p) / b
        ke, kg = strip_matrices(b, st.t, sec.E, sec.nu, a, stress[st.i], stress[st.j])
        r = _rotation(float(c), float(s))
        dof = [4 * st.i + d for d in range(4)] + [4 * st.j + d for d in range(4)]
        ix = np.ix_(dof, dof)
        k[ix] += r.T @ ke @ r
        g[ix] += r.T @ kg @ r
    if sec.restraints:
        keep = sorted(set(range(4 * n)) - {4 * i + d for i, d in sec.restraints})
        k, g = k[np.ix_(keep, keep)], g[np.ix_(keep, keep)]
    # K phi = lambda G phi  <=>  G phi = mu K phi with mu = 1 / lambda, K positive definite
    mu = eigh(g, k, eigvals_only=True)
    top = float(np.max(mu))
    return 1.0 / top if top > 1e-12 else math.inf


@dataclass(frozen=True)
class Signature:
    lengths: np.ndarray
    factors: np.ndarray

    def minima(self) -> list[tuple[float, float]]:
        """Local minima (half-wavelength, load factor), shortest first."""
        f = self.factors
        out = []
        for k in range(1, len(f) - 1):
            if f[k] < f[k - 1] and f[k] <= f[k + 1]:
                out.append((float(self.lengths[k]), float(f[k])))
        return out

    def at(self, a: float) -> float:
        """Load factor at half-wavelength a (log interpolation of the curve)."""
        return float(np.interp(math.log(a), np.log(self.lengths), self.factors))


def signature_curve(
    sec: CrossSection, stress: np.ndarray, a_min: float, a_max: float, n: int = 60
) -> Signature:
    lengths = np.geomspace(a_min, a_max, n)
    return Signature(lengths, np.array([load_factor(sec, stress, a) for a in lengths]))


def refine_minimum(
    sec: CrossSection, stress: np.ndarray, a0: float, ratio: float = 1.15
) -> tuple[float, float]:
    """Golden-section search of the signature curve around a0."""
    lo, hi = math.log(a0 / ratio), math.log(a0 * ratio)
    gr = (math.sqrt(5) - 1) / 2
    c, d = hi - gr * (hi - lo), lo + gr * (hi - lo)
    fc, fd = load_factor(sec, stress, math.exp(c)), load_factor(sec, stress, math.exp(d))
    for _ in range(25):
        if fc < fd:
            hi, d, fd = d, c, fc
            c = hi - gr * (hi - lo)
            fc = load_factor(sec, stress, math.exp(c))
        else:
            lo, c, fc = c, d, fd
            d = lo + gr * (hi - lo)
            fd = load_factor(sec, stress, math.exp(d))
    a = math.exp((lo + hi) / 2)
    return a, load_factor(sec, stress, a)
