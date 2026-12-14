"""Engraved plate. Draw the same projected meshes as the first frame of the film."""
from flight import args, bpy, build, pose, scene, work, V
from orbit import orbit
from render import linear

def hatch(material, tone, pigment='32362a'):
    tree=material.node_tree
    nodes=tree.nodes
    def new(name):
        return nodes.new('ShaderNode'+name)
    def bind(node,index,value):
        socket=node.inputs[index]
        if isinstance(value,bpy.types.NodeSocket): tree.links.new(value,socket)
        else: socket.default_value=value
    def op(kind,a,b,limit=False):
        n=new('Math')
        n.operation=kind
        n.use_clamp=limit
        bind(n,0,a)
        bind(n,1,b)
        return n.outputs[0]
    def dot(a,b):
        n=new('VectorMath')
        n.operation='DOT_PRODUCT'
        bind(n,0,a)
        bind(n,1,b)
        return n.outputs['Value']
    def scale(a,b): return op('MULTIPLY',a,b)
    def add(a,b): return op('ADD',a,b)
    geo=new('NewGeometry')
    p=geo.outputs['Position']
    n=geo.outputs['Normal']
    def noise(freq):
        node=new('TexNoise')
        bind(node,'Scale',freq)
        bind(node,'Vector',p)
        return node.outputs[0]
    tooth=noise(3.8)
    ao=new('AmbientOcclusion')
    ao.samples=8
    bind(ao,'Distance',19)
    front=dot(n,V((-.34,.74,.61)).normalized())
    shadow=add(add(.62, tone),add(scale(front,-.32),scale(ao.outputs['AO'],-.37)))
    density=op('ADD',shadow,scale(add(tooth,-.5),.48),True)
    def stroke(v,delay):
        phase=add(dot(p,v),scale(noise(.32),1.52))
        line=op('PINGPONG',phase,1)
        return op('LESS_THAN',line,add(scale(density,1.24),-delay))
    cross=stroke((2.7,-1.55,.065),.15)
    main=stroke((1.58,2.94,.09),.49)
    darkness=op('ADD',scale(density,.55),add(scale(cross,.41),scale(main,.28)),True)
    # Follow each feather's own UVs. Branching lines meet on its shaft.
    if material.name=='White feather':
        uv=new('TexCoord').outputs['UV']
        width=op('ABSOLUTE',add(dot(uv,(1,0,0)),-.5),0)
        length=dot(uv,(0,1,0))
        phase=add(length,scale(width,add(-.27,scale(width,-.6))))
        groove=op('PINGPONG',add(scale(phase,100),scale(tooth,.89)),1)
        barbs=op('LESS_THAN',groove,.24)
        spine=op('LESS_THAN',width,.017)
        darkness=op('ADD',darkness,add(scale(spine,.49),scale(barbs,.38)),True)
    elif material.name=='Shuttle cork':
        darkness=op('ADD',darkness,scale(op('LESS_THAN',noise(.94),.36),.48),True)
    tint=new('MixRGB')
    bind(tint,0,darkness)
    bind(tint,1,(1,1,1,1))
    bind(tint,2,linear(pigment))
    emission=new('Emission')
    bind(emission,0,tint.outputs[0])
    bind(nodes['Material Output'],'Surface',emission.outputs[0])

if __name__=='__main__':
    cam,rig=build()
    rig['racquet'].hide_render=True
    cam.matrix_world,cam.data.ortho_scale=orbit(-10)
    for k,T in pose(0).items(): rig[k].matrix_world=T
    shades={'Elastomer':.68, 'Joint trim':.44, 'Sensor window':.4,
            'Grip pad':.24, 'Hardened steel':.38, 'Tactile skin':.17,
            'Shuttle cork':.03, 'White feather':-.11, 'Cotton twine':-.1, 'Ivory shaft':-.08}
    for mat in set(m for ob in rig.values() for m in ob.data.materials):
        if 'olive' in mat.name.lower(): hatch(mat,.72,'59682e')
        else: hatch(mat,shades.get(mat.name,0))
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.cycles.use_denoising=False
    scene.render.use_freestyle=True
    settings=bpy.context.view_layer.freestyle_settings
    lines=settings.linesets[0]
    lines.linestyle=bpy.data.linestyles.new('Fine nib')
    lines.select_crease=False
    lines.select_material_boundary=True
    settings.use_smoothness=True
    lines.linestyle.color=linear('33362c')[:3]
    lines.linestyle.thickness=args.width/922
    lines.linestyle.alpha=.95
    scene.render.filepath=str((work/'v8'/'wave-ink.png').resolve())
    bpy.ops.render.render(write_still=True)
