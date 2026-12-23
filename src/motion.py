"""The performance, in plain numpy: eye, head, paws, fish, car, eyelids, focus and exposure over 30 seconds. No Blender in here, so sound can read it too."""
import numpy as np
FPS, NF = 30, 900
Z0, GAP1, ZL = 12.0, 6.05, 11.70; AL = np.array([0., 300., 0.]); FISH = np.array([7.30, 0., .262]); BOXX = -1.10
T_OFF, T_LAND, CUT1, CUT2 = 9.62, 11.32, 12.75, 26.02
D = np.radians

def ss(a, b, x):
    """Smooth ramp from 0 at a to 1 at b."""
    ramp = ((x - a) / (b - a)).clip(0, 1)
    return ramp ** 2 * (3 - 2 * ramp)
def bell(a, b, x): u = np.clip((x - a) / (b - a), 0, 1); return np.sin(np.pi * u) ** 2
def key(t, K):
    """Monotone cubic through (time, value) pairs: no overshoot, flat at the ends."""
    x, y = np.array(K, float).T; h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x))
    s = d[:-1] * d[1:] > 0; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; m[1:-1][s] = ((w1 + w2)[s]) / (w1[s] / d[:-1][s] + w2[s] / d[1:][s])
    t = np.clip(t, x[0], x[-1]); i = np.clip(np.searchsorted(x, t, 'right') - 1, 0, len(h) - 1); u = (t - x[i]) / h[i]; u2, u3 = u * u, u ** 3
    return (2 * u3 - 3 * u2 + 1) * y[i] + (u3 - 2 * u2 + u) * h[i] * m[i] + (3 * u2 - 2 * u3) * y[i + 1] + (u3 - u2) * h[i] * m[i + 1]
def noise(t, seed, f):
    g = np.random.default_rng(seed); return sum(a * np.sin(2 * np.pi * f * k * t + g.uniform(0, 6.28)) for k, a in ((1, .5), (1.7, .3), (2.9, .2)))
def Rz(a): c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a); return np.stack([np.stack([c, -s, z], -1), np.stack([s, c, z], -1), np.stack([z, z, o], -1)], -2)
def Ry(a): c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a); return np.stack([np.stack([c, z, s], -1), np.stack([z, o, z], -1), np.stack([-s, z, c], -1)], -2)
def Rx(a): c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a); return np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], -2)
def ap(R, v): return np.einsum('nij,nj->ni', R, np.broadcast_to(v, (len(R), 3)))
def lerp(a, b, w): w = np.asarray(w)[:, None]; return a * (1 - w) + b * w

def gait(s, L, duty, off, fwd, H):
    """Foot place along the path, its height and toe pitch, for a body at arc length s. Feet stand still while they carry weight."""
    p = s / L + off; k = np.floor(p); f = p - k; q = np.clip((f - duty) / (1 - duty), 0, 1); return (k - off + duty / 2) * L + fwd + L * ss(0, 1, q), H * np.sin(np.pi * q) ** 1.2, D(55.) * np.sin(np.pi * np.clip(q * 1.5, 0, 1)) - D(16.) * bell(.6, 1.0, q), k

