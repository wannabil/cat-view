"""python3 audio.py OUT.wav : every sound made from sines and noise, timed from motion.py."""
import os, sys, wave
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import motion as mo

SR = 48000
N = SR * 30
g = np.random.default_rng(7)
t = np.arange(N) / SR
mix, wet, alley = (np.zeros((N, 2)) for _ in range(3))          # dry, open-air echo, alley echo


def passing(kind):
    def run(x, *edges):
        *cut, order = edges if len(edges) == (3 if kind == 'band' else 2) else (*edges, 2)
        return sosfilt(butter(order, cut if kind == 'band' else cut[0], kind, fs=SR, output='sos'), x, axis=0)
    return run


bp, lp, hp = map(passing, ('band', 'low', 'high'))


def nz(shape): return g.normal(0, 1, shape)
def nrm(x): return x / (np.abs(x).max() + 1e-9)


def clock(seconds):
    """Sample times of a sound this long."""
    return np.arange(int(seconds * SR)) / SR


def phase(hertz):
    """Running phase of a tone whose pitch changes."""
    return np.cumsum(hertz) * (2 * np.pi / SR)


def arch(n):
    """0 up to 1 and back over n samples."""
    return np.sin(np.linspace(0, np.pi, n))


def env(n, attack, decay):
    s = np.arange(n) / SR
    return np.where(s < attack, s / max(attack, 1e-4), np.exp(-(s - attack).clip(0) / decay))


def put(bus, x, at, vol=1., pan=0.):
    """Add a sound to a bus at a time in seconds; pan runs from -1 left to 1 right."""
    first = int(at * SR)
    x = x[:max(0, N - first)]
    angle = (pan + 1) * np.pi / 4
    bus[first:first + len(x)] += 1.2 * vol * np.outer(x, (np.cos(angle), np.sin(angle)))


def seg(a, b, fa=.08, fb=.08):
    """1 between two times, with soft ends."""
    return mo.ss(a - fa, a + fa, t) - mo.ss(b - fb, b + fb, t)


C1, C2 = mo.CUT1, mo.CUT2
IN, ROOF, ALY, HOME = seg(-1, 3.0, .1, .5), seg(3.0, C1, .5), seg(C1, C2), seg(C2, 31)

# ---- places
hum = nrm(lp(np.cumsum(nz((N, 2)), 0) * .02 - lp(np.cumsum(nz((N, 2)), 0) * .02, 20), 260)); hum = hp(hum, 45); hum = nrm(hum)
air = nrm(bp(nz((N, 2)), 300, 2600, 1)); sl = 1 + .35 * np.sin(2 * np.pi * .13 * t + 1) + .2 * np.sin(2 * np.pi * .31 * t)
city = hum * .16 + air * .022 * sl[:, None]; mix += city * ROOF[:, None] + lp(city, 420) * .85 * (IN + HOME)[:, None] + city * .42 * ALY[:, None]
for at, d, f, p in ((3.6, 4.2, 700, .7), (7.2, 3.2, 900, .8), (28.0, 3.5, 420, .5)):                                      # cars passing on the wet street far below
    n = int(d * SR); q = np.linspace(-1, 1, n); put(mix, nrm(bp(nz(n), 180, f * 2.4, 1)) * np.exp(-(q * 2.3) ** 2), at, .075, p)
