"""blender -b --factory-startup -P src/film.py -- OUT [--frames 0-899 | 10,20,30] [--spp 48] [--width 1920]
Puts the sets, the cat and the performance together and renders half-float EXR frames. Finished frames are skipped, so a run can be stopped and started again."""
import argparse, os, sys, time
import OpenImageIO as oiio
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from lib import *
import cat, city, motion

SHUTTER = .25
TIMES = np.add.outer(np.arange(NF), [-SHUTTER, 0, SHUTTER]).ravel()          # three keys a frame: before, on and after it
EYE = dict(type='PANO', panorama_type='FISHEYE_EQUISOLID', fisheye_lens=17., fisheye_fov=math.pi, lens=18.,
           sensor_fit='HORIZONTAL', sensor_width=36, sensor_height=20.25, clip_start=.002, clip_end=6000)


def has_holes(path):
    """True if part of the picture is exactly black. Cycles on Metal sometimes draws a whole material that way; nothing in these sets is that dark."""
    picture = oiio.ImageInput.open(path)
    pixels = np.asarray(picture.read_image(0, 0, 0, 3, 'float'))
    picture.close()
    return not np.isfinite(pixels).all() or (pixels.max(-1) < 1e-4).mean() > .005


def moon(coll):
    mat, t = material('moon')
    seas = t.rng(t.noise(t.ob(), .018, 5, .6), .42, .62)
    t.out(t.n('ShaderNodeEmission', {'Color': t.mix(seas, (1., .90, .74), (.55, .50, .45)), 'Strength': 2.6}))
    mat.cycles.emission_sampling = 'NONE'
    v, f = ellipsoid((0, 0, 0), (74, 74, 74), 40, 24)
    ball = obj(mesh('moon', v, f, mat, smooth=np.ones(len(f), bool)), coll=coll)
    ball.location = rz(D(-17)) @ ry(D(-13.5)) @ [3000, 0, 0]
    ball.visible_diffuse = ball.visible_shadow = False
    return ball


class CatFilm:
    def __init__(self, width, height):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = device(width, height)
        self.set = city.build(city.materials())
        self.now = motion.track(np.arange(NF) / FPS)
        keys = motion.track(TIMES / FPS)
        self.eye = self.make_eye(keys)
        self.make_cat(keys)
        self.set['fish'].scale = (1.22, 1.22, 1.22)
        drive(self.set['fish'], TIMES, keys['fish'], keys['fishR'])
        drive(self.set['car'], TIMES, keys['car'], keys['carR'])
        for lamp, side in zip(self.set['head'], (-1, 1)):          # the headlights ride on the car
            lamp.parent = self.set['car']
            lamp.location = (2.12, .54 * side, .66)
            lamp.rotation_quaternion = Vector((-1, 0, .025)).to_track_quat('Z', 'Y')
        self.moon = moon(self.set['ROOF'])

    def make_eye(self, keys):
        lens = bpy.data.cameras.new('eye')
        for key, value in EYE.items():
            setattr(lens, key, value)
        lens.dof.use_dof = True
        eye = self.scene.camera = obj(lens)
        drive(eye, TIMES, keys['eye'], keys['cam'])
        return eye

    def make_cat(self, keys):
        fur, skin = cat.fur_mat(), cat.skin_mat()
        for side in (1, -1):
            cat.Leg(side, (fur, skin)).drive(TIMES, *(keys[k][side] for k in ('S', 'W', 'Rp', 'pole')))
        cat.whiskers(self.eye, fur)
        drive(cat.shadow_body(), TIMES, keys['eye'], keys['body'])

    def go_to(self, i):
        """Everything that is switched or dialled per frame rather than keyed."""
        at = {k: self.now[k][i].item() for k in ('B', 'C', 'focus', 'fstop', 'beam', 'fish_on')}
        self.scene.frame_set(i)
        self.scene.cycles.seed = 1 + 7 * i
        self.set['ROOF'].hide_render, self.set['ALLEY'].hide_render = at['B'], not at['B']
        self.eye.data.dof.aperture_fstop, self.eye.data.dof.focus_distance = at['fstop'], at['focus']
        self.moon.hide_render = not at['C']
        for lamp in self.set['head']:
            lamp.data.energy = 5200 * at['beam']
        for part in self.set['fish'].children:
            part.hide_render = not at['fish_on']

    def shoot(self, i, path):
        self.go_to(i)
        self.scene.render.filepath = path + '.tmp'
        bpy.ops.render.render(write_still=True)
        if has_holes(path + '.tmp'):
            os.remove(path + '.tmp')
            print(f'frame {i}: black patches, thrown away. Start again to retry.', flush=True)
            sys.exit(3)
        os.rename(path + '.tmp', path)


def frame_list(text):
    if '-' in text:
        first, last = map(int, text.split('-'))
        return range(first, last + 1)
    return [int(x) for x in text.split(',')]


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('out')
    cli.add_argument('--frames', type=frame_list, default=range(NF))
    cli.add_argument('--spp', type=int, default=48)
    cli.add_argument('--width', type=int, default=1920)
    opt = cli.parse_args(sys.argv[sys.argv.index('--') + 1:])
    os.makedirs(opt.out, exist_ok=True)
    film = CatFilm(opt.width, opt.width * 9 // 16)
    film.scene.cycles.samples = opt.spp
    film.scene.render.use_file_extension = False
    picture = film.scene.render.image_settings
    if 'media_type' in picture.bl_rna.properties:
        picture.media_type = 'IMAGE'
    for key, value in (('file_format', 'OPEN_EXR'), ('color_mode', 'RGB'), ('color_depth', '16'), ('exr_codec', 'DWAA')):
        setattr(picture, key, value)
    jobs = {i: os.path.join(opt.out, f'f{i:04d}.exr') for i in opt.frames if film.now['lid'][i] < .999}          # nothing to see with the eyes shut
    jobs = {i: path for i, path in jobs.items() if not os.path.exists(path)}
    began = time.monotonic()
    for done, (i, path) in enumerate(jobs.items(), 1):
        film.shoot(i, path)
        pace = (time.monotonic() - began) / done
        print(f'frame {i}: {done} of {len(jobs)}, {pace:.1f} s each, {pace * (len(jobs) - done) / 60:.0f} min left', flush=True)
    print('render complete', flush=True)


if __name__ == '__main__':
    main()
