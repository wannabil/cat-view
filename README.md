# Cat View

A 30-second film of a city at blue hour, seen through the eyes of a street cat. 1920 × 1080, 30 fps.

![The cat in mid-leap, front paws reaching for the next rooftop ledge above a wet street](still.jpg)

**[Watch the film](https://github.com/wannabil/cat-view/releases/latest)**

The code in `src/` makes everything you see and hear. There is no footage, and there are no photos, downloaded models, stock sounds or AI video.

## Credit: Squirrel View

This is a cat version of **Squirrel View by Daniel Zambrini**. The idea is his: 30 seconds through an animal's eyes, made entirely with code in Blender Cycles, with synthesized sound.

- His repo: https://github.com/Zambrini/squirrel-view-opus-5-6
- His post: https://x.com/DanielZambrini/status/2135395558596493812

We studied his source to learn how it was done. The cat, the city, the story and the sound here are new, and none of his files are in this repo. Go and see the original first.

## What happens

| Time | |
|---|---|
| 0:00 | Wakes up in a cardboard box on a roof |
| 0:03 | Trots along the ledge and looks down at the wet street |
| 0:09 | Leaps the gap in slow motion |
| 0:13 | Prowls a neon alley, finds a fish on a crate and pats it |
| 0:20 | Headlights swing in, so it grabs the fish and runs |
| 0:26 | Back in the box under the moon, eyes closing |

## Build it

You need Blender 5.2, ffmpeg, and a `python3` with NumPy and SciPy. Set `PY` to use a different Python.

```bash
./make.sh                    # full quality, writes cat_view.mp4
WIDTH=320 SPP=4 ./make.sh    # quick rough version
```

The full picture took about 2 hours 20 minutes on an M6 Mac mini. You can stop it and start again, because finished frames stay in `build/frames`. Delete that folder before you change the size or quality.

On the Mac, Cycles sometimes drew all the concrete as solid black, in one run for about 175 frames in a row, and we don't know why. `film.py` now throws away any frame with black patches, and `make.sh` starts Blender again. Daniel hit something similar and describes it in his README.

## The code

| File | |
|---|---|
| `src/motion.py` | The performance: eye path, gaze, steps, leap, pats, blinks |
| `src/cat.py` | Fur, forelegs, whiskers |
| `src/city.py` | Rooftop, skyline, street, alley, fish, car |
| `src/film.py` | Puts it together and renders the frames |
| `src/post.py` | Exposure, glow, eyelids, colour, grain |
| `src/audio.py` | Footsteps, bell, purr, rain drips, traffic and music, timed from `motion.py` |
| `src/lib.py` | Shared helpers |

Most of the film was rendered before we tidied this code. Test frames from the old and new versions look the same, and the soundtrack is identical.

Nabil ([@wanbl on Threads](https://www.threads.com/@wanbl)) directed it. His AI agent, cc, wrote the code with Claude Opus 5.6.
