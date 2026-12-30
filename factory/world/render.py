# python render.py --shot paid-twice --frames 0:664 --out dir    a whole story
# python render.py --shot gate --t 0 --out out.png          one still
# python render.py --shot open --frames 0:192 --step 20 --offset 3 --out dir   every 20th frame
# Runs inside Blender (blender -b -P render.py -- ...) or with `pip install bpy`.
import sys, os, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import kit, rooms, toon, paid_twice, director
SHOTS = {**rooms.SHOTS, **toon.SHOTS, **paid_twice.SHOTS}

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument('--shot', required=True); ap.add_argument('--t', type=float, default=0)
ap.add_argument('--frames'); ap.add_argument('--step', type=int, default=1); ap.add_argument('--offset', type=int, default=0)
ap.add_argument('--times')
ap.add_argument('--fps', type=int, default=24); ap.add_argument('--scale', type=int, default=100)
ap.add_argument('--samples', type=int, default=64); ap.add_argument('--gpu', action='store_true')
ap.add_argument('--threads', type=int, default=0); ap.add_argument('--blur', type=int, default=0)
ap.add_argument('--race', help='name:key=value,key=value;name2:... one still each, timed, to compare settings')
ap.add_argument('--out', required=True)
a = ap.parse_args(argv)

sc = kit.reset()
pose = SHOTS[a.shot]() if a.shot in SHOTS else director.play(a.shot)   # any other name is a story in stories/
r, cy = sc.render, None
r.engine = 'CYCLES'; cy = sc.cycles
if a.gpu:
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'METAL'
    cy.device = 'GPU'
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, a.scale
cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold = a.samples, True, .02
cy.use_denoising, cy.denoiser = True, 'OPENIMAGEDENOISE'
cy.denoising_prefilter, cy.denoising_input_passes = 'ACCURATE', 'RGB_ALBEDO'
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.volume_bounces = 8, 3, 3, 6, 0
cy.caustics_reflective = cy.caustics_refractive = False
cy.sample_clamp_indirect, cy.sample_clamp_direct = 4, 0
r.use_persistent_data = True
if a.threads: r.threads_mode, r.threads = 'FIXED', a.threads
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Punchy'
sc.view_settings.exposure = .4   # watched on phones, often in daylight
r.image_settings.file_format = 'PNG'

cam = sc.camera
for o in sc.objects:   # only the camera blurs; hair with motion steps is very slow
    if o != cam: o.cycles.use_motion_blur = False
r.use_motion_blur, r.motion_blur_shutter = bool(a.blur), .5

def shoot(t, path):
    if a.blur:   # the camera is keyed around the frame, so fast moves smear like a real shutter
        cam.animation_data_clear()
        cam.rotation_mode = 'QUATERNION'   # eulers wrap at 180 degrees and the blur would spin right round
        prev = None
        for f, dt in ((9, -1 / a.fps), (11, 1 / a.fps), (10, 0)):
            cam.rotation_mode = 'XYZ'; pose(t + dt); q = cam.rotation_euler.to_quaternion(); cam.rotation_mode = 'QUATERNION'
            if prev and q.dot(prev) < 0: q.negate()
            prev = q.copy(); cam.rotation_quaternion = q
            cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        sc.frame_set(10)
    else:
        pose(t)
    r.filepath = path
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print('FRAME', os.path.basename(path), '%.1fs' % (time.time() - t0), flush=True)

if a.race:   # each racer starts from the same base; keys are cycles settings, r.x is a render setting
    os.makedirs(a.out, exist_ok=True); shoot(a.t - .5, os.path.join(os.path.abspath(a.out), 'warmup.png'))
    for one in a.race.split(';'):
        name, _, sets = one.partition(':'); old = []
        for kv in filter(None, sets.split(',')):
            k, v = kv.split('='); on = r if k.startswith('r.') else cy; k = k.removeprefix('r.')
            old.append((on, k, getattr(on, k))); was = getattr(on, k)
            setattr(on, k, v == '1' if isinstance(was, bool) else type(was)(v))
        print('RACE', name); shoot(a.t, os.path.join(os.path.abspath(a.out), name + '.png'))
        for on, k, v in reversed(old): setattr(on, k, v)
elif a.times:
    os.makedirs(a.out, exist_ok=True)
    for x in a.times.split(','): shoot(float(x), os.path.join(os.path.abspath(a.out), 't%05.2f.png' % float(x)))
elif a.frames:
    lo, hi = map(int, a.frames.split(':'))
    os.makedirs(a.out, exist_ok=True)
    for f in range(lo + a.offset, hi, a.step):
        p = os.path.join(os.path.abspath(a.out), '%05d.png' % f)
        if not os.path.exists(p): shoot(f / a.fps, p)
else:
    shoot(a.t, os.path.abspath(a.out))
