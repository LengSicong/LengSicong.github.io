"""Matched motion study for SHVETS production's Pexels clip 8053314.

rally.csv uses zero-based source frames in a 1080 x 1400 crop at (0,50).
Landmarks, roll and apparent scale are visual estimates. Pitch, hand depth,
hidden joints and string contact are staged for a single view. The two
contacts are placed on the nearest frame before the ball starts rising.
"""
import csv
from math import radians

import bpy
import numpy as np
from sharpa_wave import Wave
from mathutils import Matrix, Quaternion, Vector

import racquet
import render as r
from render import X, Y, Z, scene, args


def load(name):
    with open(name) as file:
        return {int(row[0]): list(map(float, row[1:])) for row in list(csv.reader(file))[1:]}


track, grasp = load('rally.csv'), load('rally_hand.csv')
out = r.work/'rally'
out.mkdir(exist_ok=True)
px = 2.24
r.target = Vector((0, 0, 0))
r.assembly = None
camera = r.setup()
camera.location = (0, 0, 800)
camera.data.sensor_fit = 'VERTICAL'
camera.data.ortho_scale = 1400/px
scene.render.resolution_y = round(args.width*1104/852)
scene.render.film_transparent = False
scene.render.threads_mode = 'FIXED'
scene.render.threads = 6
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = .25
scene.render.fps = 50
if scene.cycles.device == 'GPU' and bpy.context.preferences.addons['cycles'].preferences.compute_device_type == 'OPTIX':
    scene.cycles.denoiser = 'OPTIX'
scene.frame_start, scene.frame_end = 0, 2*(max(track)-min(track))
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.30, .31, .31, 1)
for light in scene.objects:
    if light.type == 'LIGHT':
        light.location *= 2.4
        light.data.energy *= 4.42
        light.data.size *= 2.0
        light.data.size_y *= 2.0
wall = r.finish('Studio sweep', '697869', 0, .9)
# A soft sage sweep deepens towards the lower edge of the frame.
tree = wall.node_tree
tex = tree.nodes.new('ShaderNodeTexCoord')
coord = tree.nodes.new('ShaderNodeSeparateXYZ')
tree.links.new(tex.outputs['Generated'],coord.inputs[0])
mix = tree.nodes.new('ShaderNodeValToRGB')
mix.color_ramp.elements[0].position = .30
mix.color_ramp.elements[0].color = r.linear('59695f')
mix.color_ramp.elements[1].position = .70
mix.color_ramp.elements[1].color = r.linear('909d91')
mix.color_ramp.interpolation = 'EASE'
tree.links.new(coord.outputs['Y'],mix.inputs[0])
tree.links.new(mix.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])
r.mesh([(-800,-800,-645),(800,-800,-645),(800,800,-645),(-800,800,-645)], [(0,1,2,3)], wall, False)

r.assembly = 'shuttle'
r.shuttle(Quaternion())
for part in r.objects['shuttle']:
    if part.data.materials[0].name in ['Olive ribbon','Deep olive trim']:
        part.data.materials[0] = r.dark
r.assembly = 'racquet'
racquet.make(r)
hand = Wave().build()


def turn(axis, degrees):
    return Quaternion(axis, radians(degrees)).to_matrix().to_4x4()


def scale(factor):
    return Matrix.Scale(factor, 4)


def position(x, y, z=0):
    return Matrix.Translation(((x-540)/px, (700-y)/px, z))


# Projected knuckle and fingertip landmarks at frames 72 and 92 were used
# to fit these 22 joint positions (radians) and camera-relative rotations.
# The fingers pinch one side of the feather skirt in this shot.
CLOSED = np.array([
    1.1233681, -0.2526599, 0.4651825, -0.2623143, 0.5560806,
    1.2030278, 0.0606207, 0.7496204, 0.0315057,
    0.7459485, 0.0023181, 1.1064748, 0.1745266,
    0.6856873, -0.0558833, 1.0461391, 0.1576588,
    0.2604569, 0.3588126, 0.1504953, 1.2962208, 0.3710914,
])
CLOSED_VIEW = Vector((-0.6424644, 0.9246482, 0.2331920))

