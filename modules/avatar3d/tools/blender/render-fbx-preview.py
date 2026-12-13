#!/usr/bin/env python3
"""Render a neutral, read-only preview of an imported FBX character."""
from __future__ import annotations
import argparse
import sys
from pathlib import Path

def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    return parser.parse_args(argv)

def main() -> int:
    args = arguments()
    source = Path(args.input).expanduser().resolve(strict=True)
    output = Path(args.output).expanduser().resolve()
    if source.suffix.lower() != ".fbx" or output.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        raise SystemExit("Input must be FBX and output must be PNG/JPEG.")

    import bpy
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(source), use_anim=False)
    bpy.context.view_layer.update()

    # Blender 5.0's rewritten FBX importer no longer rotates Y-up skeletons
    # into the Z-up scene (Blender 4.5 did); without this correction the
    # preview renders a character lying on its back.
    armature = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
    if armature is not None:
        head = next((b for b in armature.pose.bones if "head" in b.name.lower()), None)
        foot = next((b for b in armature.pose.bones if "foot" in b.name.lower()), None)
        if head is not None and foot is not None:
            head_world = armature.matrix_world @ head.head
            foot_world = armature.matrix_world @ foot.head
            if head_world.z <= foot_world.z:
                from math import pi

                from mathutils import Matrix

                rotation = Matrix.Rotation(pi / 2.0, 4, "X")
                for obj in bpy.context.scene.objects:
                    if obj.parent is None and obj.type in {"ARMATURE", "MESH"}:
                        obj.matrix_world = rotation @ obj.matrix_world
                bpy.context.view_layer.update()

    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not meshes:
        raise RuntimeError("FBX import produced no mesh objects.")

    # Blender 5.0 also keeps the FBX's raw centimeter units; the camera and
    # light constants below assume a meter-scale character, so normalize the
    # import to a 1.7-unit (meter-scale) diagonal before framing it.
    raw_corners = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    raw_min = Vector(tuple(min(point[i] for point in raw_corners) for i in range(3)))
    raw_max = Vector(tuple(max(point[i] for point in raw_corners) for i in range(3)))
    raw_diagonal = max((raw_max - raw_min).length, 0.1)
    if abs(raw_diagonal - 1.7) > 0.05:
        scale = 1.7 / raw_diagonal
        from mathutils import Matrix

        for obj in bpy.context.scene.objects:
            if obj.parent is None:
                obj.matrix_world = Matrix.Scale(scale, 4) @ obj.matrix_world
        bpy.context.view_layer.update()

    corners = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    minimum = Vector(tuple(min(point[i] for point in corners) for i in range(3)))
    maximum = Vector(tuple(max(point[i] for point in corners) for i in range(3)))
    center = (minimum + maximum) * 0.5
    diagonal = max((maximum - minimum).length, 0.1)

    scene = bpy.context.scene
    camera_data = bpy.data.cameras.new("VEIO Preview Camera")
    camera = bpy.data.objects.new("VEIO Preview Camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = center + Vector((diagonal * 0.9, -diagonal * 1.65, diagonal * 0.72))
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 58
    scene.camera = camera

    def area_light(name, offset, energy, size):
        data = bpy.data.lights.new(name, type="AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset) * diagonal
        obj.rotation_euler = (center - obj.location).to_track_quat("-Z", "Y").to_euler()

    area_light("VEIO Key", (1.8, -2.1, 2.6), 1150, 1.4)
    area_light("VEIO Fill", (-2.0, -1.0, 1.2), 650, 1.8)
    area_light("VEIO Rim", (0.2, 1.9, 1.7), 900, 1.2)

    world = bpy.data.worlds.new("VEIO Preview World")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background:
        background.inputs["Color"].default_value = (0.012, 0.022, 0.04, 1.0)
        background.inputs["Strength"].default_value = 0.35
    scene.world = world

    # Blender 4.5 names the realtime engine EEVEE_NEXT; Blender 5.0 merged it
    # back as BLENDER_EEVEE. Headless hosts without a GPU/OpenGL context fall
    # back to a CPU Cycles render instead of failing the preview entirely.
    scene.render.engine = "BLENDER_EEVEE" if bpy.app.version >= (5, 0, 0) else "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG" if output.suffix.lower() == ".png" else "JPEG"
    scene.render.film_transparent = False
    scene.render.filepath = str(output)
    scene.render.image_settings.color_mode = "RGBA" if output.suffix.lower() == ".png" else "RGB"
    scene.view_settings.view_transform = "AgX"
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 32
        bpy.ops.render.render(write_still=True)
    if not output.is_file() or output.stat().st_size < 10_000:
        raise RuntimeError("Preview render did not create a non-empty image.")
    print(f"Preview saved: {output} ({output.stat().st_size} bytes)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
