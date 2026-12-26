"""The small parts the fight's scene is built from: easing curves, materials, meshes and lights."""

from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Quaternion, Vector


def smooth(value: float) -> float:
    value = max(0.0, min(1.0, value))

    return value * value * (3 - 2 * value)


def ramp(t: float,
         start: float,
         end: float) -> float:

    return smooth((t - start) / (end - start))


def turn(x: float = 0.0,
         y: float = 0.0,
         z: float = 0.0) -> Quaternion:

    return (Quaternion((0, 0, 1), math.radians(z)) @ Quaternion((0, 1, 0), math.radians(y))
            @ Quaternion((1, 0, 0), math.radians(x)))


def make_material(name: str,
                  colour: tuple,
                  rough: float = 0.8,
                  emit: float = 0.0,
                  alpha: float = 1.0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    node = material.node_tree.nodes["Principled BSDF"]
    node.inputs["Base Color"].default_value = (*colour, 1)
    node.inputs["Roughness"].default_value = rough
    node.inputs["Alpha"].default_value = alpha
    if emit:
        node.inputs["Emission Color"].default_value = (*colour, 1)
        node.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        material.surface_render_method = "BLENDED"

    return material


def link_object(obj):
    bpy.context.scene.collection.objects.link(obj)

    return obj


def copy_shape(shape,
               size: float = 1.0,
               parent=None):
    """Give me another object of the same mesh, so hundreds of drops cost one mesh."""

    obj = link_object(bpy.data.objects.new(shape.name, shape.data))
    obj.scale = (size,) * 3
    obj.parent = parent

    return obj


def make_mesh_object(name: str,
                     material,
                     build):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    build(bm)
    data = bpy.data.meshes.new(name)
    bm.to_mesh(data)
    bm.free()
    data.materials.append(material)

    return link_object(bpy.data.objects.new(name, data))


def make_box(place: tuple,
             size: tuple,
             material,
             bevel: float = 0.02,
             uv_size: float = 2.0):
    def build(bm):
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        layer = bm.loops.layers.uv.active
        for face in bm.faces:
            face.normal_update()
            normal = face.normal
            for loop in face.loops:
                co = loop.vert.co + Vector(place)
                if abs(normal.z) > 0.5:
                    loop[layer].uv = (co.x / uv_size, co.y / uv_size)
                elif abs(normal.y) > 0.5:
                    loop[layer].uv = (co.x / uv_size, co.z / uv_size)
                else:
                    loop[layer].uv = (co.y / uv_size, co.z / uv_size)

    obj = make_mesh_object(name="box", material=material, build=build)
    obj.location = place
    if bevel:
        obj.modifiers.new("bevel", "BEVEL").width = bevel

    return obj


def make_ball(radius: float,
              material,
              stretch: tuple = (1, 1, 1),
              detail: int = 2):
    def build(bm):
        bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=radius)
        bmesh.ops.scale(bm, vec=stretch, verts=bm.verts)

    obj = make_mesh_object(name="ball", material=material, build=build)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


def make_light(kind: str,
               energy: float,
               colour: tuple,
               place: tuple,
               aim_at: tuple,
               size: float | None = None,
               angle: float | None = None):
    data = bpy.data.lights.new(kind, kind)
    data.energy = energy
    data.color = colour
    if size:
        data.size = size
    if angle:
        data.spot_size = math.radians(angle)
        data.spot_blend = 0.6
        data.shadow_soft_size = 0.12
    obj = link_object(bpy.data.objects.new(kind, data))
    obj.location = place
    aim_light(light=obj, aim_at=aim_at)

    return obj


def aim_light(light,
              aim_at: tuple) -> None:
    light.rotation_euler = (Vector(aim_at) - light.location).to_track_quat("-Z", "Y").to_euler()
