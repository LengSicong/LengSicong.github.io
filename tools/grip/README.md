# Robotic hand study

The 17-second homepage loop follows the ink illustration into a moving
3D view, shows the player and robot side by side, sweeps the split across
the two views and returns to a toss and catch. The enlarged comparison
uses a separate synchronized film. The 49 WebP views support manual rotation.

The hand uses the high-fidelity right-hand model of the
[Sharpa Wave W01](https://github.com/sharpa-robotics/sharpa-urdf-usd-xml/tree/87de65dc893569ea638a69853ef6340008898eb1/wave_01/sharpa_wave_high_fidelity/right_sharpa_wave_high_fidelity).
The original files are licensed by Sharpa Group under Apache 2.0.
The [credits](../../public/credits/sharpa-wave.txt) include their notices.
The fetch script checks all files against `wave.sha256`.

MuJoCo poses the original links with 22 joint angles. The fingertips
meet at the 26 mm cork. The graphite finish, wrist coupling, arm and motion
are custom. The [W02](https://www.sharpa.com/pages/w02) was a visual
reference for the finish. The geometry throughout is W01. The comparison
mirrors the hand to match the player. Both sequences are illustrative.

## Build the films

Run the commands in this folder with Node 22.18+, a Python 3.11 virtual
environment, FFmpeg and Noto Sans installed. Supply the original 1080p
portrait reference described below. The website serves only static files.

```sh
npm ci
npm run shuttle
python -m pip install bpy==4.4.0 numpy==1.26.4 pillow==13.0.0 mujoco==3.3.4
bash fetch-hand.sh
python ink.py --cpu --width 2112 --samples 12
cp work/v8/wave-ink.png ../../src/assets/wave-ink.png
python orbit.py --width 1080 --samples 18 $(seq -24 24 | grep -vx -- '-10')
python orbit.py --width 1512 --samples 52 -10
python pack.py
python orbit.py --preview --width 1224 --samples 22 $(seq 0 101)
bash flight.sh
bash rally.sh /path/to/8053314-hd.mp4
cp work/rally/packed.mp4 ../../public/videos/rally.mp4
bash reel.sh
```

The resting pose is view −10 (14.webp). The continuous camera pass uses
102 additional samples. The drawing uses the same geometry, pose and
lens as the resting view. `reel.mjs` composites the ink plate,
camera pass, synchronized comparison and native flight frames into
`public/videos/hand-study.mp4`. Keep the boundaries in `src/lib/flight.ts`,
`src/lib/study.ts` and the maximum frame in `HandStudy.astro` in sync.
The drawing, camera pass and matched action are all present in Auto.

## Motion

Run `bash flight.sh` after setup and shuttle export. The six-second loop in `work/flight.mp4`
is rendered at 48 fps, frames 0–287. The wrist moves into a toss, the
shuttle follows two ballistic arcs with a change of velocity at the string
bed, and the fingers close on the returning cork. The contact and catch
are at frames 112 and 198. The hand, shuttle and racket are meshes rendered
in Cycles. Flight time is slowed down. Rotations and joints are animated
by hand. The sequence illustrates an idea, without any control policy,
robot rollout or claim of physical deployment.

## Two taps

The dialog uses a different, matched shot. Run
`bash rally.sh /path/to/8053314-hd.mp4` then copy `work/rally/packed.mp4`
to `../../public/videos/rally.mp4`. The reference is
[SHVETS production’s video on Pexels](https://www.pexels.com/video/a-person-playing-a-badminton-8053314/)
([license](https://www.pexels.com/license/)), 1080 × 1920 at 25 fps.
The edit uses frames 72 through 120 inclusive. FFmpeg crops the reference
and repeats each exposure twice. The animation adds one intermediate pose
per exposure. One combined 50 fps stream keeps the two views together.

`rally.csv` contains approximate visual landmarks in the 1080 × 1400 crop.
Trace uses the first two coordinates after the frame index. The two taps
and the highest point of the cork are at output indices 30, 80 and 56.
Depth, occluded joints and contact timing are estimates from one camera.
The final catch belongs to the standalone choreography.