OPEN = np.array([
    0.8043809, -0.1415972, 0.4644599, 0.1649653, 0.2226190,
    0.3902436, -0.2159296, 0.3443993, 0.1936360,
    0.6219250, -0.0781223, 0.3687577, 0.0783210,
    0.6289452, 0.0006181, 0.4150520, 0.0831378,
    0.1614494, 0.7918341, 0.0222606, 0.5512784, 0.2992180,
])
OPEN_VIEW = Vector((-0.7163914, 0.8682144, 0.0857299))

FORWARD = Matrix(((0,0,1),(0,-1,0),(1,0,0))).to_4x4()

# Animate whole assemblies. Motion blur must follow rotation of the skirt
# and fingers as well as translation of the racquet through the contact.
rig = {}
for name,parts in r.objects.items():
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    rig[name] = root
    root.rotation_mode = 'QUATERNION'
    for part in parts:
        part.parent = root


# Each CAD link follows its own joint axis in the Sharpa Wave model.
for i,link in hand.parts.items():
    rig[i] = link
    link.rotation_mode = 'QUATERNION'


def key(name, frame, pose):
    root = rig[name]
    loc, rot, sizing = pose.decompose()
    rot.make_compatible(root.rotation_quaternion)
    root.location, root.rotation_quaternion, root.scale = loc, rot, sizing
    for prop in ('location','rotation_quaternion','scale'):
        root.keyframe_insert(data_path=prop, frame=2*(frame-min(track)))


def fingers(f, x, y):
    a = max(k for k in grasp if k<=f)
    b = min(k for k in grasp if k>=f)
    t = (f-a)/max(1, b-a)
    ix, iy, angle, opening, lift = [u + t*(v-u) for u,v in zip(grasp[a],grasp[b])]
    # Keep the two pads against the feather rim before the release.
    # The tracking landmark in the crop is lower than the new index pad.
    if f<=85:
        ix, iy, opening = x+13.96, y-170.35, 0
    else:
        iy -= 34.35 * max(0, (90-f)/4)
    links = hand.forward(CLOSED + opening * (OPEN-CLOSED))
    # Dorsal left-hand view, mirrored from the right-hand model.
    view = CLOSED_VIEW.lerp(OPEN_VIEW, opening)
    rotation = Quaternion(view.normalized(),view.length).to_matrix().to_4x4()
    # The reference landmark is 21.5 mm past the final index joint.
    knuckle = Vector(hand.data.xanchor[8]*1000)
    index = knuckle.lerp(links[56].translation,1.4)
    # After the release the arm passes behind the ascending racket.
    arm = (position(ix,iy,34.16-1.16*lift) @ turn(Z,angle)
           @ rotation @ FORWARD @ scale(-2.18056/px) @ Matrix.Translation(-index))
    for i,link in links.items():
        key(i, f, arm @ link)


for frame,(x,y,roll,pitch,size,u,v,slope,tilt,bed_size) in track.items():
    bed = turn(Z,slope) @ turn(X,tilt) @ turn(Y,180)
    key('racquet', frame, position(u,v) @ bed @ scale(bed_size/px))
    if frame in (87,112):
        # Dome radius plus the height of the woven strings. Move the cork
        # onto the estimated string envelope for one sample.
        normal = bed.to_3x3() @ Y
        y = v - (13*size + .7*bed_size - (x-u)*normal.x)/normal.y
    axis = turn(Z,roll) @ turn(X,pitch) @ turn(Y,max(0,frame-85)*5)
    key('shuttle', frame, position(x,y) @ axis @ scale(size/px))
    fingers(frame,x,y)

for root in rig.values():
    for curve in root.animation_data.action.fcurves:
        for p in curve.keyframe_points:
            p.interpolation = 'LINEAR'

for frame in args.frames:
    if frame < 0 or frame > scene.frame_end:
        raise ValueError("Use output frames 0 through 96, inclusive.")
    scene.frame_set(frame)
    name = 'draft' if args.preview else 'motion'
    scene.render.filepath = str((out/f'{name}{frame:03d}.png').resolve())
    bpy.ops.render.render(write_still=True)
