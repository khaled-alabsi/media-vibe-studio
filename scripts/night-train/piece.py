"""Draw the thing of one role for a window of the night train's opening.

    Blender -b -P piece.py -- <name of a thing in role_things.THINGS> <picture.png>

saves it cut out, on a clear ground, seen and lit as it is in the window. A role with no thing yet gets a function of its own in
`role_things.py`: a real object built of solid parts, never a flat shape.
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import role_things  # noqa: E402
import train_parts as parts  # noqa: E402

PICTURE_PX = 1200                # the picture's side; the page cuts off the clear edge by itself
VIEW_METRES = 2.0                # what the picture shows of the window, from side to side
EYE = (0.09, -7.6, 2.55)         # where the opening's camera stands once the train has stopped


def set_up_picture(path):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = scene.render.resolution_y = PICTURE_PX
    scene.render.film_transparent = True
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    scene.render.filepath = str(Path(path).resolve())
    scene.eevee.taa_render_samples = 128
    scene.eevee.use_raytracing = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    return scene


def set_warm_room():
    """Give metal the lit compartment to mirror: warm above, dark wood below."""
    world = bpy.data.worlds.new("compartment")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    where, apart, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(where.outputs["Generated"], apart.inputs["Vector"])
    links.new(apart.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[0].position = (0.46, 0.27, 0.14, 1), 0.0
    ramp.color_ramp.elements[1].color, ramp.color_ramp.elements[1].position = (1.0, 0.66, 0.38, 1), 0.7
    links.new(ramp.outputs["Color"], nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = 1.1


def add_front_light():
    """Add the large warm surface behind the viewer that the opening has too: without it gold mirrors only the dark."""
    from mathutils import Vector

    light = bpy.data.lights.new("front", "AREA")
    light.energy, light.color, light.size, light.shape = 420, (1.0, 0.80, 0.58), 5, "DISK"
    thing = bpy.data.objects.new("front", light)
    bpy.context.collection.objects.link(thing)
    thing.location = (2.5, -9.5, 4.4)
    thing.rotation_euler = (Vector((0, role_things.THING_Y, 2.7)) - thing.location).to_track_quat("-Z", "Y").to_euler()


def add_eye():
    from mathutils import Vector

    low = role_things.WINDOW[1]
    aim = Vector((0, role_things.THING_Y, low + VIEW_METRES * 0.45))
    way = aim - Vector(EYE)
    camera = bpy.data.cameras.new("eye")
    camera.sensor_width, camera.lens = 36, 36 * way.length / VIEW_METRES
    thing = bpy.data.objects.new("eye", camera)
    bpy.context.collection.objects.link(thing)
    thing.location, thing.rotation_euler = EYE, way.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = thing


def main():
    name, path = sys.argv[sys.argv.index("--") + 1:]
    if name not in role_things.THINGS:
        raise SystemExit(f"no thing is called {name}; there are: {', '.join(role_things.THINGS)}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    set_up_picture(path)
    set_warm_room()
    add_front_light()
    stand = parts.make_vehicle("stand")
    role_things.THINGS[name](stand, role_things.list_role_materials(), 0, role_things.THING_Y, role_things.WINDOW[1])
    parts.close_vehicle(stand)
    role_things.add_compartment_lights(stand, 0)
    add_eye()
    bpy.ops.render.render(write_still=True)
    print(f"{name}: {path}", flush=True)


main()