def track(t):
    """t: any array of times -> dict of arrays."""
    t = np.asarray(t, float); n = len(t); o = {}; A = t < CUT1; C = t >= CUT2; B = ~A & ~C
    # ---- eye: along the path, height over what it stands on
    xa = key(t, [(0, -1.28), (2.4, -1.27), (3.4, -.84), (4.1, -.25), (7.3, 3.50), (8.05, 4.02), (9.0, 4.05), (9.45, 3.93), (T_OFF, 3.97)]); u = np.clip((t - T_OFF) / (T_LAND - T_OFF), 0, 1); air = (t > T_OFF) & (t < T_LAND)
    xa = np.where(t > T_OFF, 3.97 + 2.55 * u, xa); xa = np.where(t >= T_LAND, key(t, [(T_LAND, 6.52), (11.65, 6.62), (12.2, 6.95), (12.9, 7.65)]), xa)
    za = Z0 + key(t, [(0, .135), (2.3, .145), (3.2, .20), (4.0, .235), (8.0, .235), (8.5, .215), (9.25, .150), (9.5, .135), (T_OFF, .165)]); za = np.where(t > T_OFF, Z0 + .165 + (ZL + .15 - Z0 - .165) * u + 4 * .40 * u * (1 - u), za); za = np.where(t >= T_LAND, ZL + key(t, [(T_LAND, .15), (11.45, .105), (11.85, .24), (12.9, .235)]), za)
    xb = key(t, [(12.6, .75), (13.1, 1.25), (15.2, 4.05), (16.6, 6.15), (17.35, 6.95), (18.0, 6.98), (18.45, 7.08), (18.95, 7.08), (19.3, 6.98), (21.3, 6.99), (21.6, 6.96), (22.05, 7.00), (22.25, 7.15), (22.42, 7.13), (22.7, 6.92), (23.0, 6.62), (23.3, 5.75), (23.7, 4.05), (26.2, -7.4)])
    zb = key(t, [(12.6, .235), (16.8, .235), (17.45, .44), (18.0, .43), (18.45, .375), (18.95, .375), (19.3, .435), (21.3, .44), (21.6, .475), (22.0, .455), (22.25, .345), (22.42, .35), (22.7, .42), (23.0, .27), (23.4, .225), (26.2, .225)])
    x = np.where(A, xa, np.where(B, xb, -1.27)); z = np.where(A, za, np.where(B, zb, Z0 + .150)); head = np.where(B, np.pi * ss(22.50, 23.02, t), 0.)
    sp = np.abs(np.gradient(x, t)) if n > 2 else np.zeros(n); wk = np.where(air, 0, np.clip(sp / 1.0, 0, 1)); run = B & (t > 22.8); Ls = np.where(run, .98, .30); ph = 2 * np.pi * x / Ls
    y = np.where(run, .035 * np.sin(ph / 2), .006 * np.sin(ph) * wk); z = z + np.where(run, .034 * np.cos(ph) * ss(22.9, 23.4, t), .0045 * np.cos(2 * ph) * wk) + .0016 * np.sin(2 * np.pi * .42 * t); y = y + .0045 * bell(9.0, 9.55, t) * np.sin(2 * np.pi * 5.2 * t)          # the wiggle before a jump
    sniff = bell(1.35, 2.15, t) + bell(18.35, 19.05, t) + .6 * bell(26.4, 27.1, t); z = z + .0028 * sniff * np.sin(2 * np.pi * 5.5 * t)
    # ---- head
    yaw = np.where(A, key(t, [(0, 0), (1.2, 0), (1.75, 13), (2.35, -9), (3.1, 0), (4.5, 9), (5.0, 9), (5.75, -20), (6.2, -18), (6.9, 3), (7.8, 0), (8.35, -40), (8.95, -33), (9.3, 0), (11.3, 0), (12.1, 11), (12.7, 7)]), np.where(B, key(t, [(12.6, 9), (13.0, 9), (13.7, -15), (14.1, -13), (14.8, 17), (15.2, 15), (15.9, -4), (17.3, 0), (18.3, 4), (19.2, 1), (19.8, -5), (20.6, 5), (21.2, 1), (21.42, -3), (22.0, 1), (22.50, 0), (23.02, 180), (24.0, 177), (25.0, 183), (26.2, 180)]), key(t, [(26, 5), (27.0, 3), (27.6, -7), (30, -8)])))
    pit = np.where(A, key(t, [(0, 1), (1.3, 2), (2.2, -4), (2.9, -27), (3.7, -29), (4.5, -13), (5.0, -13), (5.75, -25), (6.2, -25), (6.9, -34), (7.7, -30), (8.35, -50), (8.95, -45), (9.3, -14), (9.6, -8), (10.15, -30), (10.8, -31), (11.25, -38), (11.5, -40), (12.05, -10), (12.7, -3)]), np.where(B, key(t, [(12.6, 1), (13.7, 3), (14.8, 0), (15.7, -31), (16.5, -27), (17.1, -15), (17.6, -34), (18.4, -41), (19.0, -38), (19.6, -39), (21.12, -37), (21.42, 3), (21.95, 2), (22.22, -40), (22.42, -34), (22.65, -8), (23.0, -14), (23.6, -21), (24.8, -15), (26.2, -12)]), key(t, [(26, -27), (27.0, -25), (27.6, 1), (30, 2)])))
    rol = key(t, [(0, 0), (5.0, 1), (5.75, 4), (6.9, -1), (8.35, 7), (8.95, 5), (9.3, 0), (10.4, -4), (11.3, 0), (19.0, 0), (19.7, 6), (20.5, -7), (21.2, 0), (22.5, 0), (22.75, 13), (23.1, 0), (27, 3), (28, 0)])
    yaw = yaw + .8 * noise(t, 1, .35) + 1.2 * wk * np.sin(ph) * ~run; pit = pit + .7 * noise(t, 2, .4) + .8 * wk * np.cos(2 * ph) * ~run + run * 2.6 * np.sin(ph) - 5 * (np.exp(-((t - 11.42) / .07) ** 2)); rol = rol + .5 * noise(t, 3, .3) + run * 2.2 * np.sin(ph / 2)
    yw, pt, rl = D(yaw), D(pit), D(rol); f = np.stack([np.cos(pt) * np.cos(yw), np.cos(pt) * np.sin(yw), np.sin(pt)], 1); r = np.stack([np.sin(yw), -np.cos(yw), 0 * yw], 1); up = np.cross(r, f); r2 = r * np.cos(rl)[:, None] + up * np.sin(rl)[:, None]; up = np.cross(r2, f)
    eye = np.stack([x, y, z], 1) + np.where(B, 1., 0.)[:, None] * AL; cam = np.stack([r2, up, -f], -1); o.update(t=t, eye=eye, cam=cam, speed=sp, sniff=sniff)
    # ---- body
    bp = np.where(air, D(18) * (1 - 2 * u), 0) + D(-28) * bell(17.3, 23.0, t) ** .3 * (B & (t > 17.2) & (t < 22.8)); body = Rz(head) @ Ry(-bp * np.where(air, 1, -1)); o['body'] = body; o['bodyR'] = Rz(head)
    # ---- paws
    H = Rz(head); hs = np.where(head > np.pi / 2, -1., 1.); base = np.where(B, 0., np.where(A, np.where(t < 10.5, Z0, ZL), Z0)); towel = .034 * ss(-.80, -.88, x + .10) * (A | C); W, Rp, st = {}, {}, {}
    for sd in (1, -1):
        off = .25 if sd > 0 else .75; sx, h, tp, k = gait(x * hs, .30, .58, off, .150, .040); s2, h2, t2, k2 = gait(x * hs, .98, .30, .10 if sd > 0 else .24, .16, .085); sx, h, tp, k = (np.where(run, b, a) for a, b in ((sx, s2), (h, h2), (tp, t2), (k, k2)))
        tw = .034 * ss(-.80, -.86, sx) * A; w = np.stack([sx * hs, sd * hs * .033, base + .017 + h + tw], 1)
        ey = np.stack([x, 0 * x, z], 1)
        # leap: tuck, reach, plant
        tuck = ey + [.115, .040 * sd, -.115]; reach = ey + np.array([.215, .043 * sd, -.115]); a = lerp(tuck, reach, ss(.35, .72, u)); pl = np.array([6.52 + (.165 if sd > 0 else .135), .036 * sd, ZL + .017]); a = lerp(a, np.broadcast_to(pl, a.shape), ss(10.98, T_LAND, t))
        wj = ss(T_OFF - .04, T_OFF + .30, t) * (1 - ss(11.62 + .1 * (sd > 0), 11.86 + .1 * (sd > 0), t)); w = np.where(A[:, None], lerp(w, a, wj), w); w[:, 2] += np.where(A, .02 * bell(11.62 + .1 * (sd > 0), 11.86 + .1 * (sd > 0), t), 0); tp = np.where(A, tp * (1 - wj) + D(30) * bell(.05, .60, u) - D(12) * bell(.55, 1.0, u), tp)
        # on the crate: stand up on it, pat the fish
        c = np.tile(np.array([FISH[0] - .205, .070 * sd, FISH[2] + .005]), (n, 1)); q = np.zeros(n)
        if sd < 0:
            for t0, dx, dy in ((19.42, .150, .012), (19.98, .162, .020), (20.50, .160, .026)):
                r0, r1, r3 = ss(t0, t0 + .20, t), ss(t0 + .20, t0 + .27, t), ss(t0 + .36, t0 + .54, t); g = r0 * (1 - r3); c += g[:, None] * [dx, dy + .010, .0]; c[:, 2] += .072 * r0 * (1 - r1) + .026 * r1 * (1 - r3) + .035 * bell(t0 + .36, t0 + .54, t); q += D(-14) * r0 * (1 - r1) + D(20) * r1 * (1 - r3)
        t0 = 17.12 + (.10 if sd > 0 else 0); wc = ss(t0, t0 + .28, t) * (1 - ss(22.52, 22.80, t)); w = np.where(B[:, None], lerp(w, c, wc), w); w[:, 2] += np.where(B, .06 * bell(t0, t0 + .28, t) + .03 * bell(22.52, 22.80, t), 0); tp = np.where(B, tp * (1 - wc) + q, tp)
        w = np.where(C[:, None], np.array([-1.105 + (.010 if sd > 0 else 0), .062 * sd, Z0 + .062]) + .0015 * np.sin(2 * np.pi * .42 * t)[:, None] * np.array([0, 0, 1.]), w); tp = np.where(C, D(4.), tp)
        W[sd] = w + np.where(B, 1., 0.)[:, None] * AL; Rp[sd] = H @ Ry(tp) @ Rz(np.full(n, D(4.) * sd)); st[sd] = k
    o['W'], o['Rp'] = W, Rp; o['S'] = {sd: eye + ap(H, np.array([-.030, .043 * sd, -.088])) for sd in (1, -1)}; o['pole'] = {sd: ap(H, np.array([-.65, .22 * sd, -.60])) for sd in (1, -1)}; o['step'] = st
    # ---- fish: crate, pats, mouth, towel
    pa = [ss(t0 + .24, t0 + .36, t) for t0 in (19.42, 19.98, 20.50)]; fl = AL + FISH + np.stack([.012 * pa[0] + .018 * pa[1] - .010 * pa[2], .010 * pa[0] - .016 * pa[1] + .012 * pa[2], .002 + 0 * t], 1); fy = 1.95 + .22 * pa[0] - .42 * pa[1] + .30 * pa[2]; lie = Rz(fy) @ Rx(np.full(n, D(-68.)))
    mo = eye + ap(cam, np.array([.004, -.050, -.082])); Mm = cam @ Rx(np.full(n, D(-20.))) @ Rz(.10 + .05 * np.sin(ph) * run); wm = ss(22.24, 22.36, t); fl = lerp(fl, mo, wm); R = np.where((wm > .5)[:, None, None], Mm, lie)
    fl = np.where(C[:, None], np.array([-1.035, .002, Z0 + .064]), fl); Rh = Rz(np.full(n, 1.75)) @ Rx(np.full(n, D(-62.))); o['fish'] = fl; o['fishR'] = np.where(C[:, None, None], Rh, R); o['fish_on'] = t > CUT1
    # ---- car: comes down the cross street and turns into the alley's mouth
    ct = ss(20.55, 22.0, t); q = np.clip(ct * 1.55, 0, 1); a = ss(.45, 1.0, ct); cx = 21.4 - 1.8 * a - .8 * ss(22.0, 25.5, t); cy = 13 * (1 - q) + 0 * a; o['car'] = AL + np.stack([cx, cy, 0 * t], 1); o['carR'] = Rz(-np.pi / 2 - np.pi / 2 * a); o['beam'] = ss(20.55, 20.8, t)
    # ---- optics
    o['focus'] = np.where(A, key(t, [(0, .30), (.9, .35), (1.6, 6), (2.5, 6), (3.0, .30), (3.8, .42), (4.5, 12), (6.2, 8), (6.9, .6), (7.7, .7), (8.4, 9), (8.95, 9), (9.3, 2.4), (9.9, 2.0), (10.8, .8), (11.4, .32), (12.0, 7), (12.8, 12)]), np.where(B, key(t, [(12.6, 2.2), (15.2, 1.8), (15.8, .7), (16.6, .9), (17.4, .40), (18.45, .24), (18.95, .24), (19.3, .33), (21.1, .33), (21.42, 11), (21.95, 11), (22.2, .25), (22.6, .8), (23.2, 1.4), (26.2, 1.6)]), key(t, [(26, .26), (27.0, .26), (27.6, 9), (30, 9)])))
    o['fstop'] = np.where(A, key(t, [(0, 4.), (3, 5.6), (9, 5.6), (11, 6.5), (12, 5.6)]), np.where(B, key(t, [(12.6, 5.6), (17, 5.6), (18, 7.), (21, 7.), (21.5, 5.), (23, 5.6)]), 5.))
    o['ev'] = np.where(A, key(t, [(0, 1.45), (2.6, 1.3), (3.6, 1.15), (12, 1.15)]), np.where(B, key(t, [(12.6, 1.75), (17.2, 1.65), (18, .80), (21.35, .80), (21.75, .05), (22.4, .35), (23.1, 1.45), (24.6, 1.55), (26, 1.1)]), key(t, [(26, 1.7), (27.0, 1.6), (27.7, 1.15), (30, 1.15)])))
    o['lid'] = key(t, [(0, 1), (.25, 1), (.75, .55), (.95, .70), (1.35, 0), (2.18, 0), (2.27, .9), (2.40, 0), (6.44, 0), (6.53, .95), (6.67, 0), (12.62, 0), (12.72, 1), (12.79, 1), (12.95, 0), (17.72, 0), (17.80, .95), (17.93, 0), (21.70, 0), (21.80, .35), (21.95, 0), (25.88, 0), (25.99, 1), (26.06, 1), (26.32, 0), (27.15, 0), (27.50, 1), (27.62, 1), (28.1, .12), (28.55, .20), (29.25, 1), (30, 1)])
    o['A'], o['B'], o['C'] = A, B, C; return o