def horn(f, d): q = clock(d); x = sum(np.sign(np.sin(2 * np.pi * f * r * q)) * .5 + np.sin(2 * np.pi * f * r * q) for r in (1, 1.26)); return nrm(lp(x, 1900)) * np.minimum(1, np.minimum(q / .012, (d - q) / .04))
for at in (5.75, 5.98): put(wet, horn(390, .13), at, .035, .75)
buzz = nrm(np.sign(np.sin(2 * np.pi * 100 * t)) * .5 + np.sin(2 * np.pi * 200 * t) + bp(nz(N), 1800, 5200) * .4 * (np.sin(2 * np.pi * 100 * t) > 0)); fl = 1 - .7 * (np.interp(t, np.arange(0, 31, .07), g.random(443)) > .86); put(alley, bp(buzz, 90, 4000, 1) * ALY * fl, 0, .020, -.3)
fan = nrm(bp(nz(N), 120, 700, 1)) * (1 + .25 * np.sin(2 * np.pi * 23 * t)); put(alley, fan * ALY, 0, .050, .4)
def drip(f): q = clock(.16); n = len(q); return np.sin(2 * np.pi * (f * q + f * 2.2 * q * q)) * np.exp(-q / .022) * np.minimum(1, q / .001)
for at in np.cumsum(g.exponential(.42, 90)):
    if at < 29.6: a = C1 < at < C2; put(wet if not a else alley, drip(g.uniform(700, 1900)), at, (.075 if a else .022) * g.uniform(.4, 1), g.uniform(-.9, .9))

# ---- the cat
def step(l, water):
    n = int(.20 * SR); x = nrm(lp(nz(n), 300)) * env(n, .003, .030) * .9 + nrm(bp(nz(n), 900, 4200)) * env(n, .002, .012) * .22
    if water: x += nrm(bp(nz(n), 1300, 7000)) * env(n, .008, .040) * .38 + drip(g.uniform(500, 900))[:n].sum() * 0
    return x * l
PARTIALS = np.array([(3950, 1, .10), (5310, .7, .07), (7240, .45, .05), (8890, .25, .03)]).T          # pitch, loudness, ring time


def bell(loud):
    """A small bell on the collar."""
    pitch, level, ring = PARTIALS[:, None]
    s = clock(.5)[:, None]
    return loud * (level * np.sin(2 * np.pi * pitch * s + g.uniform(0, 6, 4)) * np.exp(-s / ring)).sum(1)


for at, l, sd in mo.steps(): run = 22.8 < at < C2; al = C1 < at < C2; put(alley if al else mix, step(l, al), at, .30 if not run else .36, -.18 * sd); put(alley if al else wet, bell(g.uniform(.5, 1)), at + .02, .015 if not run else .026, 0)
def sniff(): n = int(.085 * SR); return nrm(bp(nz(n), 1500, 6500, 1)) * arch(n) ** 1.5
for a, b, v in ((1.42, 2.05, .055), (18.42, 19.0, .085), (26.5, 27.0, .05)):
    for k, at in enumerate(np.arange(a, b, .165)): put(mix, sniff(), at, v * (1 if k % 2 else .65))
def trill(f0, f1, d, rate=24, seed=0):
    """'mrrp': a buzzy voice through moving formants, chopped by a trill."""
    q = clock(d); n = len(q); u = q / d; f = f0 + (f1 - f0) * u ** 1.3 + 14 * np.sin(np.pi * u); ph = phase(f); s = sum(np.sin(k * ph) / k ** .9 for k in range(1, 15)); a = bp(s, 520, 1150, 1) * (1 - u) + bp(s, 900, 2300, 1) * u; a += .35 * bp(s, 2600, 4200, 1); return nrm(a) * (1 - .62 * (1 - mo.ss(.45, .75, u)) * (.5 + .5 * np.sin(2 * np.pi * rate * q))) * np.sin(np.pi * np.clip(u, 0, 1) ** .7) ** .8
put(alley, trill(390, 640, .36), 17.98, .17); put(mix, trill(420, 560, .28), 27.72, .09); put(mix, trill(360, 470, .30), 2.52, .07)
def purr(a, b, v):
    q = clock((b - a)); n = len(q); br = .5 + .5 * np.sin(2 * np.pi * .42 * q - 1); f = 25.5 + 2.2 * br; ph = np.cumsum(f) / SR; pul = np.exp(-(ph % 1) * 7); x = nrm(bp(nz(n), 70, 520, 1)) * pul + .5 * np.sin(2 * np.pi * ph * 2) * pul; put(mix, nrm(x) * (.55 + .45 * br) * np.minimum(1, np.minimum(q / .6, (b - a - q) / .5)), a, v)
