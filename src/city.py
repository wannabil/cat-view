"""Two sets, one city. ROOF: a parapet above a wet street, x ahead, the drop to the right (-y). ALLEY: ground level, placed 300 m to the left, seen on its own.
Blue hour after rain. Everything is generated and seeded."""
from lib import *
Z0 = 12.0                      # top of the parapet above the street
GAP0, GAP1, ZL = 4.40, 6.05, 11.70        # the leap: takeoff edge, landing edge, height of the landing ledge
AL = np.array([0., 300., 0.])  # origin of the alley
FISH = np.array([7.30, 0., .262])         # in alley coordinates, lying on its crate
BOX = np.array([-1.10, 0., Z0])           # cardboard box: centre of its floor, open towards +x


# ------------------------------------------------------------------ materials
def materials():
    M = {}
    def new(k):
        m, t = material(k); M[k] = m; return t
    t = new('plaster'); p = t.ob(); n = t.noise(p, 1.3, 6, .65); f = t.noise(p, 38, 4, .6); z = t.xyz(p)[2]
    streak = t.noise(t.v('MULTIPLY', p, (5, 5, .35)), 1.6, 5, .6); c = t.mix(t.rng(n, .35, .7, 0, .55), t.col(), t.hsv(t.col(), .5, .7, .45)); c = t.mix(t.rng(streak, .52, .74, 0, .65), c, (.035, .036, .034))
    t.out(t.pbr(c, t.rng(n, .3, .7, .45, .8), t.bump(f, .002, .5, t.bump(n, .01, .4))))
    t = new('concrete'); p = t.ob(); n = t.noise(p, 3.1, 7, .68); f = t.noise(p, 90, 5, .7); wet = t.rng(t.noise(p, 2.2, 3, .5, .4), .44, .58, smooth=True)
    c = t.mix(n, (.115, .112, .105), (.27, .262, .245)); c = t.mix(t.rng(f, .55, .75, 0, .5), c, (.05, .05, .047)); c = t.hsv(c, .5, 1.1, t.rng(wet, 0, 1, 1, .42))
    t.out(t.pbr(c, t.rng(wet, 0, 1, .74, .07), t.bump(f, .0016, t.rng(wet, 0, 1, .75, .04), t.bump(n, .004, t.rng(wet, 0, 1, .35, .03)))))
    t = new('wet'); p = t.ob(); n = t.noise(p, .55, 2, .45, .3); f = t.voro(p, 260); g = t.noise(p, 60, 4, .7); pud = t.rng(n, .49, .60, smooth=True)          # asphalt with standing water
    c = t.mix(g, (.018, .019, .021), (.060, .060, .062)); c = t.hsv(c, .5, 1, t.rng(pud, 0, 1, 1, .35)); rip = t.noise(p, 14, 2, .4)
    b = t.bump(f, .0018, t.rng(pud, 0, 1, .8, 0.)); b = t.bump(rip, .003, t.rng(pud, 0, 1, 0, .06), b); t.out(t.pbr(c, t.rng(pud, 0, 1, .34, .015), b, .6))
    t = new('metal'); p = t.ob(); n = t.noise(p, 9, 6, .7); r = t.rng(n, .55, .68, smooth=True); t.out(t.pbr(t.mix(r, t.col(), (.10, .035, .012)), t.rng(r, 0, 1, .36, .85), t.bump(n, .001, .5), Metallic=t.rng(r, 0, 1, .55, 0.)))
    t = new('paint'); p = t.ob(); n = t.noise(p, 14, 5, .65); t.out(t.pbr(t.mix(t.rng(n, .58, .70), t.col(), t.hsv(t.col(), .5, .5, .3)), t.rng(n, .3, .7, .25, .55), t.bump(n, .0008, .4)))
    t = new('plastic'); t.out(t.pbr(t.col(), .32, spec=.5))
    t = new('wood'); p = t.ob(); n = t.noise(t.v('MULTIPLY', p, (3, 40, 40)), 1.6, 6, .6, .6); t.out(t.pbr(t.mix(n, t.hsv(t.col(), .5, 1, .45), t.col()), .62, t.bump(n, .0015, .6)))
    t = new('card'); p = t.ob(); n = t.noise(p, 30, 5, .7); w = t.n('ShaderNodeTexWave', {'Vector': p, 'Scale': 38.}, bands_direction='Y').outputs[0]; t.out(t.pbr(t.mix(n, (.25, .145, .070), (.42, .265, .140)), .82, t.bump(w, .0006, .35, t.bump(n, .0006, .4)), spec=.2))
    t = new('cloth'); p = t.ob(); w = t.noise(p, 420, 3, .7); n = t.noise(p, 12, 3, .5); t.out(t.pbr(t.mix(w, t.hsv(t.col(), .5, 1, .45), t.col()), .9, t.bump(w, .0015, .9, t.bump(n, .012, .8)), spec=.1, Sheen_Weight=.4))
    t = new('leaf'); p = t.ob(); d = t.n('ShaderNodeBsdfDiffuse', {0: t.col()}); g = t.n('ShaderNodeBsdfGlossy', {0: (.6, .7, .8), 'Roughness': .25}); tr = t.n('ShaderNodeBsdfTranslucent', {0: t.hsv(t.col(), .48, 1.1, 1.4)}); a = t.n('ShaderNodeMixShader', {0: .4, 1: d, 2: tr}); t.out(t.n('ShaderNodeMixShader', {0: .08, 1: a, 2: g}))
    t = new('tile'); p = t.ob(); n = t.noise(p, 2.2, 6, .65); q = t.voro(p, 5.5, out=1); t.out(t.pbr(t.mix(t.rng(n, .4, .72), t.mix(.25, t.col(), q, 'MULTIPLY'), (.035, .035, .030)), t.rng(n, .3, .7, .28, .62), t.bump(n, .006, .5)))
    t = new('win'); p = t.ob(); c = t.c(); e = t.mix(t.rng(t.noise(p, 1.4, 2, .5), .35, .65), t.hsv(t.col(), .5, 1.05, .45), t.col()); lit = t.m('GREATER_THAN', c, .5); g = t.pbr((.012, .016, .022), .06, spec=.8)          # c > .5: a lit room behind the glass
    t.out(t.n('ShaderNodeAddShader', {0: g, 1: t.n('ShaderNodeEmission', {0: e, 1: t.m('MULTIPLY', lit, t.m('MULTIPLY', c, 1.35))})}))
    t = new('neon'); t.out(t.n('ShaderNodeEmission', {0: t.col(), 1: t.m('MULTIPLY', t.c(), 13.)}))
    t = new('panel'); t.out(t.n('ShaderNodeEmission', {0: t.col(), 1: t.m('MULTIPLY', t.c(), 4.)}))
    t = new('far'); ob = t.xyz(t.ob()); nr = t.xyz(t.n('ShaderNodeNewGeometry').outputs['Normal']); side = t.m('GREATER_THAN', t.m('ABSOLUTE', nr[0]), .6); u = t.m('ADD', t.m('MULTIPLY', ob[1], side), t.m('MULTIPLY', ob[0], t.m('SUBTRACT', 1., side)))          # distant towers: rooms from arithmetic
    cu, cz = t.m('DIVIDE', u, 3.4), t.m('DIVIDE', ob[2], 3.6); cell = t.vec(t.m('FLOOR', cu), t.m('FLOOR', cz), t.m('MULTIPLY', t.c(), 97.)); wn = t.white(cell); fl = t.white(t.vec(0., t.m('FLOOR', cz), t.m('MULTIPLY', t.c(), 57.)))[0]
    fu, fz = t.m('FRACT', cu), t.m('FRACT', cz); inn = t.m('MULTIPLY', t.m('MULTIPLY', t.m('GREATER_THAN', fu, .14), t.m('LESS_THAN', fu, .86)), t.m('MULTIPLY', t.m('GREATER_THAN', fz, .28), t.m('LESS_THAN', fz, .82)))
    on = t.m('GREATER_THAN', t.m('ADD', wn[0], t.m('MULTIPLY', fl, .35)), .86); ec = t.mix(t.xyz(wn[1])[0], (1, .46, .15), (.62, .80, 1)); up = t.m('LESS_THAN', t.m('ABSOLUTE', nr[2]), .5); s = t.m('MULTIPLY', t.m('MULTIPLY', t.m('MULTIPLY', inn, on), up), t.rng(t.xyz(wn[1])[1], 0, 1, .10, .95))
    b = t.pbr(t.mix(inn, t.col(), t.hsv(t.col(), .55, 1.2, .5)), t.rng(inn, 0, 1, .55, .12)); dist = t.n('ShaderNodeCameraData').outputs['View Distance']; hz = t.m('SUBTRACT', 1., t.m('EXPONENT', t.m('MULTIPLY', dist, -.00075)))
    t.out(t.n('ShaderNodeMixShader', {0: hz, 1: t.n('ShaderNodeAddShader', {0: b, 1: t.n('ShaderNodeEmission', {0: ec, 1: s})}), 2: t.n('ShaderNodeEmission', {0: (.105, .135, .235), 1: 1.})}))
    t = new('steel'); ob = t.xyz(t.ob()); band = t.m('GREATER_THAN', t.m('FRACT', t.m('DIVIDE', ob[2], 4.2)), .45); hz = t.m('SUBTRACT', 1., t.m('EXPONENT', t.m('MULTIPLY', t.n('ShaderNodeCameraData').outputs['View Distance'], -.00055)))          # floodlit landmark towers
    g = t.n('ShaderNodeEmission', {0: t.col(), 1: t.m('MULTIPLY', t.rng(band, 0, 1, .16, .80), t.rng(t.n('ShaderNodeLayerWeight', {0: .5}).outputs['Facing'], 0, 1, 1.15, .35))}); t.out(t.n('ShaderNodeMixShader', {0: hz, 1: t.n('ShaderNodeAddShader', {0: t.pbr((.3, .32, .36), .3, Metallic=.6), 1: g}), 2: t.n('ShaderNodeEmission', {0: (.105, .135, .235), 1: 1.})}))
    t = new('fish'); p = t.xyz(t.ob()); sc_ = t.voro(t.ob(), 430, rand=.3); body = t.rng(p[0], .046, .040); up = t.rng(p[2], -.009, .003, smooth=True); c = t.mix(up, (.62, .62, .59), (.045, .135, .185)); wav = t.m('SINE', t.m('ADD', t.m('MULTIPLY', p[0], 620.), t.m('MULTIPLY', t.noise(t.ob(), 95, 2, .5), 9.))); c = t.mix(t.m('MULTIPLY', t.m('MULTIPLY', t.rng(wav, .1, .6, smooth=True), up), t.m('MULTIPLY', body, .9)), c, (.008, .018, .026))
    gill = t.m('ABSOLUTE', t.m('SUBTRACT', t.m('ADD', p[0], t.m('MULTIPLY', t.m('MULTIPLY', p[2], p[2]), 28.)), .0435)); c = t.mix(t.rng(gill, .0013, .0004), c, (.05, .02, .02)); c = t.mix(t.rng(p[0], .066, .075), c, (.10, .11, .12)); t.out(t.pbr(c, .20, t.bump(sc_, .00025, t.m('MULTIPLY', body, .6)), .8, Metallic=.12, Coat_Weight=.35, Coat_Roughness=.12))
    t = new('dark'); t.out(t.pbr((.008, .008, .010), .12, spec=.8))
    for m in ('win', 'far', 'steel', 'panel'): M[m].cycles.emission_sampling = 'NONE'
    return M


