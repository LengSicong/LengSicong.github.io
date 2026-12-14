"""A toss, a return and a catch. Millimetres; the camera plays at 48 fps."""
import math as m
import bpy
from mathutils import Vector as V, Quaternion, Matrix
import render as r
from render import X, Y, Z, args, scene, pivot, work
import racquet

# Hermite curves in screen time allow velocity matching into and out of flight.
def path(f, *points):
    if f <= points[0][0]: return V(points[0][1])
    for (a,p,*dp),(b,q,*dq) in zip(points,points[1:]):
        if f <= b:
            t=(f-a)/(b-a)
            delta=(V(q)-V(p))*r.smooth(t)
            if dp: delta+=V(dp[0])*((b-a)*t*(1-t)**2)
            if dq: delta-=V(dq[0])*((b-a)*t**2*(1-t))
            return V(p)+delta
    return V(points[-1][1])

def rot(axis,theta): return Quaternion(axis,m.radians(theta))
def mat(point,q): return Matrix.Translation(point)@q.to_matrix().to_4x4()
def attitude(z,x,y): return rot(Z,z)@rot(X,x)@rot(Y,y)

# The two ballistic arcs meet at the string bed. All positions in flight
# describe the mass centre; the cork is offset and rotates around it.
SEND, HIT, CATCH, END = 58,112,198,288
g = 9810
T1,T2=.208,.272
dt1,dt2=T1/(HIT-SEND),T2/(CATCH-HIT)
v1,v2=V((-680,740,-42)),V((682,1535,50))
def arc(start,v,t): return start+v*t-Y*(.5*g*t*t)
impulse=v2-(v1-Y*(g*T1))
normal=impulse.normalized()
head=Y.rotation_difference(normal)
tilt=m.degrees(m.atan2(-normal.x,normal.y))
zero=attitude(69,3,0)
throw,receive=V((-15,0,0)),V((0,0,0))
w1,w2=attitude(-11,-4,0),attitude(-6,6,0)
p1=throw+(w1@zero)@Y*18
strike=arc(p1,v1,T1)
p2=arc(strike,v2,T2)
receive=p2-(w2@zero)@Y*18
bed=strike-normal*(18+13.74)

from sharpa_wave import Wave
import numpy as np
hand=Wave()
# Fit the two tactile pads against the cork cap in the palm frame.
PINCH=V((67.006719,37.226359,137.918491))
basis=Matrix((-Y,Z,-X)).transposed()
offset=(attitude(-46,19,-16).to_matrix()@basis).to_4x4()@Matrix.Translation(-PINCH)
q0=np.array([1.303043,.129211,.139584,.006387,.391599,
             -.029996,-.155549,1.341961,.421044,
             1.13,-.04,1.28,.92,1.23,0,1.26,.97,.09,1.32,.08,1.30,.94])

def grasp(f,i,t):
    q=q0.copy()
    q[:5]+=np.array([-.09,-.119,-.25,.12,-.152])*t
    q[5:9]+=np.array([-.082,.07,-.43,-.26])*i
    for n,k in enumerate([9,13,18]):
        flex,_=path(f-2*n,(17,(0,0)),(41,(-.09,0)),(80,(.77,0)),(135,(.23,0)),
                  (176,(.65,0)),(209,(-.08,0)),(252,(.09,0)),(277,(0,0)))
        q[k:k+4]-=np.array([.32,0,.42,.28])*flex*(1-.12*n)
    assert np.all(q>=hand.model.jnt_range[:,0]) and np.all(q<=hand.model.jnt_range[:,1])
    T=hand.forward(q)
    # The additional arm is keyed around the centre of the wrist ball.
    bend,roll=path(f,(0,(0,0)),(41,(-6,-2)),(72,(10,6)),(139,(-6,-6)),
                   (180,(6,0)),(213,(-4,4)),(260,(1,0)),(END,(0,0)))
    T[-1]=pivot((0,0,-22),Y,bend)@pivot((0,0,-22),X,roll)
    return {k:offset@matrix for k,matrix in T.items()}

def studio():
    for light in scene.objects:
        if light.type=='LIGHT':
            light.data.energy*=.86
            if light.location.x>0: light.data.color=(.81,.89,1.)
            if light.location.x<0 and light.location.y>0: light.data.color=(1,.975,.951)
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.165,.185,.22,1)