purr(0, 2.6, .16); purr(26.3, 30, .30)
n = int(.9 * SR); put(mix, nrm(bp(nz(n), 250, 1700, 1)) * arch(n) ** 2, 2.55, .045)                 # towel and cardboard
for at in (3.05, 3.35): put(mix, nrm(bp(nz(int(.12 * SR)), 140, 900)) * env(int(.12 * SR), .003, .03), at, .15)

# ---- the leap: time stretches
n = int(1.75 * SR); u = np.linspace(0, 1, n); w = nz(n); wh = sum(bp(w, lo, lo * 2.1, 1) * np.exp(-((np.log2(300 * (1 + 5 * np.sin(np.pi * u))) - np.log2(lo * 1.4)) / .6) ** 2) for lo in (200, 420, 880, 1700)); put(mix, nrm(wh) * np.sin(np.pi * u) ** 1.2, 9.58, .16); put(mix, np.sin(2 * np.pi * np.cumsum(92 - 50 * mo.ss(0, .5, u)) / SR) * np.sin(np.pi * u ** .6) ** 1.5, 9.58, .26)
for at in (9.95, 10.62): [put(mix, np.sin(2 * np.pi * (52 * np.arange(int(.3 * SR)) / SR + 1.2 * (1 - np.exp(-np.arange(int(.3 * SR)) / SR / .02)))) * env(int(.3 * SR), .004, .07), at + d, v) for d, v in ((0, .34), (.19, .22))]
n = int(.4 * SR); put(mix, np.sin(2 * np.pi * (64 * np.arange(n) / SR + 1.6 * (1 - np.exp(-np.arange(n) / SR / .02)))) * env(n, .002, .07) + nrm(bp(nz(n), 300, 2600)) * env(n, .002, .022) * .4, mo.T_LAND - .02, .50); put(wet, bell(1.), mo.T_LAND + .02, .05)

# ---- pats on paper, then the lights
for t0 in (19.42, 19.98, 20.50): n = int(.16 * SR); put(alley, nrm(lp(nz(n), 480)) * env(n, .002, .024) + nrm(bp(nz(n), 1800, 8000)) * env(n, .003, .030) * .42, t0 + .25, .28, .12); put(alley, nrm(hp(nz(int(.2 * SR)), 3000)) * arch(int(.2 * SR)) ** 2 * (g.random(int(.2 * SR)) > .6), t0 + .36, .035, .1)
q = clock(5.6); n = len(q); f = 46 + 34 * mo.ss(0, 1.1, q) - 22 * mo.ss(1.1, 2.0, q); ph = phase(f); eng = lp(sum(np.sin(k * ph + .3 * np.sin(ph * .5)) / k ** .8 for k in range(1, 13)), 620); v = mo.ss(0, 1.25, q) * (1 - .72 * mo.ss(1.7, 4.8, q)); put(alley, nrm(eng) * v, 20.35, .24, .1); put(alley, nrm(bp(nz(n), 500, 4200, 1)) * mo.bell(.1, 2.0, q), 20.35, .22, .25)
for at, d in ((21.38, .15), (21.62, .42)): put(alley, horn(415, d), at, .16, .05)
n = int(.22 * SR); put(alley, nrm(bp(nz(n), 900, 5200)) * env(n, .004, .04), 22.26, .16); put(mix, nrm(bp(nz(int(.6 * SR)), 260, 1800, 1)) * arch(int(.6 * SR)) ** 2, 22.48, .13)
run = seg(22.9, C2, .2, .02); put(mix, nrm(bp(nz(N), 260, 1500, 1)) * run * (.75 + .25 * np.sin(2 * np.pi * 5 * t)), 0, .060)
n = int(.35 * SR); put(mix, nrm(lp(nz(n), 240)) * env(n, .004, .06), C2 + .12, .22)