# ------------------------------------------------------------------ light
def sky():
    sc = bpy.context.scene; w = bpy.data.worlds.new('dusk'); sc.world = w
    if not w.node_tree: w.use_nodes = True
    t = Graph(w.node_tree); d = t.xyz(t.n('ShaderNodeTexCoord').outputs['Generated']); z = t.m('MAXIMUM', d[2], 0.); g = t.mix(t.m('POWER', z, .45), (.155, .165, .270), (.018, .040, .130)); glow = t.m('MULTIPLY', t.m('POWER', t.m('SUBTRACT', 1., z), 9.), t.rng(d[0], -.5, 1., .1, 1.)); g = t.mix(glow, g, (.62, .27, .16))
    zz = t.m('MAXIMUM', d[2], .05); q = t.vec(t.m('DIVIDE', d[0], zz), t.m('DIVIDE', d[1], zz), 1.7); cl = t.rng(t.noise(q, .55, 7, .6, .6), .46, .74, 0, .75, smooth=True); g = t.mix(cl, g, t.mix(glow, (.075, .082, .135), (.70, .30, .21)))
    t.n('ShaderNodeOutputWorld', {0: t.n('ShaderNodeBackground', {0: g, 1: 1.})}); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 256

def lamp(kind, loc, energy, col, coll, to=None, size=.1, spot=60, blend=.5, name='lamp'):
    L = bpy.data.lights.new(name, kind); L.energy = energy; L.color = col
    if kind == 'AREA': L.size = size
    elif kind == 'SUN': L.angle = size
    else: L.shadow_soft_size = size
    if kind == 'SPOT': L.spot_size = D(spot); L.spot_blend = blend
    o = obj(L, name, coll); o.location = loc; o.rotation_mode = 'QUATERNION'
    if to is not None: o.rotation_quaternion = (Vector(loc) - Vector(to)).to_track_quat('Z', 'Y')
    o.visible_camera = False; return o


