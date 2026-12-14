"""Sharpa Wave W01. Pose the original visual geometry with MuJoCo.
Rendered finishes and the forearm adapter are specific to this illustration.
"""
import os
from pathlib import Path
import bpy
import mujoco as mj
import numpy as np
from mathutils import Matrix,Vector as V
import render as r

MODEL=Path('work/v8/right/right_sharpa_wave.xml')

def satin(name,color,metal,rough,grain=.018):
    mat=r.finish(name,color,metal,rough)
    tree=mat.node_tree
    tex=tree.nodes.new('ShaderNodeTexCoord')
    n=tree.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value=4.2
    n.inputs['Detail'].default_value=2.1
    tree.links.new(tex.outputs['Object'],n.inputs['Vector'])
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=grain
    bump.inputs['Strength'].default_value=.28
    tree.links.new(n.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'],tree.nodes['Principled BSDF'].inputs['Normal'])
    return mat

class Wave:
    def __init__(self):
        self.model=mj.MjModel.from_xml_path(str(MODEL))
        self.data=mj.MjData(self.model)
        self.visual=list(map(int,np.where(self.model.geom_group==1)[0]))
        self.parts={}
        self.articulated=False

    def build(self,style='graphite',articulated=False):
        body=satin('Anodised aluminium','d4d8dc',.73,.335)
        skin=satin('Tactile skin','9da5ad',.23,.43,.05)
        trim=satin('Joint trim','394047',.78,.24)
        light=r.finish('Indicator','afbed6',.23,.23)
        socket=satin('Socket','d8d6d0',.36,.28)
        nail=satin('Sensor window','535d69',.45,.25)
        pad=satin('Grip pad','858d99',.17,.39,.075)
        knuckle=satin('Hardened steel','a8a7a4',.92,.24)
        materials=[body,skin,trim,light,socket,nail,pad,knuckle,pad,nail,nail,pad,pad,nail]
        self.materials=materials
        self.articulated=articulated
        self.paint(style)
        original=r.assembly
        r.assembly=None
        m=self.model
        for i in self.visual:
            idx=int(m.geom_dataid[i])
            start=m.mesh_vertadr[idx]
            a=m.mesh_faceadr[idx]
            b=a+m.mesh_facenum[idx]
            verts=m.mesh_vert[start:start+m.mesh_vertnum[idx]]*1000
            faces=m.mesh_face[a:b]
            mat=materials[m.geom_matid[i]] if m.geom_matid[i]>=0 else (pad if i==36 else nail)
            part=r.mesh(verts.tolist(),faces.tolist(),mat)
            part.name=m.mesh(idx).name
            # Preserve the separate per-corner normals of the official USD export.
            if m.mesh_normalnum[idx]:
                normals=m.mesh_normal[m.mesh_normaladr[idx]+m.mesh_facenormal[a:b].reshape(-1)]
                part.data.normals_split_custom_set(normals.tolist())
            self.parts[i]=part
        # A ball coupling, concentric flanges and a tapered ceramic forearm
        # continue beyond the boundary of the product model at wrist z=0.
        r.assembly='coupler'
        axis=-r.Z
        base=r.ORIGIN
        collar=satin('Ceramic forearm','e2e0dc',.12,.325)
        core=r.finish('Elastomer','1f242a',.1,.4)
        for z0,z1,radius,material,bevel in [
            (-.55,2,31.5,trim,.44),(1.75,4,32.5,knuckle,.58),
            (3.9,13,33.3,collar,1.4),(12.45,14,31.7,body,.5),
            (13.5,15.3,29.5,trim,.4),(34,38.5,28,knuckle,.55)]:
            if articulated and z0==34:
                self.parts[-2]=self._join('coupler','Palm flange')
            r.drum(base,axis,z0,z1,radius,material,bevel,96)
        r.loft(base,(axis,r.X,r.Y),[(z,r0,r0) for z,r0 in
               [(9,17.2),(14,20.5),(15.5,21.4),(19,22.8),(23,23.35),(28,23.3),(31,22.9),
                (37.8,21.1)]],core,n=96)
        r.loft(base,(axis,r.X,r.Y),[(z,h,h) for z,h in
               [(37.8,26.5),(38.1,28.5),(39,30.1),(41,31.2),(47,31.9),(63,32.5),
                (106,34.25),(170,37.7),(242,38.5),(340,39)]],collar,n=96)
        self.parts[-1]=self._join('coupler','Wrist and arm')
        r.assembly=original
        return self

    @staticmethod
    def _join(group,title):
        parts=r.objects.pop(group)
        bpy.ops.object.select_all(action='DESELECT')
        for ob in parts: ob.select_set(True)
        bpy.context.view_layer.objects.active=parts[0]
        bpy.ops.object.join()
        ob=bpy.context.active_object
        ob.name=title
        ob.select_set(False)
        return ob

    def paint(self,style):
        colors={
            'satin':[('d3d8e1',.75,.33),('9ba6b5',.32,.43),('848f9f',.24,.36)],
            'pearl':[('edece6',.26,.29),('b3b7b2',.31,.43),('777e82',.16,.42)],
            'graphite':[('676d74',.73,.30),('32373e',.18,.42),('202226',.04,.49)]
        }
        for i,(color,metal,rough) in zip([0,1,6],colors[style]):
            node=self.materials[i].node_tree.nodes['Principled BSDF']
            node.inputs['Base Color'].default_value=r.linear(color)
            node.inputs['Metallic'].default_value=metal
            node.inputs['Roughness'].default_value=rough

    def forward(self,q):
        self.data.qpos[:]=q
        mj.mj_fwdPosition(self.model,self.data)
        links={-1:Matrix.Identity(4)}
        if self.articulated: links[-2]=Matrix.Identity(4)
        for i in self.visual:
            p=Matrix(self.data.geom_xmat[i].reshape(3,3)).to_4x4()
            p.translation=V(self.data.geom_xpos[i]*1000)
            links[i]=p
        return links
