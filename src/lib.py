"""Shared helpers: vector maths, primitives, a per-material geometry collector, shader graphs, hair, keyframes, render settings.
Metres, Z up."""
import functools, math, os
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS, NF = 30, 900
D = math.radians


# ------------------------------------------------------------------ maths
def unit(v):
    """Vectors scaled to length one; zero vectors stay zero."""
    v = np.asarray(v, float)
    length = np.sqrt(np.einsum('...i,...i->...', v, v))[..., None]
    return np.divide(v, length, out=np.zeros_like(v), where=length > 0)


def ss(a, b, x):
    """Smooth ramp from 0 at a to 1 at b."""
    ramp = ((np.asarray(x, float) - a) / (b - a)).clip(0, 1)
    return ramp ** 2 * (3 - 2 * ramp)


def turn(axis, angle):
    """3x3 rotation about a coordinate axis (0, 1 or 2)."""
    i, j = (axis + 1) % 3, (axis + 2) % 3
    R = np.eye(3)
    R[i, i] = R[j, j] = math.cos(angle)
    R[j, i] = math.sin(angle)
    R[i, j] = -R[j, i]
    return R


rx, ry, rz = (functools.partial(turn, k) for k in range(3))


# ------------------------------------------------------------------ primitives: (vertices, triangles)
def _chamfer_topology():
    C = np.array([(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], float)
    ci = {tuple(c): i for i, c in enumerate(C)}
    vid = lambda s, a: ci[tuple(s)] * 3 + a
    q = []
    for a in range(3):
        b, c = [k for k in range(3) if k != a]
        for s in (-1, 1):
            ring = []
            for sb, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v = [0, 0, 0]; v[a], v[b], v[c] = s, sb, sc; ring.append(vid(v, a))
            q.append(ring)
        for sb in (-1, 1):
            for sc in (-1, 1):
                lo = [0, 0, 0]; lo[a], lo[b], lo[c] = -1, sb, sc
                hi = list(lo); hi[a] = 1
                q.append([vid(lo, b), vid(lo, c), vid(hi, c), vid(hi, b)])
    t = [[r[0], r[1], r[2]] for r in q] + [[r[0], r[2], r[3]] for r in q] + [[i * 3, i * 3 + 1, i * 3 + 2] for i in range(8)]
    full = np.repeat(C, 3, 0)
    ins = np.ones((24, 3)); ins[np.arange(24), np.arange(24) % 3] = 0        # axes along which a vertex is set in
    v = full * (1 - .1 * ins); t = np.array(t)
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); bad = (n * v[t].mean(1)).sum(1) < 0
    t[bad] = t[bad][:, ::-1]
    return full, ins, t
_BF, _BI, _BT = _chamfer_topology()

def box(c, s, ch=.004, R=None):
    """Chamfered box: centre, full size."""
    h = np.asarray(s, float) / 2; ch = min(ch, h.min() * .8)
    v = _BF * (h - _BI * ch)
    if R is not None: v = v @ np.asarray(R).T
    return v + np.asarray(c, float), _BT

def grid(P, wrap_u=False, wrap_v=False):
    """P[n, m, 3] -> triangles, normal = du x dv."""
    n, m = P.shape[:2]; i = np.arange(n if wrap_u else n - 1)[:, None]; j = np.arange(m if wrap_v else m - 1)[None]
    a = i * m + j; b = ((i + 1) % n) * m + j; c = ((i + 1) % n) * m + (j + 1) % m; d = i * m + (j + 1) % m
    a, b, c, d = (np.broadcast_to(q, np.broadcast(i, j).shape).ravel() for q in (a, b, c, d))
    return P.reshape(-1, 3), np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])