# ------------------------------------------------------------------ props
WARM, COOL = (1., .56, .24), (.62, .80, 1.)
def aircon(b, p, a):
    with b.push(p, a):
        b.add('plastic', box((0, .16, 0), (.78, .30, .54), .02), (.50, .50, .46)); b.add('dark', lathe([(0, 0), (.21, 0), (.21, .012), (0, .012)], 28, rx(D(90)), (-.12, .322, 0)))
        for r in (.07, .12, .17, .21): a_ = np.linspace(0, 2 * np.pi, 30); b.add('plastic', tube(np.stack([-.12 + r * np.cos(a_), .325 + 0 * a_, r * np.sin(a_)], 1), .004, 5), (.36, .36, .34))
        for s in (-1, 1): b.add('metal', box((.30 * s, .16, -.29), (.04, .36, .04)), (.2, .2, .2))
        b.add('plastic', tube([(.36, .05, -.15), (.44, .04, -.3), (.44, .03, -1.2)], .016, 8), (.42, .42, .40))

def pot(b, p, s, g, col=(.36, .13, .06), n=26):
    with b.push(p, sc=s):
        b.add('plastic', lathe([(0, .01), (.085, .01), (.115, .20), (.128, .20), (.128, .225), (.105, .225), (.10, .18), (0, .18)], 24), col, True); V, F, k = [], [], 0
        for i in range(n):
            a, L, w = g.uniform(0, 6.28), g.uniform(.20, .42), g.uniform(.016, .034); q = np.linspace(0, 1, 7); d = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-d[1], d[0], 0]); e = g.uniform(.4, 1.2)
            c = np.outer(q * L * .75, d) + np.outer(L * (e * q - .75 * q ** 2), [0, 0, 1]) + [0, 0, .18]; wd = (w * np.sin(np.pi * np.clip(q * .93 + .05, 0, 1)))[:, None] * sd; v, f = grid(np.stack([c - wd, c - [0, 0, .003], c + wd], 1)); V.append(v); F.append(f + k); k += len(v)
        b.add('leaf', (np.concatenate(V), np.concatenate(F)), (.035, .105, .028), True)

def lantern(b, p, r=.13, col=(1., .10, .035)):
    q = np.linspace(-1, 1, 13); b.add('neon', lathe(np.stack([r * np.sqrt(np.maximum(1 - (q * .93) ** 2, 0.02)), q * r * .82], 1), 20, t=p), col, True, .10); b.add('metal', cyl(np.add(p, (0, 0, r * .75)), np.add(p, (0, 0, r * .95)), r * .4, 14), (.5, .33, .08)); b.add('plastic', cyl(np.add(p, (0, 0, -r * .8)), np.add(p, (0, 0, -r * 1.6)), .012, 8), (.6, .05, .02))

def glyph(b, p, a, w, h, col, g, k=5):
    """A sign in no real script: a few neon strokes in a frame."""
    with b.push(p, a):
        b.add('paint', box((0, .02, 0), (w, .05, h), .008), (.02, .022, .028))
        for i in range(k):
            z = h * (.40 - .80 * (i + .5) / k); c = h / k * .36; x = w * .30
            for _ in range(3):
                u = g.integers(0, 4); s = [[(-x, z + c), (x, z + c)], [(-x, z - c), (x, z - c), (x, z + c * .2)], [(0, z + c), (0, z - c)], [(-x, z), (0, z + c * .3), (x, z)]][u]; b.add('neon', tube([(q[0], .062, q[1]) for q in s], .0075, 6), col, True, .5)
        for s in (-1, 1): b.add('neon', cyl((s * w * .46, .058, -h * .47), (s * w * .46, .058, h * .47), .005, 6), tuple(np.array(col)[[2, 0, 1]]), True, .28)

