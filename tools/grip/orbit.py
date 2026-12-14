"""Render orbit samples sharing the exact lens and first pose with the film."""
from math import cos, pi
from flight import args, bpy, build, pose, rot, scene, work, X,Y,Z,V,mat

def orbit(i):
    t=(i+10)/34 if i>=-10 else (i+10)/24
    swivel=rot(X,31*t)@rot(Y,-25*t)
    return mat(swivel@(Z*700+V((45,-15,0))),swivel),276+9*t*t

if __name__=='__main__':
    cam,rig=build()
    if scene.cycles.device=='GPU':
        scene.cycles.denoiser='OPTIX'
    scene.render.image_settings.compression=9
    for k,transform in pose(0).items(): rig[k].matrix_world=transform
    (work/'orbit').mkdir(exist_ok=True)
    for angle in args.frames:
        position=-10+16*(1-cos(pi*angle/60)) if args.preview else angle
        cam.matrix_world,cam.data.ortho_scale=orbit(position)
        path=work/'orbit'/f'{angle:03d}.png' if args.preview else work/f'view{angle:+03d}.png'
        scene.render.filepath=str(path.resolve())
        bpy.ops.render.render(write_still=True)
