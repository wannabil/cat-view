"""The cat: two furred forelegs built from ellipsoids and hair, whiskers, and a body that exists only as a shadow."""
from lib import *
UPPER, FORE = .115, .125
OR_, DK, WH = np.array([.56, .235, .062]), np.array([.27, .085, .018]), np.array([.80, .765, .70])     # orange, tabby stripe, white sock


def fur_mat():
    mat, t = material('fur')
    strand = t.n('ShaderNodeHairInfo').outputs
    tip = t.rng(strand['Intercept'], .0, .45)                                  # hairs are darker and greyer at the root
    tint = t.mix(tip, t.hsv(t.col(), sa=.75, v=.55), t.col())
    tint = t.hsv(tint, v=t.rng(strand['Random'], 0, 1, .80, 1.18))
    t.out(t.n('ShaderNodeBsdfHairPrincipled', {'Color': tint, 'Roughness': .36, 'Radial Roughness': .5, 'IOR': 1.40, 'Random Roughness': .25}, model='CHIANG', parametrization='COLOR'))
    return mat


def skin_mat():
    mat, t = material('catskin')
    t.out(t.pbr(t.hsv(t.col(), sa=.8, v=.55), .8, spec=.2))
    return mat


def coat(x, side, g):
    """Colour of a hair by its place along the leg: x = metres above the wrist (negative on the paw)."""
    edge = .030 + .012 * np.sin(side * 2 + 1.3) + g.normal(0, .0035, len(x)); w = ss(-.004, .006, edge - x)[:, None]
    band = ss(.25, .75, .5 + .5 * np.sin(x * 2 * np.pi / .034 + .9 * np.sin(side) + .6))[:, None] * (.70 + .30 * np.cos(side)[:, None] ** 2)
    band = band * 1.0; o = OR_ * (1 - band) + DK * .62 * band; pale = ss(.2, .9, -np.cos(side))[:, None] * .55; o = o * (1 - pale) + np.array([.70, .47, .27]) * pale
    return o * (1 - w) + WH * w

def surface(E, n, g):
    """n points on the outside of a set of ellipsoids [(centre, radii)]: position, normal."""
    A = np.array([np.prod(r) ** (2 / 3) for _, r in E]); k = g.choice(len(E), n * 2, p=A / A.sum()); d = unit(g.normal(size=(n * 2, 3))); C = np.array([e[0] for e in E]); R = np.array([e[1] for e in E])
    w = np.linalg.norm(d / R[k], axis=1) * np.prod(R[k], 1) ** (1 / 3); keep = g.random(n * 2) < w / w.max() * 1.6                      # even density over the surface
    p = C[k] + d * R[k]; N = unit(d / R[k])
    for j in range(len(E)): keep &= (j == k) | ((((p - C[j]) / R[j]) ** 2).sum(1) > .97)
    return p[keep][:n], N[keep][:n]