def tube(P, r, k=10, cap=True):
    """A pipe of k sides along the points P. The cross-section is carried from point to point without twisting."""
    P = np.asarray(P, float)
    r = np.full(len(P), r, float) if np.ndim(r) == 0 else np.asarray(r, float)
    along = unit(np.gradient(P, axis=0))
    side = np.array([1., 0, 0]) if abs(along[0, 2]) >= .9 else np.array([0, 0, 1.])
    frames = []
    for d in along:
        side = unit(side - d * side.dot(d))
        frames.append((side, np.cross(d, side)))
    turnaround = np.linspace(0, 2 * np.pi, k, endpoint=False)
    circle = np.array([np.cos(turnaround), np.sin(turnaround)])
    rings = P[:, None] + np.einsum('n,ak,nac->nkc', r, circle, np.array(frames))
    v, f = grid(rings, wrap_v=True)
    f = f[:, ::-1]
    if cap:
        first, last, j = len(v), len(v) + 1, np.arange(k)
        nxt = np.roll(j, -1)
        ends = [np.column_stack([np.full(k, first), nxt, j]), np.column_stack([np.full(k, last), first - k + j, first - k + nxt])]
        v, f = np.vstack([v, P[0], P[-1]]), np.vstack([f, *ends])
    return v, f

def cyl(a, b, r, k=16, r2=None): return tube([a, b], [r, r if r2 is None else r2], k)

def lathe(prof, k=24, R=None, t=(0, 0, 0)):
    """Profile [(radius, z)] from bottom to top around Z."""
    prof = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    V = np.stack([prof[:, :1] * np.cos(a), prof[:, :1] * np.sin(a), np.repeat(prof[:, 1:], k, 1)], -1)
    v, f = grid(V, wrap_v=True); f = f[:, ::-1]
    if R is not None: v = v @ np.asarray(R).T
    return v + np.asarray(t, float), f

def ellipsoid(c, r, k=20, m=12, R=None):
    th = np.linspace(1e-3, np.pi - 1e-3, m); v, f = lathe(np.stack([np.sin(th), -np.cos(th)], 1), k); v = v * np.asarray(r, float)
    if R is not None: v = v @ np.asarray(R).T
    return v + np.asarray(c, float), f

def catenary(a, b, sag, n=16):
    t = np.linspace(0, 1, n)[:, None]; return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t - np.array([0, 0, 1.]) * 4 * sag * t * (1 - t)


