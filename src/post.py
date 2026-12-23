"""blender -b --factory-startup -P src/post.py -- EXRDIR OUT.mp4 [STEP] [stills i,j,k]
Linear light in, film out: exposure, glow round the lamps, eyelids, vignette, AgX, a little grain; piped to ffmpeg."""
import sys, os, subprocess, numpy as np, bpy, time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import OpenImageIO as oiio, PyOpenColorIO as OCIO, motion as mo
a = sys.argv[sys.argv.index('--') + 1:]; src, out = a[0], a[1]; step = int(a[2]) if len(a) > 2 else 1; stills = [int(v) for v in a[3].split(',')] if len(a) > 3 else None
T = mo.track(np.arange(mo.NF) / mo.FPS); FF = next((p for p in ('/opt/homebrew/bin/ffmpeg', '/usr/bin/ffmpeg') if os.path.exists(p)), 'ffmpeg')
cfg = OCIO.Config.CreateFromFile(bpy.utils.system_resource('DATAFILES') + '/colormanagement/config.ocio'); lp = OCIO.LegacyViewingPipeline(); lp.setDisplayViewTransform(OCIO.DisplayViewTransform(src=cfg.getRoleColorSpace('scene_linear') if hasattr(cfg, 'getRoleColorSpace') else 'Linear Rec.709', display='sRGB', view='AgX')); lp.setLooksOverrideEnabled(True); lp.setLooksOverride('AgX - Medium High Contrast'); cpu = lp.getProcessor(cfg, cfg.getCurrentContext()).getDefaultCPUProcessor()

def load(p): f = oiio.ImageInput.open(p); x = f.read_image(0, 0, 0, 3, 'float'); f.close(); return np.nan_to_num(np.asarray(x, np.float32))
def half(x): x = x[:x.shape[0] // 2 * 2, :x.shape[1] // 2 * 2]; return (x[::2, ::2] + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]) * .25
def blur(x):
    for ax in (0, 1): p = np.pad(x, [(2, 2) if k == ax else (0, 0) for k in range(3)], 'edge'); s = lambda o: np.take(p, np.arange(o, o + x.shape[ax]), ax); x = (s(0) + s(4)) * .0625 + (s(1) + s(3)) * .25 + s(2) * .375
    return x
def up(x, h, w):
    yi = np.clip((np.arange(h) + .5) * x.shape[0] / h - .5, 0, x.shape[0] - 1); xi = np.clip((np.arange(w) + .5) * x.shape[1] / w - .5, 0, x.shape[1] - 1); y0 = np.minimum(yi.astype(int), x.shape[0] - 2); x0 = np.minimum(xi.astype(int), x.shape[1] - 2); fy = (yi - y0)[:, None, None].astype(np.float32); fx = (xi - x0)[None, :, None].astype(np.float32)
    r = x[y0] * (1 - fy) + x[y0 + 1] * fy; return r[:, x0] * (1 - fx) + r[:, x0 + 1] * fx
def glow(x):
    h, w = x.shape[:2]; b = np.minimum(x, 40.); L = []
    for _ in range(7): b = blur(half(b)); L.append(b)
    g = L[-1]
    for l, k in zip(L[-2::-1], (.95, .85, .75, .62, .5, .4)): g = l * (1 - k) + up(g, *l.shape[:2]) * k
    return up(blur(g), h, w)
def lids(h, w, c):
    """Upper and lower eyelid as soft curves; c = 0 open, 1 shut."""
    if c <= .001: return None
    X = np.linspace(-1, 1, w, dtype=np.float32)[None]; Y = np.linspace(1, -1, h, dtype=np.float32)[:, None]; o = 1 - c; top = -.18 + (1.55 * o + .18 * o) * (1 - .42 * X * X) - .03 * c; bot = -.18 - (1.25 * o) * (1 - .42 * X * X); s = .05 + .22 * o; k = np.clip((top - Y) / s + .5, 0, 1) * np.clip((Y - bot) / s + .5, 0, 1); return (k * k * (3 - 2 * k))[..., None] * (1. if c < .985 else 0.)

g = np.random.default_rng(1); vig = None
def develop(i):
    global vig; p = f'{src}/f{i:04d}.exr'
    if not os.path.exists(p): return np.zeros((H, W, 3), np.uint8)
    x = load(p) * 2 ** float(T['ev'][i]); h, w = x.shape[:2]; c = float(T['lid'][i]); x = x * .90 + glow(x) * .10 + 0
    if c > .25: m = x; q = np.clip((c - .25) / .6, 0, 1); m = up(blur(blur(half(blur(half(m))))), h, w); x = x * (1 - q) + m * q                                       # heavy lids: the world goes soft
    if vig is None or vig.shape[:2] != (h, w): X, Y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h)); vig = (1 / (1 + .30 * (X * X + .6 * Y * Y)) ** 1.5).astype(np.float32)[..., None]
    x = x * vig; k = lids(h, w, c); x = x if k is None else x * k + np.array([.010, .0035, .002], np.float32) * (1 - k) * (1 - c)
    y = np.ascontiguousarray(x.reshape(-1, 3).astype(np.float32)); cpu.applyRGB(y); y = y.reshape(h, w, 3); lum = y.mean(-1, keepdims=True); y = lum + (y - lum) * 1.10; n = g.normal(0, 1, (h, w, 1)).astype(np.float32); y = y + n * .011 * (.35 + np.sqrt(np.clip(lum, 0, 1)) * (1 - lum) * 1.6) * (1 if c < .985 else 0); return (np.clip(y, 0, 1) * 255 + .5).astype(np.uint8)

f0 = sorted(q for q in os.listdir(src) if q.endswith('.exr'))[0]; H, W = load(f'{src}/{f0}').shape[:2]
if stills:
    os.makedirs(out, exist_ok=True)
    for i in stills: im = develop(i); o = oiio.ImageOutput.create(f'{out}/s{i:04d}.png'); o.open(f'{out}/s{i:04d}.png', oiio.ImageSpec(W, H, 3, 'uint8')); o.write_image(im); o.close()
else:
    ff = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(mo.FPS / step), '-i', '-', '-c:v', 'libx264', '-crf', '15', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-movflags', '+faststart', out], stdin=subprocess.PIPE); t0 = time.time()
    for i in range(0, mo.NF, step): ff.stdin.write(develop(i).tobytes())
    ff.stdin.close(); print(f'@@ post exit {ff.wait()} in {time.time() - t0:.0f}s', flush=True)