def coat_curves(name, p, N, flow, ln, lift, col, rad, mat, g, clump=.55, K=5):
    n = len(p); ln = ln * g.uniform(.65, 1.15, n); d = flow - N * (flow * N).sum(1, keepdims=True); d = unit(d + g.normal(0, .16, (n, 3)) * 1.); d = unit(d + N * (lift * g.uniform(.7, 1.3, n))[:, None])
    nc = max(8, n // 16); ci = g.choice(n, nc, False)
    best = np.concatenate([np.argmin(((q[:, None] - p[ci][None]) ** 2).sum(2), 1) for q in np.array_split(p, max(1, n // 2000))])       # neighbouring hairs share a lock
    pull = (p[ci][best] - p); pull -= N * (pull * N).sum(1, keepdims=True); jit = g.normal(0, .22, (nc, 3))[best] + g.normal(0, .10, (n, 3))
    s = np.linspace(0, 1, K)[None, :, None]; P = p[:, None] + (d[:, None] * s - N[:, None] * (.30 * s ** 2) * lift[:, None, None] + jit[:, None] * s ** 2 * .45) * ln[:, None, None] + pull[:, None] * clump * s ** 1.4
    r = rad * g.uniform(.8, 1.2, n)[:, None] * np.array([1, .95, .82, .55, .08])[None]; return curves(name, P, r, col, mat)


class Leg:
    """upper arm, forearm, paw: three rigid parts, fur overlapping the joints."""
    def __init__(s, side, mats):
        g = np.random.default_rng(11 + side); s.side = side; n = 'L' if side > 0 else 'R'; fur, skin = mats; s.parts = []
        def limb(nm, L, r0, r1, count, x_of, ln):
            E = [((L * t, 0, 0), (L * .16 + .010, r0 + (r1 - r0) * t, (r0 + (r1 - r0) * t) * 1.08)) for t in np.linspace(.02, .98, 9)]
            p, N = surface(E, count, g); x = x_of(p[:, 0]); a = np.arctan2(N[:, 1], N[:, 2]); col = coat(x, a, g)
            f = coat_curves(nm + n, p, N, np.tile([1., 0, 0], (len(p), 1)), np.interp(x, [0, .03, .12, .24], ln), np.full(len(p), .34), col, .000052, fur, g)
            v, fa = tube(np.column_stack([np.linspace(0, L, 14), np.zeros(14), np.zeros(14)]), np.linspace(r0, r1, 14) * .97, 18); o = obj(mesh(nm + 'skin' + n, v, fa, skin, np.tile(OR_ * .8, (len(v), 1)) if nm == 'upper' else coat(x_of(v[:, 0]), 0 * v[:, 0], g), smooth=np.ones(len(fa), bool)))
            return [f, o]
        s.upper = limb('upper', UPPER, .031, .021, 26000, lambda x: FORE + UPPER - x, (.006, .008, .012, .016))
        s.fore = limb('fore', FORE, .0195, .0128, 42000, lambda x: FORE - x, (.0062, .0078, .0110, .013))
        E = [((.004, 0, .000), (.018, .0130, .0125)), ((.018, 0, -.0035), (.022, .0158, .0120))] + [((x, y, -.0075), (.0125, .0066, .0082)) for x, y in ((.0350, -.0128), (.0415, -.0045), (.0415, .0045), (.0350, .0128))]
        p, N = surface(E, 30000, g); fl = np.stack([np.ones(len(p)), p[:, 1] * 9, -.25 + 0 * p[:, 0]], 1); col = coat(-p[:, 0], 0 * p[:, 0], g)
        s.paw = [coat_curves('paw' + n, p, N, fl, np.interp(p[:, 0], [0, .02, .045, .055], [.0060, .0050, .0034, .0024]), np.full(len(p), .30), col, .000044, fur, g, .5)]
        for i, (c, r) in enumerate(E): v, f = ellipsoid(c, np.array(r) * .97); s.paw.append(obj(mesh(f'pawskin{n}{i}', v, f, skin, np.tile(WH, (len(v), 1)), smooth=np.ones(len(f), bool))))
        v, f = ellipsoid((.026, 0, -.0125), (.011, .010, .0042)); s.paw.append(obj(mesh('pad' + n, v, f, skin, np.tile([.62, .27, .24], (len(v), 1)), smooth=np.ones(len(f), bool))))
        for i, (c, r) in enumerate(E[2:]):                                                                           # claws, just showing
            q = np.linspace(0, 1, 6)[:, None]; P = np.array(c) + np.array([.0095, 0, -.0005]) + q * [.0062, 0, -.0005] - q ** 2 * [0, 0, .0036]; v, f = tube(P, np.linspace(.0009, .00012, 6), 8); s.paw.append(obj(mesh(f'claw{n}{i}', v, f, skin, np.tile([.75, .62, .52], (len(v), 1)), smooth=np.ones(len(f), bool))))
        s.parts = s.upper + s.fore + s.paw

    def drive(s, times, shoulder, wrist, paw, pole):
        """Two-bone reach. shoulder, wrist, pole (where the elbow points): one vector per time; paw: rotation matrices (forward, left, up)."""
        reach = wrist - shoulder
        dist = np.sqrt((reach ** 2).sum(1))
        grow = np.clip(dist / (.985 * (UPPER + FORE)), 1, None)                # a leg stretches a little before it would tear off
        upper, fore = UPPER * grow, FORE * grow
        dist = np.clip(dist, abs(upper - fore) + 1e-4, None)
        toward = unit(reach)
        bend = unit(pole - toward * np.einsum('ij,ij->i', pole, toward)[:, None])
        cosine = (upper ** 2 + dist ** 2 - fore ** 2) / (2 * upper * dist)     # law of cosines at the shoulder
        sine = np.sqrt(np.clip(1 - cosine ** 2, 0, None))
        elbow = shoulder + upper[:, None] * (cosine[:, None] * toward + sine[:, None] * bend)
        stretch = np.column_stack([grow, np.ones_like(grow), np.ones_like(grow)])
        for parts, start, end in ((s.upper, shoulder, elbow), (s.fore, elbow, wrist)):
            axis = unit(end - start)
            across = unit(np.cross(-bend, axis))
            basis = np.stack([axis, across, np.cross(axis, across)], 2)
            for part in parts:
                drive(part, times, start, basis)
                animate(part, 'scale', times, stretch)
        for part in s.paw:
            drive(part, times, wrist, paw)


def whiskers(cam, mat):
    """Long white whiskers in the corners of the eye, fixed to the head."""
    g = np.random.default_rng(6); P = []
    for sd in (-1, 1):
        for i in range(5):
            a = D(8 + 13 * i) ; r = np.array([sd * .021, -.024 - .002 * i, -.016]); d = unit([sd * 1., -.10 - .13 * i + .22, -.62 + .10 * i]); L = g.uniform(.052, .072); q = np.linspace(0, 1, 9)[:, None]; P.append(r + d * q * L + np.array([0, -1., 0]) * (q ** 2) * L * g.uniform(.15, .32))
    P = np.array(P); r = np.linspace(1, .12, 9)[None] * .00030 * np.ones((len(P), 1)); o = curves('whiskers', P, r, np.tile([.9, .88, .84], (len(P), 1)), mat); o.parent = cam; o.cycles.use_motion_blur = True; return o


def shadow_body():
    """Head with ears, trunk, tail and hind legs around the eye (x ahead, y left, z up). Only its shadow is seen."""
    m, t = material('shadowcat'); t.out(t.n('ShaderNodeBsdfDiffuse', {0: (.05, .02, .01, 1)})); V, F, n = [], [], 0
    parts = [ellipsoid((-.035, 0, .002), (.050, .046, .042)), ellipsoid((-.20, 0, -.035), (.150, .056, .062)), ellipsoid((-.33, 0, -.040), (.075, .062, .070))]
    for sd in (1, -1):
        parts.append(tube([(-.045, .026 * sd, .025), (-.047, .034 * sd, .055), (-.050, .038 * sd, .082)], [.022, .014, .001], 8))
        parts.append(tube([(-.33, .040 * sd, -.05), (-.30, .045 * sd, -.11), (-.36, .045 * sd, -.17)], [.034, .020, .012], 8))
    q = np.linspace(0, 1, 16); parts.append(tube(np.stack([-.39 - .10 * q - .05 * np.sin(q * 2.6), .02 * np.sin(q * 4), -.02 + .26 * q ** 1.2], 1), .016 - .007 * q, 10))
    for v, f in parts: V.append(v); F.append(f + n); n += len(v)
    o = obj(mesh('shadowcat', np.concatenate(V), np.concatenate(F), m))
    o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = False          # only its shadow is left
    return o