def shophouse(b, x0, w, y, face, h, g, depth=11., detail=True):
    """A two- or three-storey shophouse; its front stands at y and looks towards face (+1 / -1)."""
    col = np.array([(.52, .40, .22), (.20, .38, .40), (.50, .24, .20), (.46, .46, .42), (.30, .40, .26), (.52, .33, .30), (.24, .30, .44)][g.integers(7)]); fl = max(2, round((h - .8) / 3.3)); H = fl * 3.3 + .8; R = np.eye(3) if face > 0 else rz(np.pi)
    with b.push((x0 + w / 2, y, 0), R=R):
        b.add('plaster', box((0, -depth / 2 - 1.8, H / 2), (w, depth, H), .02), col); b.add('plaster', box((0, -.95, (H + 3.3) / 2), (w, 1.9, H - 3.3), .02), col)          # five-foot way under the upper floors
        for s in (-1, 1): b.add('plaster', box((s * (w / 2 - .17), -.18, 1.7), (.34, .34, 3.4), .02), col * .85)
        b.add('plaster', box((0, .06, 3.42), (w, .16, .22), .02), col * 1.2); b.add('plaster', box((0, .08, H - .1), (w + .04, .22, .28), .03), col * 1.2); b.add('plaster', box((0, -.02, H + .35), (w, .16, .7), .03), col)
        for s in (-1, 1):                                                                                                    # pitched roof
            P = np.array([[(-w / 2, -5.6, H + 1.9), (w / 2, -5.6, H + 1.9)], [(-w / 2, -5.6 + s * 5.4, H - .1), (w / 2, -5.6 + s * 5.4, H - .1)]], float); v, f = grid(P if s < 0 else P[:, ::-1]); b.add('tile', (v, f), (.30, .10, .055))
        shop = g.random() < .75; cs = np.array(WARM if g.random() < .6 else (.80, .92, 1.)); b.add('win', box((0, -1.78, 1.55), (w - .7, .06, 2.7)), cs, c=float(g.uniform(.75, 1)) if shop else .1); b.add('panel', box((0, .16, 2.98), (w - .3, .14, .62), .02), [(.9, .12, .06), (.95, .62, .10), (.10, .55, .80), (.12, .7, .32), (.95, .93, .85)][g.integers(5)], c=float(g.uniform(.12, .42)))
        for k in range(1, fl):
            for i in range(3):
                cx = (i - 1) * w * .30; z = k * 3.3 + 1.75; lit = g.random() < .42; b.add('win', box((cx, .006, z), (w * .19, .03, 1.45)), WARM if g.random() < .7 else COOL, c=float(g.uniform(.55, 1)) if lit else float(g.uniform(0, .45)))
                b.add('plaster', box((cx, .05, z - .80), (w * .24, .18, .08), .01), col * 1.25); b.add('plaster', box((cx, .04, z + .80), (w * .24, .14, .10), .01), col * 1.25)
                if detail:
                    for s in (-1, 1): b.add('paint', box((cx + s * w * .125, .05, z), (w * .055, .04, 1.45), .006), (.05, .16, .13))
                    for q in (-.36, 0, .36): b.add('paint', box((cx, .028, z + q), (w * .19, .02, .03)), (.30, .30, .27))
            if detail and g.random() < .6: aircon(b, ((g.integers(2) - .5) * w * .30, .02, k * 3.3 + .55), 0)

def car(b, p, a, col):
    with b.push(p, a):
        st = [(-2.05, .62, .55), (-1.95, .92, .74), (-1.35, 1.02, .80), (-.85, 1.42, .66), (.35, 1.46, .66), (1.05, 1.02, .78), (1.85, .88, .76), (2.08, .60, .60)]; R = []
        for x, h, w in st: R.append([(x, -w, .28), (x, -w * 1.06, .58), (x, -w * .98, min(h, .92)), (x, -w * .74, h), (x, w * .74, h), (x, w * .98, min(h, .92)), (x, w * 1.06, .58), (x, w, .28)])
        v, f = grid(np.array(R, float), wrap_v=True); b.add('paint', (v, f), col, True)
        for x, y in ((-1.25, .76), (-1.25, -.76), (1.3, .76), (1.3, -.76)): b.add('dark', cyl((x, y - .1, .31), (x, y + .1, .31), .31, 20))
        for s in (-1, 1): b.add('neon', box((2.06, .52 * s, .66), (.05, .30, .12)), (1., .90, .72), c=.9); b.add('neon', box((-2.04, .55 * s, .74), (.05, .26, .11)), (1., .03, .02), c=.35)


