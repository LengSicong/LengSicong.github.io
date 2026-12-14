"""The hand study. Dimensions in mm. +X right, +Y up, +Z toward the viewer."""
import argparse
import json
import math as m
from pathlib import Path

import bpy
from mathutils import Vector as V, Matrix, Quaternion

parser = argparse.ArgumentParser()
parser.add_argument("frames", nargs="*", type=int, default=[0])
parser.add_argument("--width", type=int, default=1080)
parser.add_argument("--samples", type=int, default=12)
parser.add_argument("--release", action="store_true", help="Animated finger joints and slow-motion shuttle release.")
parser.add_argument("--cpu", action="store_true")
parser.add_argument("--preview", action="store_true")
args = parser.parse_args()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
X, Y, Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
ORIGIN = V((0,0,0))
work = Path("work")

def linear(color):
    return tuple(((int(color[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)

def finish(name, color, metal=0, rough=.32, tex=False, bump=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = linear(color)
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = rough
    if tex:
        image = tree.nodes.new('ShaderNodeTexImage')
        image.image = bpy.data.images.load(str((work/(name+'.png')).resolve()))
        tree.links.new(image.outputs[0], shader.inputs['Base Color'])
        if bump:
            detail = tree.nodes.new('ShaderNodeBump')
            detail.inputs['Strength'].default_value = .38
            detail.inputs['Distance'].default_value = bump
            tree.links.new(image.outputs[0], detail.inputs['Height'])
            tree.links.new(detail.outputs[0], shader.inputs['Normal'])
    return mat

ceramic = finish('Enamel','eeeadd',.08,.27)
limestone = finish('Bone','deddd1',.14,.34)
graphite = finish('Powder coat','373d3b',.63,.33)
rubber = finish('Grip','242727',0,.63)
hard = finish('Anodized','606863',.83,.25)
chrome = finish('Chrome','d4d6cf',.93,.18)
alloy = finish('Brushed','acada4',.84,.3)
dark = finish('Inset','151b18',.23,.4)
green = finish('Olive','748742',.42,.26)
moss = finish('Moss','43542b',.18,.4)
gold = finish('Brass','ca9457',.78,.23)

assembly = 'hand'
objects = {}
def obj(data):
    ob = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(ob)
    if assembly: objects.setdefault(assembly, []).append(ob)
    return ob

def mesh(verts, faces, mat, smooth=True):
    data = bpy.data.meshes.new(mat.name)
    data.from_pydata(verts, [], faces)
    data.materials.append(mat)
    data.update()
    if smooth:
        for f in data.polygons: f.use_smooth = True
    return obj(data)

def unit(t): return V(t).normalized()

def axes(start, end, out=Z):
    u = unit(V(end)-V(start))
    v = unit(u.cross(out))
    return u, v, unit(v.cross(u))

def tube(points, radius, mat):
    curve = bpy.data.curves.new(mat.name, 'CURVE')
    curve.dimensions='3D'
    curve.resolution_u = 6
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    curve.use_fill_caps = True
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(len(points)-1)
    for p, pos in zip(spline.bezier_points,points):
        p.co = pos
        p.handle_left_type = p.handle_right_type = 'AUTO'
    curve.materials.append(mat)
    return obj(curve)

# Loft closed rounded sections along an orthogonal frame. Section = distance,
# half-height, half-width and optional offset in each cross-sectional direction.
def loft(base, frame, rings, mat, exponent=1, n=48):
    u,v,w = frame
    verts,faces=[],[]
    def sp(x): return m.copysign(abs(x)**exponent,x)
    for i,ring in enumerate(rings):
        t,h,d,dy,dz = (list(ring)+[0,0])[:5]
        for j in range(n):
            theta = j*m.tau/n
            verts.append(base + u*t + v*(dy+h*sp(m.cos(theta))) + w*(dz+d*sp(m.sin(theta))))
            if i:
                prev = (i-1)*n+j
                nxt = (i-1)*n+(j+1)%n
                faces.append((prev,prev+n,nxt+n,nxt))
    if u.cross(v).dot(w)>0: faces = [f[::-1] for f in faces]
    mesh(verts,faces,mat)
    # Cap separately to avoid shading over a hard edge.
    base_ids=list(range(n))
    if u.cross(v).dot(w)>0: base_ids.reverse()
    mesh(verts[:n]+verts[-n:], [base_ids, [n+j for j in reversed(base_ids)]],mat,False)

def drum(base, axis, a, b, r, mat, bevel=.32, n=36):
    u = unit(axis)
    frame = axes(ORIGIN,u,X if abs(u.x)<.8 else Y)
    e = min(bevel, .44*(b-a),r*.39)
    loft(base,frame,[(x,h,h) for x,h in [(a,r-e),(a+e*.25,r-e*.32),(a+e,r),
        (b-e,r),(b-e*.25,r-e*.32),(b,r-e)]],mat,n=n)

def bolt(base, axis, r):
    drum(base,axis,-.25,.06,r,dark,.05,24)
    drum(base,axis,.05,.25,.8*r,alloy,.13,24)
    drum(base,axis,.245,.29,.42*r,dark,.02,6)

def hinge(p, normal, radius, width):
    n = unit(normal)
    drum(p,n,-width,width,radius,graphite,.65)
    for sign in [1,-1]:
        d=n*sign
        drum(p,d,width-.55,width+.25,radius*.91,alloy)
        drum(p,d,width+.24,width+.65,radius*.74,dark,.13)
        drum(p,d,width+.63,width+.99,radius*.61,hard,.11)
        drum(p,d,width+.96,width+1.12,radius*.41,chrome,.08)
        bolt(p+d*(width+1.13),d,radius*.30)

def pin(base, end, a, b, r, mat):
    axis=V(end)-V(base)
    drum(base,axis,axis.length*a,axis.length*b,r,mat)

def finger(nodes, normal, size=1, thumb=False, group=None):
    global assembly
    p, q, r, tip = [V(x) for x in nodes]
    finger_id = 'thumb' if thumb else 'index' if p.x == 95 else 'hand'
    sign = -1 if thumb else 1
    normal=unit(normal)
    for i,(a,b) in enumerate([(p,q),(q,r),(r,tip)]):
        assembly = group or (finger_id if i == 0 or finger_id == 'hand' else finger_id+'-tip')
        u,v,w=axes(a,b,normal)
        v*=sign
        length=(b-a).length
        s=size*(1-.082*i)
        # Exposed structural spine and a pair of flexor lines.
        pin(a,b,.02,.78 if i==2 else .96,5.6*s,hard)
        for side in (-1,1):
            if i<2:
                tube([a-v*6.1*s+w*(side*3.35*s),a+u*length*.47-v*6.9*s+w*(side*3.35*s),
                      b-v*5.45*s+w*(side*3.25*s)],s*.78,rubber)
                pin(a+w*(side*4.9*s)-v*4.0*s,b+w*(side*4.9*s)-v*4*s,.16,.84,.65*s,gold)
        if i<2:
            rings=[(.04,2.4,4.1,4.15),(.085,4,6.0,4.05),(.20,5.0,7.0,3.55),
                   (.33,5.7,7.4,2.55),(.68,5.4,6.7,2.52),(.81,4.3,6.5,3.25),(.94,2.5,5.5,4.3),(.97,1.3,4.3,4.25)]
            loft(a,(u,v,w),[(t*length,h*s,d*s,dy*s) for t,h,d,dy in rings],ceramic,.64)
            for side in (-1,1):
                n=w*side
                bolt(a+u*(length*.395)+v*(2.5*s)+n*7.33*s,n,s*1.15)
                if not i:
                    for k in range(3):
                        c=a+u*(length*.59+1.9*k)+v*(3.3*s)+n*(6.9*s-.12*k)
                        tube([c-u*.68-v*1.1*s,c+u*.68+v*1.1*s],.34*s,hard)
        else:
            # One soft finger pad wraps the distal link, underneath the ceramic nail.
            rings=[(.08,4.1,4.6,-.7),(.23,6.35,6.4,-1.15),(.48,6.5,6.65,-1.3),
                   (.76,6.15,6.18,-1.44),(.88,5.18,5.42,-1.32),(.967,3.4,3.7,-1.1),(1,1.2,1.7,-.62)]
            loft(a,(u,v,w),[(t*length,h*s,d*s,dy*s) for t,h,d,dy in rings],rubber,.88)
            rings=[(.06,1.6,4.4,4.6),(.23,3.9,6.8,4.2),(.62,3.77,6.97,3.65),
                   (.77,3.25,6.38,3.48),(.89,2.42,5.5,2.95),(.955,1.54,3.46,2.27),(.98,.52,2,1.73)]
            loft(a,(u,v,w),[(t*length,h*s,d*s,dy*s) for t,h,d,dy in rings],ceramic,.73)
            for t in range(6):
                center = a+u*length*(.49+.053*t)
                tube([center-v*7.25*s, center-v*6.0*s+w*4*s,center-v*3.6*s+w*6.4*s],.17*s,graphite)
            bolt(a+u*length*.4+v*3.2*s+w*6.88*s,w,.93*s)
    for point,rad,depth in [(p,9.8,8.6),(q,8,7.47),(r,6.65,6.93)]:
        assembly = group or (finger_id if point != r or finger_id == 'hand' else finger_id+'-tip')
        hinge(point,normal,rad*size,depth*size)
    assembly = 'hand'

def fingers(articulate=False):
    # Three folded fingers behind the precision grip.
    finger([(102,17,-22),(60,29,-31),(42,-1,-34),(54,-24,-31)],(-.12,.28,1),1.04,group="middle" if articulate else None)
    finger([(107,6,-40),(74,6,-52),(58,-18,-53),(73,-38,-44)],(-.13,.36,1),.96,group="ring" if articulate else None)
    finger([(117,-9,-55),(93,-15,-64),(81,-36,-62),(97,-48,-57)],(-.14,.32,1),.80,group="little" if articulate else None)
    finger([(95,30,-3),(57,52,-4),(30,34,-2),(6.45,10.5,.5)],(-.07,.16,1))
    finger([(93,-35,10),(56,-42,13),(25,-32,7),(-6.15,-16,1)],(.03,-.23,1),1.22,True)

def palm():
    base=V((151,-41,-23))
    u=unit((1,-.61,0))
    v=Quaternion(u,m.radians(-27))@V((-u.y,u.x,0))
    w=u.cross(v)
    frame=(u,v,w)
    def pt(x,y,z): return base+u*x+v*y+w*z
    loft(base,frame,[(-73,12,28),(-65,19,36),(-53,21,39),(-28,23,35),(-4,22,31),(3,20,27)],graphite,.7)
    # Impact bumpers protect the knuckle row. Gaps show the linkage below.
    for i,p in enumerate([(95,30,-3),(102,17,-22),(107,6,-40),(117,-9,-55)]):
        a=V(p)
        b=pt(-40,7,29-i*19.4)
        if (b-a).length>1:
            pin(a,b,.02,.94,8,hard)
            pin(a,b,.34,.86,9.2,limestone)
            pin(a,b,.44,.53,9.32,graphite)
    loft(base,frame,[(-69,1,27,17),(-64,4,35,17),(-54,7,39.9,17),(-45,9,40,16.6),
                  (-22,10,36,17),(-7,9,32,17),(-4,5,30,17),(-3.8,4.2,30,17)],ceramic,.56)
    loft(base,frame,[(-65,2,26,-16),(-55,5,35,-17),(-37,7,36,-17),(-14,6,32,-17),(-5,4,29,-17)],hard,.64)
    # Arcing internal tension cables from the thumb and finger mechanisms.
    anchor=V((93,-35,10))
    pin(anchor,pt(-25,-7,25),0,1,11.3,alloy)
    for i in range(4):
        tube([pt(-63,11,32-i*2),pt(-54,4,39-i*2),pt(-31,-1.1*i,37-i),pt(-9,3-i*3,30-i)],
             1.03,gold if i==1 else rubber)
    for i in range(3):
        tube([anchor+V((0,4*i,7.2)),pt(-52,-17+2*i,35),pt(-28,-15+i*2,36),pt(-10,-7+i*2,31)],
             1.48,hard if i!=1 else green)
    loft(base,frame,[(-58,2.6,1.9,-6,39),(-48,6.4,3,-8,39),(-35,8.6,4,-9,37),
                  (-18,10,5,-9,33),(-10,7,4.7,-9,31),(-9,5.5,3.2,-10,31)],ceramic,.56)
    loft(base,frame,[(-14.8,6,1.5,3,34),(-14,9,3,3,34),(-9,10,3.5,3,32),(-4,8,2.6,3,30)],graphite,.5)
    for i in range(3):
        tube([pt(-14,1+2*i,37),pt(-8,1+2*i,35.5)],.57,alloy)
    # A small maker's mark on the thumb cover.
    fontpath=Path('/usr/share/fonts/truetype/noto/NotoSerifDisplay-Italic.ttf')
    lettering=bpy.data.curves.new('Monogram','FONT')
    if fontpath.exists():
        lettering.font=bpy.data.fonts.load(str(fontpath))
    lettering.body='sl.'
    lettering.size=17
    lettering.align_x='CENTER'
    lettering.align_y='CENTER'
    lettering.materials.append(moss)
    stamp=obj(lettering)
    stamp.location=pt(-31,-9,40.85)
    stamp.rotation_euler=Matrix((unit(u-.16*w),v,unit(w+.16*u))).transposed().to_euler()
    # Palm pads and recessed ribs.
    loft(base,frame,[(-68,1,23,-18),(-56,4.5,32,-21),(-27,5,31,-22),(-10,3,25,-21)],rubber,.7)
    for i in range(7):
        x=-51+i*4
        tube([pt(x,-25.1-i*.21,-26),pt(x,-25.8-i*.21,0),pt(x,-25.1-i*.21,23)],.52,graphite)
    for p in [pt(-52,17,40),pt(-17,17,35),pt(-43,-8,41.3),pt(-19,-10,38.4)]:
        bolt(p,unit(w+.1*u),1.5)
    for i in range(5):
        tube([pt(-43+i*3.45,14.7,40-i*.5),pt(-40+i*3.45,18.9,39.4-i*.5)],.79,graphite)

    # Concentric forearm shells, flutes, coupler and chamfered locking rings.
    a=V((149,-40,-23))
    b=unit((1,-.20,-.09))
    for s,e,r,material in [
        (-11,13,24,graphite),(-6,0,27.35,hard),(-5,-2,28.1,alloy),
        (1,4,25,chrome),(5,8,26.8,graphite),(8,10,27,chrome),
        (10,15,27.8,hard),(15,18,29,dark),(18,20,29.2,alloy),
        (20,26,30,green),(26,28,30,graphite),(28,112,30,ceramic),
        (31,31.6,30.1,limestone),(87,89,30.2,green)]:
        drum(a,b,s,e,r,material,.55,72)
    for i in range(30):
        n=Quaternion(b,m.tau*i/30)@unit(b.cross(Y))
        tube([a+11*b+n*27.7,a+14*b+n*27.7],.56,alloy)
        if i%5==0: bolt(a+23*b+n*30,n,1.38)

def shuttle(orient=None):
    materials={}
    if orient is None: orient=Quaternion(Z,m.radians(51))@Quaternion(X,m.radians(12))
    for part in json.loads((work/'shuttle.json').read_text()):
        name=part['name']
        if name not in materials:
            materials[name]=finish(name,part['color'],0,.63,part['texture'],.75 if name=='Shuttle cork' else .26)
        pos=part['pos']
        points=[orient@V(pos[i:i+3]) for i in range(0,len(pos),3)]
        idx=part['idx']
        ob=mesh(points,[idx[i:i+3] for i in range(0,len(idx),3)],materials[name])
        if part['texture']:
            layer=ob.data.uv_layers.new()
            for loop in ob.data.loops:
                j=2*loop.vertex_index
                layer.data[loop.index].uv=part['uv'][j:j+2]

def light(pos,width,height,power,color):
    lamp=bpy.data.lights.new('Softbox','AREA')
    lamp.shape='RECTANGLE'
    lamp.size=width
    lamp.size_y=height
    lamp.energy=power
    lamp.color=color
    source=obj(lamp)
    source.location=pos
    source.rotation_euler=(target-source.location).to_track_quat('-Z','Y').to_euler()

def setup():
    scene.render.engine='CYCLES'
    if not args.cpu:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX','CUDA'):
            try:
                prefs.compute_device_type=kind
                prefs.refresh_devices()
                if any(d.type==kind for d in prefs.devices):
                    scene.cycles.device='GPU'
                    for d in prefs.devices: d.use=d.type==kind
                    break
            except TypeError: pass
    scene.render.use_persistent_data=True
    scene.cycles.samples=args.samples
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=3
    scene.render.resolution_x=args.width
    scene.render.resolution_y=round(args.width*2/3)
    scene.render.resolution_percentage=100
    scene.render.film_transparent=True
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.world=bpy.data.worlds.new('Daylight')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.31,.33,.29,1)
    light((-114,231,168),230,150,1310000,(1,.955,.848))
    light((196,133,-138),220,49,1050000,(1,.99,.92))
    light((95,-116,124),215,42,308000,(.86,.92,1))
    light((-208,2,-46),66,178,400000,(1,.98,.92))
    camera=obj(bpy.data.cameras.new('Portrait lens'))
    camera.data.type='ORTHO'
    camera.data.ortho_scale=269
    camera.data.clip_end=2000
    scene.camera=camera
    return camera

def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def pivot(anchor,axis,degrees):
    center=Matrix.Translation(V(anchor))
    return center @ Quaternion(unit(axis),m.radians(degrees)).to_matrix().to_4x4() @ center.inverted()

def release(frame):
    # A short slow-motion study. Model units are mm, simulation time in seconds.
    # Hand and shuttle share the same velocity until the finger pads separate.
    t=(frame-30)/120
    start=max(0,t+.106)
    v=V((-299,55,0))
    arm=v*(.5*start**2/.106) if t<0 else v*(.053+.047*(1-m.exp(-t/.047)))
    shift=v*(.5*start**2/.106) if t<0 else v*(.053+t)-Y*(.5*9810*t*t)
    open_by=smooth((t+.023)/.105)
    thumb=pivot((93,-35,10),(.03,-.23,1),14*open_by)
    index=pivot((95,30,-3),(-.07,.16,1),-4*open_by)
    rig={'hand':Matrix.Identity(4),'thumb':thumb,'index':index,
         'thumb-tip':thumb@pivot((56,-42,13),(.03,-.23,1),16*open_by),
         'index-tip':index@pivot((57,52,-4),(-.07,.16,1),-18*open_by)}
    # Spin about the approximate centre of mass, 18 mm up the shuttle's axis.
    cork=Matrix.Translation(shift)@pivot((-14,11,3),Z,-110*max(0,t))
    for key,group in objects.items():
        transform=cork if key=='cork' else Matrix.Translation(arm)@rig[key]
        for part in group: part.matrix_world=transform@initial[part]
    return shift

target=V((46,-3,0))
if __name__ == "__main__":
    assembly=None
    camera=setup()
    assembly="cork"
    shuttle()
    assembly="hand"
    fingers()
    palm()
    bpy.context.view_layer.update()
    initial={obj:obj.matrix_world.copy() for group in objects.values() for obj in group}
    for frame in args.frames:
        angle=frame/24
        offset=ORIGIN
        if args.release:
            shift=release(frame)
            angle=(-10+18*smooth(frame/36))/24
            offset=V((shift.x*.92,shift.y*.045,0))
        swivel=Quaternion(unit((1,-.31,0)),m.radians(35*angle-2))@Quaternion(Y,m.radians(-14*angle))
        camera.rotation_euler=swivel.to_euler()
        camera.location=swivel@(Z*600+target-Y*max(0,angle)*8)+offset
        name='test' if args.preview else 'release' if args.release else 'view'
        scene.render.filepath=str((work/f'{name}{frame:+03d}.png').resolve())
        bpy.ops.render.render(write_still=True)