def pose(f):
    # Ease into the toss, then retract to clear the returning feather skirt.
    pos=path(f,(0,(0,0,0)),(15,(1,3,3),(.2,0,.2)),(39,(19,-35,8)),
             (SEND,throw,(-3.0,2.72,-.18)),(66,(-28,9,-2)),
             (106,(29,-13,-15),(1.16,-.75,-.35)),(138,(70,-35,-23)),
             (171,(58,13,-6),(-1.7,2,.6)),(191,receive+V((-6,20,0)),(.08,-2,0)),
             (CATCH,receive,(2.0,-3.6,.15)),(210,receive+V((15,-24,3))),
             (244,(-7,6,11),(-.1,.08,0)),(END,(0,0,0)))
    wrist=attitude(*path(f,(0,(0,0,0)),(38,(11,16,-4)),
                         (SEND,(-11,-4,0),(-1.2,-.5,.2)),(78,(-18,-17,6)),
                         (123,(12,15,9),(.45,.65,0)),(150,(17,34,7)),
                         (183,(-10,13,-8)),(CATCH,(-6,6,0),(.6,-.45,.4)),
                         (214,(3,-2,5)),(246,(-4,2,-2)),(END,(0,0,0))))
    if f<=SEND or f>=CATCH:
        ball=mat(pos,wrist@zero)
    else:
        if f<=HIT:
            mass=arc(p1,v1,(f-SEND)*dt1)
        else:
            mass=arc(strike,v2,(f-HIT)*dt2)
        # Allow the shuttle to tumble following the impulse. Fade out the
        # rotation at the catch so the same pair of fingers can close on it.
        ang=path(f,(SEND,(58,-1,0),(-1.2,-.5,.2)),(HIT,(tilt,1.7,32),(-1.7,0,1)),
                 (133,(-121,8,67),(-5.45,.4,2)),(162,(-260,20,139),(-4,0,2.5)),
                 (184,(-298,8,176),(-.45,-.4,1)),(CATCH,(-297,9,180),(.6,0,0)))
        orientation=attitude(*ang)
        if f>180:
            orientation=orientation.slerp(w2@zero@rot(Y,180),r.smooth((f-180)/18))
        ball=mat(mass-orientation@Y*18,orientation)
    spread=path(f,(SEND-1,(0,0)),(70,(1,.78),(.02,.03)),(85,(1.18,1.05)),
                (135,(.48,.6)),(178,(1.04,1.14)),(187,(.78,.82),(-.045,-.034)),
                (CATCH,(0,0)))
    i,t=spread
    joints=grasp(f,i,t)
    arm=mat(pos,wrist)
    # The strings rise through contact and decelerate before exiting.
    rp=path(f,(50,(-47,-340,-50)),(88,bed+V((-15,-49,-10)),(-.3,3,.7)),
            (HIT,bed,(1.17,1.68,.14)),(133,bed+V((26,23,1))),
            (171,(-22,-310,-50)))
    rz,rx,ry=path(f,(53,(9,9,-143)),(HIT,(0,0,-155),(-.31,-.15,-.2)),
                  (133,(-7,4,-158)),(176,(21,-16,-135)))
    racket=head@attitude(rz,rx,ry)
    return {**{k:arm@v for k,v in joints.items()},'cork':ball,'racquet':mat(rp,racket)}

def lens(f):
    x,y,w=path(f,(0,(45,-15,276)),(16,(42,-13,281),(-.49,-.2,1.1)),
        (55,(-53,-9,424),(-1.76,.20,3.7)),(82,(-88,-8,470),(-.26,-.07,.16)),
        (HIT,(-78,-10,472),(.44,.23,.2)),(149,(-53,16,482),(1.1,1.38,0)),
        (175,(-22,44,440),(1.1,.06,-3.8)),(201,(11,5,338),(1.4,-2.5,-2.35)),
        (215,(28,-23,308),(.85,0,-1)),(250,(39,-10,277)),(END,(45,-15,276)))
    pitch,yaw=path(f,(0,(0,0)),(48,(-8,-6)),(114,(-26,-6)),(177,(-9,-11)),
        (212,(5,1)),(252,(-12,7)),(END,(0,0)))
    swivel=rot(r.unit((1,-.31,0)),pitch)@rot(Y,yaw)
    return mat(swivel@(Z*700+V((x,y,0))),swivel),w

def build():
    r.assembly=None
    cam=r.setup()
    studio()
    r.assembly='cork'
    r.shuttle(Quaternion())
    hand.build(articulated=True)
    r.assembly='racquet'
    racquet.make(r)
    # One persistent mesh per moving link; no topology changes during playback.
    rigs=hand.parts.copy()
    for key,parts in r.objects.items():
        for part in parts: part.select_set(True)
        bpy.context.view_layer.objects.active=parts[0]
        if any(p.type=='CURVE' for p in parts): bpy.ops.object.convert(target='MESH')
        bpy.ops.object.join()
        rigs[key]=bpy.context.active_object
        rigs[key].name=key
        rigs[key].select_set(False)
    return cam,rigs

if __name__=='__main__':
    dest=work/('v8/flight' if args.preview else 'flight')
    dest.mkdir(exist_ok=True)
    camera,rig=build()
    if scene.cycles.device=='GPU':
        scene.cycles.denoiser='OPTIX'
    scene.render.image_settings.compression=8
    # Centred short shutter, including the camera move. Sample both sides
    # of every contact so the impulse never blurs into the string bed.
    scene.render.use_motion_blur=True
    scene.render.motion_blur_shutter=.37
    for ob in [camera,*rig.values()]:
        ob.rotation_mode='QUATERNION'
    def key(ob,matrix,f):
        q=matrix.to_quaternion()
        if ob.rotation_quaternion.dot(q)<0: q.negate()
        ob.rotation_quaternion=q
        ob.location=matrix.translation
        for channel in ('location','rotation_quaternion'):
            ob.keyframe_insert(data_path=channel,frame=f)
    for f in range(-1,END+2):
        instant=f%END
        view,camera.data.ortho_scale=lens(instant)
        key(camera,view,f)
        camera.data.keyframe_insert(data_path='ortho_scale',frame=f)
        for group,matrix in pose(instant).items(): key(rig[group],matrix,f)
    for action in bpy.data.actions:
        for curve in action.fcurves:
            for point in curve.keyframe_points: point.interpolation='LINEAR'
    for frame in args.frames:
        scene.frame_set(frame)
        scene.render.filepath=str((dest/f'{frame:03d}.png').resolve())
        bpy.ops.render.render(write_still=True)