def steps():
    """Times at which a paw comes down, with loudness, for the sound."""
    t = np.arange(0, 30, 1 / 600); T = track(t); out = []
    for sd in (1, -1):
        k = T['step'][sd]; i = np.nonzero(np.diff(k) != 0)[0] + 1
        for j in i:
            q = t[j]
            if T_OFF < q < 11.75 or 17.1 < q < 22.85 or q > CUT2 or abs(q - CUT1) < .06 or q < 2.4: continue
            out.append((float(q), float(np.clip(.35 + .20 * T['speed'][j], 0, 1.)), sd))
    return sorted(out)

if __name__ == '__main__':
    T = track(np.arange(NF) / FPS); print('steps', len(steps()))
    for s in (1, -1): d = np.linalg.norm(T['W'][s] - T['S'][s], axis=1); print(s, 'reach max %.3f at %.2fs' % (d.max(), T['t'][d.argmax()]), 'share over 0.30: %.3f' % (d > .30).mean())
    v = np.linalg.norm(np.diff(T['eye'], axis=0), axis=1) * FPS; v[[int(CUT1 * FPS) + q for q in (-1, 0, 1)] + [int(CUT2 * FPS) + q for q in (-1, 0, 1)]] = 0; print('eye speed max %.2f m/s at %.2fs' % (v.max(), T['t'][v.argmax()]))
