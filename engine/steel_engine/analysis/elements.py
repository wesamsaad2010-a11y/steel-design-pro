"""3D frame element: local axes, stiffness, equivalent member loads.

Euler-Bernoulli beam-column with 6 DOFs per node (ux, uy, uz, rx, ry, rz),
shear deformation neglected. End releases are condensed out of the element
(static condensation), so a released end transfers no moment or torque.
A truss element is a frame element with both bending moments released at
both ends and torsion released at end j: it carries axial force only, and
transverse loads on it are carried to its ends as on a simple beam.

Local axes (docs/sign-conventions.md):

* x from node i to node j.
* For a member that is not vertical, z is the component of global Z normal
  to x (pointing up) and y = z x x. For a vertical member, y = global Y and
  z = x x y (for a column along +Z, z = -X).
* The roll angle ``beta`` rotates y and z about x (right-hand rule).
* The section's major axis x-x bends about local y (web along local z);
  section Ix -> Iy_local, section Iy -> Iz_local.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

Vec = NDArray[np.float64]
Mat = NDArray[np.float64]

VERTICAL_TOL = 1e-9


def local_axes(pi: Vec, pj: Vec, beta_deg: float = 0.0) -> Mat:
    """Rotation matrix R (3x3) whose rows are local x, y, z in global axes."""
    d = pj - pi
    length = float(np.linalg.norm(d))
    if length <= 0:
        raise ValueError("Zero-length member")
    x = d / length
    if math.hypot(x[0], x[1]) < VERTICAL_TOL:
        y = np.array([0.0, 1.0, 0.0])
        z = np.cross(x, y)
    else:
        up = np.array([0.0, 0.0, 1.0])
        z = up - x * float(up @ x)
        z /= np.linalg.norm(z)
        y = np.cross(z, x)
    if beta_deg:
        b = math.radians(beta_deg)
        y, z = math.cos(b) * y + math.sin(b) * z, -math.sin(b) * y + math.cos(b) * z
    return np.vstack([x, y, z])


def transformation(r: Mat) -> Mat:
    """12x12 block-diagonal transformation T (local = T @ global)."""
    t = np.zeros((12, 12))
    for k in range(4):
        t[3 * k : 3 * k + 3, 3 * k : 3 * k + 3] = r
    return t


def local_stiffness(
    e: float, g: float, a: float, iy: float, iz: float, j: float, length: float
) -> Mat:
    """Standard 12x12 Euler-Bernoulli stiffness in local axes.

    DOF order per end: ux, uy, uz, rx, ry, rz.
    """
    k = np.zeros((12, 12))
    L = length
    ea, gj = e * a / L, g * j / L
    k[0, 0] = k[6, 6] = ea
    k[0, 6] = k[6, 0] = -ea
    k[3, 3] = k[9, 9] = gj
    k[3, 9] = k[9, 3] = -gj
    # bending in the x-y plane (uy, rz) uses Iz
    c1, c2, c3, c4 = 12 * e * iz / L**3, 6 * e * iz / L**2, 4 * e * iz / L, 2 * e * iz / L
    for (r, c), v in {
        (1, 1): c1, (1, 5): c2, (1, 7): -c1, (1, 11): c2,
        (5, 5): c3, (5, 7): -c2, (5, 11): c4,
        (7, 7): c1, (7, 11): -c2,
        (11, 11): c3,
    }.items():  # fmt: skip
        k[r, c] = k[c, r] = v
    # bending in the x-z plane (uz, ry) uses Iy; ry = -dw/dx
    c1, c2, c3, c4 = 12 * e * iy / L**3, 6 * e * iy / L**2, 4 * e * iy / L, 2 * e * iy / L
    for (r, c), v in {
        (2, 2): c1, (2, 4): -c2, (2, 8): -c1, (2, 10): -c2,
        (4, 4): c3, (4, 8): c2, (4, 10): c4,
        (8, 8): c1, (8, 10): c2,
        (10, 10): c3,
    }.items():  # fmt: skip
        k[r, c] = k[c, r] = v
    return k


def shape_rows(xi: float, length: float) -> Mat:
    """3x12 matrix N(x): local displacement (u, v, w) = N @ local end DOFs."""
    h1 = 1 - 3 * xi**2 + 2 * xi**3
    h2 = (xi - 2 * xi**2 + xi**3) * length
    h3 = 3 * xi**2 - 2 * xi**3
    h4 = (-(xi**2) + xi**3) * length
    n = np.zeros((3, 12))
    n[0, 0], n[0, 6] = 1 - xi, xi
    n[1, 1], n[1, 5], n[1, 7], n[1, 11] = h1, h2, h3, h4
    n[2, 2], n[2, 4], n[2, 8], n[2, 10] = h1, -h2, h3, -h4
    return n


@dataclass(frozen=True)
class DistributedLoad:
    """Linearly varying load per unit length (N/mm), local components, from
    x1 to x2 (mm from end i)."""

    x1: float
    x2: float
    q1: Vec
    q2: Vec

    def at(self, x: float) -> Vec:
        f = (x - self.x1) / (self.x2 - self.x1)
        return self.q1 + (self.q2 - self.q1) * f


@dataclass(frozen=True)
class PointLoad:
    x: float  # mm from end i
    p: Vec  # local components, N


@dataclass
class MemberLoading:
    distributed: list[DistributedLoad] = field(default_factory=list)
    points: list[PointLoad] = field(default_factory=list)

    def scaled(self, factor: float) -> MemberLoading:
        return MemberLoading(
            [DistributedLoad(d.x1, d.x2, d.q1 * factor, d.q2 * factor) for d in self.distributed],
            [PointLoad(p.x, p.p * factor) for p in self.points],
        )

    def extend(self, other: MemberLoading) -> None:
        self.distributed += other.distributed
        self.points += other.points


_GAUSS = np.polynomial.legendre.leggauss(4)


def equivalent_loads(loading: MemberLoading, length: float) -> Vec:
    """Work-equivalent nodal loads (12, local). For Euler-Bernoulli beams
    these equal the fixed-end reactions with opposite sign (exact)."""
    p = np.zeros(12)
    gx, gw = _GAUSS
    for d in loading.distributed:
        half, mid = (d.x2 - d.x1) / 2, (d.x2 + d.x1) / 2
        for t, w in zip(gx, gw, strict=True):
            x = mid + half * t
            p += shape_rows(x / length, length).T @ d.at(x) * (w * half)
    for pt in loading.points:
        p += shape_rows(pt.x / length, length).T @ pt.p
    return p


def condense(k: Mat, p: Vec, released: list[int]) -> tuple[Mat, Vec]:
    """Static condensation of released local DOFs. Returns the 12x12
    stiffness and load vector with zero rows/columns at the released DOFs."""
    if not released:
        return k, p
    r = [i for i in range(12) if i not in released]
    c = released
    kcc_inv = np.linalg.inv(k[np.ix_(c, c)])
    ks = np.zeros((12, 12))
    ks[np.ix_(r, r)] = k[np.ix_(r, r)] - k[np.ix_(r, c)] @ kcc_inv @ k[np.ix_(c, r)]
    ps = np.zeros(12)
    ps[r] = p[r] - k[np.ix_(r, c)] @ kcc_inv @ p[c]
    return ks, ps


def geometric_stiffness(n_axial: float, length: float, a: float, iy: float, iz: float) -> Mat:
    """Consistent geometric stiffness (12x12, local) of a beam-column with
    axial force ``n_axial`` (tension positive), cubic displacement field.

    Captures P-Delta (chord rotation) exactly and P-delta (member curvature)
    approximately; members are subdivided so that P-delta is represented.
    The torsional term uses the polar moment Iy + Iz about the centroid
    (doubly symmetric sections).
    """
    L = length
    c = n_axial / L
    kg = np.zeros((12, 12))
    a1, a2, a3, a4 = 6 / 5, L / 10, 2 * L**2 / 15, L**2 / 30
    # x-y plane (uy, rz)
    for (r, s), v in {
        (1, 1): a1, (1, 5): a2, (1, 7): -a1, (1, 11): a2,
        (5, 5): a3, (5, 7): -a2, (5, 11): -a4,
        (7, 7): a1, (7, 11): -a2,
        (11, 11): a3,
    }.items():  # fmt: skip
        kg[r, s] = kg[s, r] = c * v
    # x-z plane (uz, ry), ry = -dw/dx
    for (r, s), v in {
        (2, 2): a1, (2, 4): -a2, (2, 8): -a1, (2, 10): -a2,
        (4, 4): a3, (4, 8): a2, (4, 10): -a4,
        (8, 8): a1, (8, 10): a2,
        (10, 10): a3,
    }.items():  # fmt: skip
        kg[r, s] = kg[s, r] = c * v
    ip = (iy + iz) / a
    kg[3, 3] = kg[9, 9] = c * ip
    kg[3, 9] = kg[9, 3] = -c * ip
    return kg


def string_geometric_stiffness(n_axial: float, length: float) -> Mat:
    """Geometric stiffness of a pin-ended (truss) member: chord rotation only,
    N / L on the transverse translations (P-Delta of the member chord).

    A truss member is not subdivided and its own flexural buckling is a
    member design check (AISC Chapter E), not part of the frame analysis.
    """
    kg = np.zeros((12, 12))
    c = n_axial / length
    for a, b in ((1, 7), (2, 8)):
        kg[a, a] = kg[b, b] = c
        kg[a, b] = kg[b, a] = -c
    return kg