# ------------------------------------------------------------------ mesh objects
def mesh(name, v, f, mat=None, col=None, c=None, smooth=None):
    """Triangle mesh with an optional colour and random number per vertex."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(v, float).tolist(), [], np.asarray(f, int).tolist())
    for label, kind, field, values in (('col', 'FLOAT_VECTOR', 'vector', col), ('c', 'FLOAT', 'value', c)):
        if values is not None:
            me.attributes.new(label, kind, 'POINT').data.foreach_set(field, np.ascontiguousarray(values, np.float32).ravel())
    if smooth is not None:
        me.polygons.foreach_set('use_smooth', np.ascontiguousarray(smooth, bool))
    if mat:
        me.materials.append(mat)
    me.update()
    return me


def obj(data, name=None, coll=None):
    """Wrap a data-block in an object and link it."""
    o = bpy.data.objects.new(name if name else data.name, data)
    home = coll if coll else bpy.context.scene.collection
    home.objects.link(o)
    return o


class Bag:
    """Geometry sorted by material. Every piece carries a colour and a random number. T is the current placement."""
    def __init__(s, seed=0): s.d = {}; s.T = [np.eye(4)]; s.g = np.random.default_rng(seed)
    def push(s, t=(0, 0, 0), a=0., R=None, sc=1.):
        M = np.eye(4); M[:3, :3] = (rz(a) if R is None else np.asarray(R)) * sc; M[:3, 3] = t; s.T.append(s.T[-1] @ M); return s
    def pop(s): s.T.pop()
    def __enter__(s): return s
    def __exit__(s, *a): s.pop()
    def add(s, mat, geo, col=(.5, .5, .5), smooth=False, c=None):
        v, f = geo; M = s.T[-1]; v = v @ M[:3, :3].T + M[:3, 3]
        if np.linalg.det(M[:3, :3]) < 0: f = f[:, ::-1]
        q = s.d.setdefault(mat, dict(v=[], f=[], col=[], c=[], s=[], n=0)); n = len(v)
        q['v'].append(v); q['f'].append(f + q['n']); q['n'] += n; col = np.asarray(col, float)
        q['col'].append(np.broadcast_to(col, (n, 3))); q['c'].append(np.full(n, s.g.random() if c is None else c) if np.ndim(c) == 0 else c); q['s'].append(np.full(len(f), smooth))
    def build(s, name, mats, coll=None):
        out = {}
        for k, q in s.d.items():
            me = mesh(f'{name}_{k}', np.concatenate(q['v']), np.concatenate(q['f']), mats[k], np.concatenate(q['col']), np.concatenate(q['c']), np.concatenate(q['s']))
            out[k] = obj(me, coll=coll); out[k].cycles.use_motion_blur = False
        return out


# ------------------------------------------------------------------ shader graphs
def _node(kind, output=0, **sockets):
    """Make a Graph method that adds one node. sockets: argument name -> (socket name, default); None leaves the socket alone.
    output None returns every output."""
    def add(self, *args, **named):
        values = {k: default for k, (_, default) in sockets.items()}
        values.update(zip(sockets, args))
        values.update(named)
        node = self.n(kind, {sockets[k][0]: x for k, x in values.items() if x is not None})
        return node.outputs if output is None else node.outputs[output]
    return add


class Graph:
    """Writes a node tree as nested calls. Any argument may be a number, a colour, a socket or a node."""
    noise = _node('ShaderNodeTexNoise', p=('Vector', None), scale=('Scale', 5.), detail=('Detail', 3.), rough=('Roughness', .55), dist=('Distortion', 0.))
    hsv = _node('ShaderNodeHueSaturation', c=('Color', None), h=('Hue', .5), sa=('Saturation', 1.), v=('Value', 1.))
    bump = _node('ShaderNodeBump', h=('Height', None), dist=('Distance', None), strength=('Strength', 1.), normal=('Normal', None))
    vec = _node('ShaderNodeCombineXYZ', x=('X', 0.), y=('Y', 0.), z=('Z', 0.))
    xyz = _node('ShaderNodeSeparateXYZ', output=None, v=('Vector', None))
    white = _node('ShaderNodeTexWhiteNoise', output=None, p=('Vector', None))

    def __init__(self, tree):
        self.tree = tree
        tree.nodes.clear()

    def n(self, kind, sockets=None, **props):
        node = self.tree.nodes.new(kind)
        for key in props:
            setattr(node, key, props[key])
        for key in sockets or ():
            self.plug(node.inputs[key], sockets[key])
        return node

    def plug(self, socket, value):
        source = value.outputs[0] if hasattr(value, 'outputs') else value
        if hasattr(source, 'is_output'):
            self.tree.links.new(source, socket)
        else:
            socket.default_value = source + (1.,) if socket.type == 'RGBA' and len(source) == 3 else source

    def m(self, op, *args):
        return self.n('ShaderNodeMath', dict(enumerate(args)), operation=op).outputs[0]

    def v(self, op, *args):
        return self.n('ShaderNodeVectorMath', dict(enumerate(args)), operation=op).outputs[0]

    def mix(self, amount, first, second, how='MIX'):
        node = self.n('ShaderNodeMix', data_type='RGBA', blend_type=how)
        for k, value in zip((0, 6, 7), (amount, first, second)):          # the colour sockets of a node that also mixes floats and vectors
            self.plug(node.inputs[k], value)
        return node.outputs[2]

    def rng(self, value, *ends, smooth=False):
        """Clamped remap: (from a, to b) onto 0..1, or onto (c, d) when given."""
        ends = ends + (0., 1.)[len(ends) - 2:]
        node = self.n('ShaderNodeMapRange', interpolation_type=('LINEAR', 'SMOOTHSTEP')[bool(smooth)])
        for k, x in enumerate((value, *ends)):
            self.plug(node.inputs[k], x)
        return node.outputs[0]

    def voro(self, p, scale, feature='F1', out=0, rand=1.):
        return self.n('ShaderNodeTexVoronoi', dict(Vector=p, Scale=scale, Randomness=rand), feature=feature).outputs[out]

    def attribute(self, label, output):
        return self.n('ShaderNodeAttribute', attribute_name=label).outputs[output]

    def col(self): return self.attribute('col', 'Vector')
    def c(self): return self.attribute('c', 'Fac')
    def ob(self): return self.n('ShaderNodeTexCoord').outputs['Object']

    def pbr(self, col, rough=.5, normal=None, spec=.5, **more):
        sockets = {'Base Color': col, 'Roughness': rough, 'Specular IOR Level': spec, **{k.replace('_', ' '): x for k, x in more.items()}}
        if normal is not None:
            sockets['Normal'] = normal
        return self.n('ShaderNodeBsdfPrincipled', sockets).outputs[0]

    def out(self, shader):
        self.n('ShaderNodeOutputMaterial', {'Surface': shader})


def material(name):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    return mat, Graph(mat.node_tree)


# ------------------------------------------------------------------ hair
def curves(name, P, rad, col, mat, coll=None):
    """Hair strands. P[strand, point, 3], rad[strand, point], col[strand, 3]."""
    strands, points, _ = P.shape
    hair = bpy.data.hair_curves.new(name)
    hair.add_curves([points] * strands)
    for label, kind, domain, field, values in (('position', 'FLOAT_VECTOR', 'POINT', 'vector', P), ('radius', 'FLOAT', 'POINT', 'value', rad), ('col', 'FLOAT_VECTOR', 'CURVE', 'vector', col)):
        layer = hair.attributes.get(label)
        if layer is None:
            layer = hair.attributes.new(label, kind, domain)
        layer.data.foreach_set(field, np.ascontiguousarray(values, np.float32).ravel())
    hair.materials.append(mat)
    hair.update_tag()
    return obj(hair, name, coll)


# ------------------------------------------------------------------ keyframes
def animate(o, path, times, values):
    """Linear keys for every component of a property at once."""
    if o.animation_data is None or o.animation_data.action is None:
        o.animation_data_create().action = bpy.data.actions.new(o.name)
    columns = np.asarray(values, float).reshape(len(times), -1).T
    for k, column in enumerate(columns):
        curve = o.animation_data.action.fcurve_ensure_for_datablock(o, path, index=k)
        curve.extrapolation = 'CONSTANT'
        curve.keyframe_points.add(len(times))
        curve.keyframe_points.foreach_set('co', np.column_stack([times, column]).ravel())
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
        curve.update()


def quats(matrices):
    """Rotation matrices as quaternions that never flip sign between neighbours."""
    out = []
    for R in matrices:
        q = Matrix(R).to_quaternion()
        if out:
            q.make_compatible(out[-1])
        out.append(q)
    return np.array(out)


def drive(o, times, loc=None, R=None):
    """Key an object's place and rotation matrix."""
    o.rotation_mode = 'QUATERNION'
    o.cycles.use_motion_blur = True
    for path, values in (('location', loc), ('rotation_quaternion', R if R is None else quats(R))):
        if values is not None:
            animate(o, path, times, values)