# ------------------------------------------------------------------ ROOF
def roof(M, coll):
    g = np.random.default_rng(3); b = Bag(3); hero = Bag(4)
    hero.add('concrete', box((1.55, 0, Z0 - .5), (5.70, .30, 1.0), .012)); hero.add('concrete', box((-1.15, .25, Z0 - .5), (1.10, 1.10, 1.0), .015))          # parapet, and the plinth where the box stands
    b.add('concrete', box((-1.8, 5.2, Z0 - 1.2), (12.4, 10.2, .5), .01)); b.add('plaster', box((-1.8, 5., (Z0 - 1.45) / 2), (12.4, 10., Z0 - 1.45), .02), (.46, .36, .22))
    hero.add('concrete', box((GAP1 + 4.5, 0, ZL - .2), (9., .46, .4), .012)); b.add('plaster', box((GAP1 + 4.5, 5., (ZL - .4) / 2), (9., 10., ZL - .4), .02), (.18, .32, .34)); b.add('concrete', box((GAP1 + 4.55, 5.2, ZL - .45), (8.9, 9.7, .3), .01))
    for side_x, col in ((GAP0 - .01, (.46, .36, .22)), (GAP1 + .01, (.18, .32, .34))):                                       # the walls of the gap: windows, air-conditioners, pipes
        a = D(-90) if side_x < 5 else D(90)
        for k in range(3):
            for i in range(2):
                y = 1.6 + 3.1 * i; z = 2.1 + 3.2 * k; lit = (k + i + (side_x > 5)) % 2 == 0
                with b.push((side_x, y, z), a): b.add('win', box((0, .02, 0), (1.1, .04, 1.2)), WARM if i else COOL, c=.8 if lit else .2); b.add('plaster', box((0, .07, -.68), (1.4, .2, .09), .01), np.array(col) * 1.3)
                if lit: aircon(b, (side_x, y + 1.3, z - .2), a)
        for y in (.55, .72): b.add('plastic', cyl((side_x + (.07 if side_x < 5 else -.07), y, 0), (side_x + (.07 if side_x < 5 else -.07), y, 11.2), .05, 10), (.40, .40, .37))
    # on the roofs: tank, plants, aerials, washing
    with b.push((1.2, 3.1, Z0 - .95)):
        for x, y in ((-.6, -.6), (.6, -.6), (-.6, .6), (.6, .6)): b.add('metal', box((x, y, .5), (.07, .07, 1.)), (.16, .16, .17))
        b.add('metal', lathe([(0, 1.), (.72, 1.), (.75, 1.1), (.72, 1.2), (.75, 1.45), (.72, 1.55), (.75, 1.8), (.72, 1.95), (.35, 2.15), (0, 2.18)], 36), (.52, .55, .60), True)
    for x, y, s in ((.55, .55, 1.0), (1.15, .60, .8), (2.4, .55, 1.15), (3.3, .62, .9)): pot(b, (x, y, Z0 - .95), s * 1.9, g, n=34)
    for x, y, s in ((GAP1 + 1.9, .48, 1.), (GAP1 + 2.5, .55, 1.3), (GAP1 + 4.0, .5, 1.1)): pot(b, (x, y, ZL - .3), s * 1.3, g, (.10, .16, .26))
    for x, y in ((3.6, 4.6), (GAP1 + 3., 3.2)):
        b.add('metal', cyl((x, y, 11), (x, y, 14.6), .022, 8), (.3, .3, .3)); b.add('metal', cyl((x - .8, y, 14.3), (x + .8, y, 14.3), .012, 6), (.35, .35, .35))
        for k in range(7): b.add('metal', cyl((x - .7 + .23 * k, y - .30 + .02 * k, 14.3), (x - .7 + .23 * k, y + .30 - .02 * k, 14.3), .008, 5), (.35, .35, .35))
    P = catenary((GAP1 + .6, 1.4, 13.6), (GAP1 + 6.5, 1.8, 13.7), .16); b.add('plastic', tube(P, .004, 5), (.5, .5, .5))
    for k in range(8):
        c = P[1 + (k * 14) // 8]; w, h = g.uniform(.32, .62), g.uniform(.45, .85); q = np.linspace(-.5, .5, 9); zz = np.linspace(0, 1, 8); X, Zq = np.meshgrid(q, zz, indexing='ij'); v, f = grid(np.stack([c[0] + X * w, c[1] + .05 * np.sin(X * 9 + k) * Zq, c[2] - Zq * h], -1)); b.add('cloth', (v, f), [(.7, .7, .66), (.55, .08, .07), (.10, .22, .46), (.72, .50, .12), (.20, .42, .32)][k % 5], True)
    for i, (h0, h1, y) in enumerate(((13.5, 14.3, -1.2), (13.2, 14.0, -1.6), (14.4, 13.2, -2.0))): b.add('plastic', tube(catenary((-14, y - 1, h0), (40, y - 2.6, h1), 1.1, 30), .012, 6), (.02, .02, .02))
    for k in range(17): u = k / 16; p = catenary((-1.6, .92, 13.3), (4.2, 1.0, 13.3), .22, 17)[k]; b.add('neon', ellipsoid(p - [0, 0, .035], (.018, .018, .026), 10, 8), (1., .58, .22), True, 1.2)          # fairy lights along the first roof
    b.add('plastic', tube(catenary((-1.6, .92, 13.3), (4.2, 1.0, 13.3), .22, 17), .004, 5), (.02, .02, .02))
    for x in (-1.6, 4.2): b.add('metal', cyl((x, .94, 11), (x, .94, 13.35), .018, 8), (.25, .25, .25))
    # street to the right, its far side, and the town ahead
    b.add('wet', box((60, -6.5, -.05), (220, 13., .1), .001)); b.add('concrete', box((60, -.9, .06), (220, 1.8, .14), .01)); b.add('concrete', box((60, -12.4, .06), (220, 1.6, .14), .01))
    for k in range(30): b.add('panel', box((-20 + 5 * k, -6.6, .004), (2.2, .13, .006), .001), (.75, .75, .70), c=.05)
    b.add('wet', box((5.22, 20, -.02), (1.7, 40, .1), .001)); x = -16.
    while x < 110: w = g.uniform(5.2, 7.2); shophouse(b, x, w, -13.2, 1, g.choice([7.4, 10.6, 10.6]), g, detail=x < 40); x += w + .02
    x = GAP1 + 9.1
    while x < 110: w = g.uniform(5.2, 7.2); shophouse(b, x, w, 0.05, -1, g.choice([7.4, 7.4, 10.6]), g, detail=x < 40); x += w + .02
    for k, x in enumerate(range(-10, 100, 14)): b.add('metal', tube([(x, -1.5, 0), (x, -1.5, 7.2), (x, -2.2, 7.9), (x, -3.4, 8.0)], .06, 8), (.18, .19, .20)); b.add('neon', box((x, -3.5, 7.95), (.22, .6, .06)), (1., .60, .26), c=1.2)
    for x, y, a, c in ((3, -9.8, np.pi, (.40, .03, .03)), (12, -9.9, np.pi, (.5, .5, .52)), (22, -3.4, 0, (.04, .10, .30)), (33, -9.8, np.pi, (.55, .42, .05)), (45, -3.3, 0, (.5, .5, .5)), (60, -9.8, np.pi, (.1, .1, .1)), (-6, -3.4, 0, (.45, .45, .47))): car(b, (x, y, 0), a, c)
    for x, col in ((8.9, (1., .10, .30)), (17, (.10, .85, 1.)), (27, (1., .45, .06)), (39, (.35, 1., .45))): glyph(b, (x, -12.95, 6.2), 0, .95, 3.4, col, g)
    for i in range(520):                                                                                                     # the city, a field of towers
        a, r = g.uniform(-1.9, 1.9), 95 + 1500 * g.random() ** 1.3; cx, cy = r * math.cos(a), r * math.sin(a)
        if -22 < cy < 12 and cx < 125: continue
        h = g.gamma(2.2, 13) * (1 + 1.6 * math.exp(-((a - .06) / .33) ** 2) * min(1, r / 500)) + 9; w, d = g.uniform(12, 30), g.uniform(12, 30)
        if r < 260: h = min(h, 26)
        cc = np.array([.055, .065, .085]) * g.uniform(.6, 1.8); b.add('far', box((cx, cy, h / 2), (w, d, h), .3), cc)
        if g.random() < .4: b.add('far', box((cx, cy, h + 2), (w * .5, d * .5, 5), .3), cc)
        if h > 75: b.add('neon', box((cx, cy, h + 6), (.8, .8, .8)), (1., .03, .02), c=.35)
    twins(b, 760, 40); spire(b, 1020, -165); tower(b, 640, 178); return hero.build('hero', M, coll), b.build('roof', M, coll)

def twins(b, x, y):
    """Stylised pair of stepped steel towers with a bridge."""
    for s in (-1, 1):
        k = 24; a = np.linspace(0, 2 * np.pi, k, endpoint=False); rr = 1 + .10 * np.cos(8 * a); H = [(23, 0), (23, 200), (20.5, 202), (20.5, 255), (17, 257), (17, 295), (13, 297), (13, 325), (8.5, 327), (8.5, 345), (4, 352), (1.2, 372), (.5, 420), (0, 422)]
        P = np.array([[(x + r * rr[i] * math.cos(a[i]), y + s * 36 + r * rr[i] * math.sin(a[i]), z) for i in range(k)] for r, z in H]); v, f = grid(P, wrap_v=True); b.add('steel', (v, f[:, ::-1]), (.86, .92, 1.)); b.add('neon', box((x, y + s * 36, 424), (2, 2, 2)), (1, .06, .03), c=.6)
    b.add('steel', box((x, y, 172), (7, 54, 9)), (.9, .95, 1.)); b.add('steel', tube([(x, y - 22, 118), (x, y, 166), (x, y + 22, 118)], 1.6, 6), (.9, .95, 1.))

def spire(b, x, y):
    """A tall faceted glass needle."""
    H = [(38, 0), (34, 150), (30, 300), (24, 440), (15, 510), (3, 520), (1.6, 610), (0, 680)]; P = np.array([[(x + r * math.cos(a), y + r * math.sin(a), z) for a in np.arange(6) * np.pi / 3 + (z // 150) * .5] for r, z in H]); v, f = grid(P, wrap_v=True); b.add('far', (v, f[:, ::-1]), (.10, .13, .19)); b.add('steel', cyl((x, y, 520), (x, y, 676), 1.8, 8), (.85, .9, 1.)); b.add('neon', box((x, y, 682), (3, 3, 3)), (1, .06, .03), c=.6)

def tower(b, x, y):
    """Telecom tower with a round pod."""
    b.add('steel', lathe([(9, 0), (5.5, 60), (4.6, 250), (12, 268), (17, 282), (17, 292), (12, 302), (6, 314), (2, 320), (1.2, 400), (0, 402)], 24, t=(x, y, 40)), (.78, .38, .95))

def cardbox(b):
    """The cat's home: a parcel box on its side with a towel in it. Floor centre at the origin, open towards +x."""
    L, W, H, e = .56, .44, .38, .005; b.add('card', box((0, 0, e / 2), (L, W, e), .001)); b.add('card', box((0, 0, H), (L, W, e), .001)); b.add('card', box((-L / 2, 0, H / 2), (e, W, H), .001))
    for s in (-1, 1): b.add('card', box((0, s * W / 2, H / 2), (L, e, H), .001)); a = D(38) * s; b.add('card', box((L / 2 + .09 * math.cos(a), s * W / 2 + .09 * math.sin(a), H / 2), (.18, e, H), .001, rz(a)))
    b.add('card', box((L / 2 + .080, 0, H + .045), (.18, W, e), .001, ry(D(-30)))); b.add('card', box((L / 2 + .085, 0, .004), (.17, W * .96, e), .001))
    u, v_ = np.meshgrid(np.linspace(-1, 1, 70), np.linspace(-1, 1, 60), indexing='ij'); r = np.maximum(np.abs(u), np.abs(v_)); h = .024 + .020 * np.sin(u * 5 + 2 * np.sin(v_ * 3)) * np.cos(v_ * 4 + u) + .012 * np.sin(u * 11 + v_ * 7) + .045 * ss(.72, 1., r) - .03 * ss(.95, 1, r)
    b.add('cloth', grid(np.stack([u * .262 - .005, v_ * .205, np.maximum(h, .008)], -1)), (.12, .26, .40), True)

def fish(M, coll, name='fish'):
    """A small mackerel, 17 cm, lying along x with its head at +x."""
    b = Bag(9); n = 30; u = np.linspace(0, 1, n); x = (.5 - u) * .150; hz = .0205 * np.sin(np.pi * np.clip(u, 0, 1) ** .62) ** .85 * (1 - .35 * u) + .0032; wy = hz * .58; a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    P = np.stack([np.stack([np.full(20, x[i]), wy[i] * np.cos(a), hz[i] * np.sin(a)], 1) for i in range(n)]); v, f = grid(P, wrap_v=True); b.add('fish', (v, f), smooth=True)
    for s in (1, -1): q = np.linspace(0, 1, 7); c = np.stack([-.072 - q * .030, 0 * q, s * (.002 + q * .026)], 1); w = np.stack([.006 * (1 - q) + .004, 0 * q, 0 * q], 1); b.add('fish', grid(np.stack([c - w, c + [0, .0009, 0], c + w], 1)), smooth=True)
    for x0, z0, s in ((.012, .0195, 1), (-.030, .0135, 1), (-.010, -.0170, -1)): b.add('fish', (np.array([(x0 + .012, 0, z0 - .003 * s), (x0 - .014, 0, z0 - .004 * s), (x0 - .010, .0006, z0 + .013 * s), (x0 + .012, -.0006, z0 - .003 * s)]), np.array([(0, 1, 2), (2, 1, 0)])))
    for s in (1, -1): b.add('panel', ellipsoid((.057, s * .0092, .0030), (.0050, .0024, .0050), 16, 10), (.75, .70, .45), True, .06); b.add('dark', ellipsoid((.0572, s * .0108, .0030), (.0030, .0014, .0030), 14, 8), smooth=True)
    e = bpy.data.objects.new(name, None); coll.objects.link(e)
    for o in b.build(name, M, coll).values(): o.parent = e; o.cycles.use_motion_blur = True
    return e


# ------------------------------------------------------------------ ALLEY
def alley(M, coll):
    """Runs along x from -9 to 17 and opens on a street at x = 17."""
    g = np.random.default_rng(21); b = Bag(21); b.push(AL); b.add('wet', box((10, 0, -.05), (60, 26, .1), .001)); W = 1.45
    for s in (-1, 1):
        x = -10.
        while x < 16.9:
            w = min(g.uniform(3.6, 5.4), 17 - x); w = 17 - x if 17 - x - w < 1.5 else w; h = g.uniform(7.5, 11); col = [(.36, .30, .20), (.18, .27, .28), (.36, .19, .16), (.30, .30, .28)][g.integers(4)]; b.add('plaster', box((x + w / 2, s * (W + 2), h / 2), (w, 4, h), .015), col)
            b.add('concrete', box((x + w / 2, s * (W - .05), .07), (w, .14, .16), .01)); a = 0 if s < 0 else np.pi
            with b.push((x + w / 2, s * W, 0), a):
                k = g.integers(3); cd = [(.07, .17, .15), (.28, .06, .05), (.10, .13, .20)][g.integers(3)]
                if k < 2: b.add('paint', box((-.6, .03, 1.02), (.92, .07, 2.05), .01), cd); b.add('metal', box((-.25, .08, 1.0), (.03, .05, .16)), (.5, .45, .3)); b.add('neon', box((-.6, .10, 2.35), (.30, .10, .07)), WARM, c=.7)
                else: [b.add('metal', box((-.5, .03 + .012 * (i % 2), .10 + .10 * i), (1.7, .03, .098), .006), (.24, .26, .28)) for i in range(23)]
                for z in (4.1, 7.0):
                    if z < h - 1: b.add('win', box((.5, .02, z), (1.0, .05, 1.1)), WARM if g.random() < .6 else COOL, c=float(g.choice([.2, .7, .9]))); aircon(b, (-.7, .02, z - .5), 0)
                b.add('plastic', cyl((w / 2 - .25, .07, .1), (w / 2 - .25, .07, h), .045, 10), (.33, .33, .31)); b.add('metal', tube([(w / 2 - .45, .05, 0), (w / 2 - .45, .05, 2.6), (w / 2 - .9, .05, 2.75), (-w / 2, .05, 2.75)], .014, 8), (.3, .3, .3))
            x += w
    for x, s, h, z, col in ((2.4, 1, 1.5, 2.6, (1., .08, .32)), (4.9, -1, 1.9, 2.9, (.08, .80, 1.)), (9.6, 1, 1.7, 2.7, (1., .42, .05)), (12.6, -1, 1.5, 2.7, (.30, 1., .40)), (-3.6, 1, 1.6, 2.7, (.10, .55, 1.)), (-6., -1, 1.6, 2.8, (1., .10, .22))): glyph(b, (x, s * (W - .32), z), D(90 if s > 0 else 90), .46, h, col, g); glyph(b, (x + .005, s * (W - .32), z), D(-90), .46, h, col, g)
    for x0, x1 in ((3.2, 4.6), (6.0, 7.2), (10.4, 11.6), (-4.8, -3.4)):
        P = catenary((x0, -W, 3.5), (x1, W, 3.6), .35, 9); b.add('plastic', tube(P, .006, 5), (.02, .02, .02)); [lantern(b, P[i] - [0, 0, .16]) for i in (2, 4, 6)]
    for k in range(5): b.add('plastic', tube(catenary((-10, g.uniform(-1.2, 1.2), g.uniform(4.6, 7)), (17, g.uniform(-1.2, 1.2), g.uniform(4.6, 7)), .5, 24), .012, 6), (.015, .015, .015))
    def crate(x, y, z, a, col, s=(.50, .34, .25)):
        with b.push((x, y, z), a):
            for i in range(4):
                for sg in (-1, 1): b.add('wood', box((0, sg * s[1] / 2, .035 + i * (s[2] - .05) / 3), (s[0], .012, .045), .002), col); b.add('wood', box((sg * s[0] / 2, 0, .035 + i * (s[2] - .05) / 3), (.012, s[1], .045), .002), col)
            for i in range(5): b.add('wood', box((0, -s[1] / 2 + s[1] * (i + .5) / 5, s[2] - .006), (s[0], s[1] / 5 - .008, .012), .002), col)
    cw = (.34, .20, .10); crate(FISH[0] + .02, 0, 0, .06, cw); crate(FISH[0] + .15, .62, 0, -.2, (.28, .17, .09)); crate(FISH[0] + .20, .64, .25, .15, cw); crate(FISH[0] + .1, -.95, 0, .3, cw)          # the fish crate, and its neighbours
    v, f = grid(np.stack([*np.meshgrid(np.linspace(-.125, .125, 24), np.linspace(-.10, .10, 20), indexing='ij'), np.zeros((24, 20))], -1)); q = v.copy(); v[:, 2] = .0015 + .0022 * np.sin(q[:, 0] * 60 + q[:, 1] * 30) + .012 * ss(.09, .125, np.abs(q[:, 0])) * (.5 + .5 * np.sin(q[:, 1] * 70)); v[:, 2] = np.maximum(v[:, 2], .0006)
    b.add('plastic', (v @ rz(.35).T + FISH - [0, 0, .010], f), (.50, .49, .44), True)                                        # a sheet of paper under it
    for x, y, r in ((1.6, 1.08, .24), (2.05, 1.14, .20), (3.3, -1.12, .25), (10.9, 1.05, .27), (-2.4, -1.1, .25), (-5.2, 1.08, .24)):          # rubbish bags
        v, f = ellipsoid((0, 0, 0), (r, r, r * .95), 30, 20); n = 1 + .07 * np.sin(v[:, 0] * 31 + 2 * np.sin(v[:, 2] * 25)) + .05 * np.sin(v[:, 1] * 43 + v[:, 2] * 17); v = v * n[:, None]; v[:, 2] = np.maximum(v[:, 2] + r * .78, .005); b.add('dark', (v + [x, y, 0], f), smooth=True); b.add('dark', cyl((x, y, r * 1.6), (x + .02, y, r * 2.0), .02, 8, .05), smooth=True)
    for x, y, c in ((5.5, 1.05, (.08, .22, .55)), (5.95, 1.10, (.60, .08, .05)), (8.9, -1.05, (.65, .42, .04)), (-1.3, 1.1, (.10, .35, .20))): b.add('plastic', lathe([(0, .01), (.14, .01), (.175, .34), (.185, .34), (.185, .36), (.165, .36), (.135, .03), (0, .03)], 26, t=(x, y, 0)), c, True)
    for x, y, s in ((.7, -1.12, 1.3), (6.3, -1.16, 1.5), (9.7, 1.12, 1.2), (12.2, 1.1, 1.5), (-4.1, -1.14, 1.4)): pot(b, (x, y, 0), s, g)
    for x, y, a in ((4.2, .98, .4), (11.8, -.95, -.3)):                                                                      # plastic stools
        with b.push((x, y, 0), a): b.add('plastic', box((0, 0, .44), (.30, .30, .025), .01), (.62, .05, .04), True); [b.add('plastic', cyl((.15 * i, .15 * j, 0), (.115 * i, .115 * j, .44), .017, 8), (.62, .05, .04)) for i in (-1, 1) for j in (-1, 1)]
    for i in range(70): x, y = g.uniform(-8, 15), g.uniform(-1.2, 1.2); s = g.uniform(.012, .045); b.add(g.choice(['card', 'leaf', 'concrete']), box((x, y, .004), (s * 1.5, s, .003), .001, rz(g.uniform(0, 3))), (.16, .13, .05))
    for s in (-1, 1): b.add('plaster', box((22 + 6, s * 9, 5), (8, 12, 10), .02), (.3, .28, .24))
    b.add('plaster', box((-10.6, 0, 3.2), (.5, 3.2, 6.4), .02), (.62, .47, .25)); b.add('concrete', box((-10.33, 0, .12), (.10, 2.9, .24), .01)); b.add('paint', box((-10.32, -.62, 1.03), (.06, .92, 2.06), .01), (.09, .26, .25)); b.add('neon', box((-10.28, -.62, 2.36), (.10, .30, .07)), WARM, c=.8); b.add('win', box((-10.33, .55, 2.0), (.05, .8, .9)), WARM, c=.85); b.add('plaster', box((-10.28, .55, 1.50), (.16, 1.0, .08), .01), (.6, .5, .3))
    for q, cc in ((.30, (.62, .10, .07)), (.72, (.10, .30, .48)), (1.08, (.75, .70, .58))): b.add('cloth', box((-10.34, q, 1.02), (.008, .32, .46), .001), cc)          # posters
    pot(b, (-10.0, 1.05, 0), 1.6, g); pot(b, (-10.0, .78, 0), 1.1, g)
    x = -14.
    b.push((28, -20, 0), D(90))
    while x < 52: w = g.uniform(5.2, 6.8); shophouse(b, x, w, 0, 1, g.choice([7.4, 10.6]), g); x += w + .02
    b.pop(); b.pop(); return b.build('alley', M, coll)


def build(M):
    """Returns the two collections and everything that moves."""
    sc = bpy.context.scene; A, B = bpy.data.collections.new('ROOF'), bpy.data.collections.new('ALLEY'); sc.collection.children.link(A); sc.collection.children.link(B); sky(); roof(M, A); alley(M, B)
    c = Bag(5); c.push(BOX); cardbox(c); c.build('box', M, A)
    moon = lamp('SUN', (0, 0, 50), .20, (.62, .76, 1.), A, (-1.0, .55, 49.2), .02, name='moon')
    lamp('AREA', (.6, 1.3, Z0 + 1.35), 24, WARM, A, (.9, 0, Z0), .5); lamp('AREA', (3.4, 1.2, Z0 + 1.35), 24, WARM, A, (3.5, 0, Z0), .5); lamp('AREA', (GAP1 + 1.5, 1.6, ZL + 1.5), 26, (1., .40, .30), A, (GAP1 + .7, 0, ZL), .5)
    for x in range(-10, 60, 14): lamp('SPOT', (x, -3.5, 7.9), 900, (1., .58, .26), A, (x, -4.5, 0), .15, 130, .7)
    for x, col in ((8.9, (1., .10, .30)), (17, (.10, .85, 1.)), (27, (1., .45, .06))): lamp('AREA', (x, -12.3, 6.2), 160, col, A, (x, 0, 5), 1.4)
    for x in range(-12, 50, 9): lamp('AREA', (x, -12.9, 2.6), 90, WARM, A, (x, -8, 0), 2.2)
    o = AL
    for x, y, z, e, col in ((2.4, .75, 2.6, 34, (1., .08, .32)), (4.9, -.75, 2.9, 38, (.08, .80, 1.)), (9.6, .75, 2.7, 36, (1., .42, .05)), (12.6, -.75, 2.7, 34, (.30, 1., .40)), (-3.6, .75, 2.7, 34, (.10, .55, 1.)), (-6., -.75, 2.8, 34, (1., .10, .22))): lamp('POINT', o + (x, y, z), e, col, B, size=.25)
    for x in (3.9, 6.6, 11.): lamp('POINT', o + (x, 0, 3.05), 24, (1., .22, .08), B, size=.18)
    lamp('SPOT', o + (FISH[0] - .15, .30, 2.5), 34, (1., .74, .46), B, o + FISH, .05, 46, .6, 'stall'); lamp('AREA', o + (21, 0, 6), 500, WARM, B, o + (19, 0, 0), 3.)
    lamp('SPOT', o + (-9.9, -.62, 2.35), 90, WARM, B, o + (-9.2, -.3, 0), .08, 130, .8); lamp('AREA', o + (-1.0, 0, 5.2), 60, (.45, .62, 1.), B, o + (-1.0, 0, 0), 2.4)
    head = [lamp('SPOT', o + (24, s * .62, .72), 0, (1., .93, .80), B, o + (0, s * .3, .35), .045, 58, .5, f'head{s}') for s in (-1, 1)]
    car(cb := Bag(8), (0, 0, 0), np.pi, (.40, .40, .43)); ce = bpy.data.objects.new('car', None); B.objects.link(ce)
    for q in cb.build('car', M, B).values(): q.parent = ce; q.cycles.use_motion_blur = True
    return dict(ROOF=A, ALLEY=B, head=head, car=ce, moon=moon, fish=fish(M, sc.collection))