# ---- music: a soft electric piano, plucked bass for the chase
mus = np.zeros((N, 2)); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def ep(m, d, v): q = clock(d); n = len(q); f = hz(m); return (np.sin(2 * np.pi * f * q + 1.5 * v * np.exp(-q / .35) * np.sin(2 * np.pi * f * q) + .25 * np.exp(-q / .05) * np.sin(2 * np.pi * 14 * f * q)) * np.exp(-q / (.9 * (60 / m) ** 1.5)) * np.minimum(1, q / .004) * np.minimum(1, (d - q) / .08)) * v
def pluck(m, v): q = clock(.28); n = len(q); f = hz(m); return (np.sin(2 * np.pi * f * q) + .5 * np.sin(4 * np.pi * f * q) * np.exp(-q / .05) + .2 * np.sin(6 * np.pi * f * q) * np.exp(-q / .03)) * np.exp(-q / .10) * np.minimum(1, q / .003) * v
def chord(at, notes, d, v=.35):
    for k, m in enumerate(notes): put(mus, ep(m, d, v * g.uniform(.85, 1)), at + .018 * k + (.0 if k else 0), .15, (k - 2) * .22)
Dm9, G13, Cm, Am, Fm, E7 = (50, 57, 60, 64, 65), (43, 53, 57, 59, 64), (48, 55, 59, 62, 64), (45, 55, 60, 64, 71), (41, 57, 60, 64, 67), (40, 56, 62, 67, 71)
for at, c, d in ((1.05, Fm, 2.7), (3.55, Dm9, 2.1), (5.45, G13, 2.1), (7.35, Cm, 1.9), (C1 + .05, Am, 2.3), (C1 + 2.2, Dm9, 2.4), (C1 + 4.4, E7, 3.0), (C2 + .35, Fm, 1.7), (C2 + 1.75, Cm, 2.5)): chord(at, c, d)
for at, m in ((1.9, 72), (2.35, 76), (4.4, 77), (4.85, 76), (5.15, 72), (6.3, 74), (6.75, 71), (8.0, 67), (11.55, 72), (11.8, 76), (12.05, 79), (13.8, 76), (14.25, 72), (15.9, 77), (16.35, 74), (26.9, 76), (27.6, 79), (28.35, 84)): put(mus, ep(m, 1.6, .5), at, .12, .15)
for k, at in enumerate(np.arange(22.92, 25.9, .1667)): put(mus, pluck((45, 57, 48, 57, 50, 57, 51, 57, 52, 57, 51, 57, 50, 57, 48, 47, 45, 57)[k % 18], .9), at, .22, -.05)
for k, at in enumerate(np.arange(23.09, 25.9, .3333)): n = int(.05 * SR); put(mus, nrm(hp(nz(n), 6500)) * env(n, .001, .012), at, .05, .3)

# ---- rooms, balance
def room(x, size, lo, hi, gap=.012):
    """Echo: the sound smeared by fading noise."""
    tail = np.column_stack([bp(nz(int(size * 3 * SR)), lo, hi, 1) for _ in 'LR'])
    tail *= np.exp(-2.2 / size * np.arange(len(tail)) / SR)[:, None]
    tail /= np.linalg.norm(tail, axis=0)
    late = int(gap * SR)
    return np.pad(fftconvolve(x, tail, axes=0), ((late, 0), (0, 0)))[:N]


out = mix + wet + room(wet, 1.3, 300, 4000) * .5 + alley + room(alley, .55, 250, 5200) * .42 + mus * .95 + room(mus, 1.1, 250, 3500) * .30
fade = np.minimum(1, t / .5) * np.minimum(1, (30 - t) / .45); out = hp(out, 28) * fade[:, None]; out = np.tanh(out / np.percentile(np.abs(out), 99.7) * .62); out = out / np.abs(out).max() * .86
with wave.open(sys.argv[1], 'wb') as f:
    f.setparams((2, 2, SR, 0, 'NONE', ''))
    f.writeframes(np.int16(out.clip(-1, 1) * 32767).tobytes())