# ------------------------------------------------------------------ renderer
CYCLES = dict(
    use_adaptive_sampling=True, adaptive_threshold=.02, adaptive_min_samples=16,
    use_denoising=True, denoiser='OPENIMAGEDENOISE', denoising_input_passes='RGB_ALBEDO_NORMAL',
    max_bounces=6, diffuse_bounces=2, glossy_bounces=3, transmission_bounces=3, transparent_max_bounces=6, volume_bounces=0,
    caustics_reflective=False, caustics_refractive=False, sample_clamp_direct=0, sample_clamp_indirect=4, blur_glossy=.6, use_light_tree=True)
RENDER = dict(engine='CYCLES', resolution_percentage=100, use_persistent_data=True, fps=FPS, use_motion_blur=True, motion_blur_shutter=.42, motion_blur_position='CENTER')


def gpu_ready():
    """Switch on a Metal GPU if there is one."""
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'METAL'
    except TypeError:
        return False
    prefs.get_devices()
    for card in prefs.devices:
        card.use = card.type == 'METAL'
    return True


def device(w=1920, h=1080):
    """Set the scene up for Cycles and return it."""
    scene, gpu = bpy.context.scene, gpu_ready()
    for block, settings in ((scene.render, RENDER), (scene.cycles, CYCLES), (scene.render, dict(resolution_x=w, resolution_y=h)),
                            (scene.cycles, dict(device='GPU' if gpu else 'CPU', denoising_use_gpu=gpu)), (scene, dict(frame_start=0, frame_end=NF - 1)),
                            (scene.cycles_curves, dict(shape='RIBBONS', subdivisions=2))):
        for key, value in settings.items():
            setattr(block, key, value)
    return scene
