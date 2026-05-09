"""
Build a textured, framed artwork as glTF (.glb) using Blender headless.

Usage:
  blender -b -P pipeline/generate_framed_art.py -- \\
      --image=path/to/art.jpg \\
      --width=60 --height=80 \\
      --frame_depth=3 --frame_width=4 \\
      --frame_color=#2a1c10 \\
      --output=assets/sample.glb

Dimensions are centimetres of the printed artwork (the visible image area).
The frame is added around it.
"""

import argparse
import math
import os
import sys

import bpy

CM_TO_M = 0.01


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--image", required=True)
    p.add_argument("--width", type=float, required=True, help="Artwork width in cm")
    p.add_argument("--height", type=float, required=True, help="Artwork height in cm")
    p.add_argument("--frame_width", type=float, default=4.0, help="Frame border width in cm")
    p.add_argument("--frame_depth", type=float, default=3.0, help="Frame depth (off-wall) in cm")
    p.add_argument("--frame_color", default="#2a1c10", help="Hex frame color")
    p.add_argument("--output", required=True)
    return p.parse_args(argv)


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.textures):
        for item in list(block):
            block.remove(item)


def make_artwork_plane(image_path, w_m, h_m):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    plane = bpy.context.active_object
    plane.name = "Artwork"
    plane.scale = (w_m, h_m, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # Rotate so the front face points along +Y (toward viewer / away from wall).
    plane.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    mat = bpy.data.materials.new(name="ArtworkMat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Specular IOR Level"].default_value = 0.2 if "Specular IOR Level" in bsdf.inputs else 0.2

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.abspath(image_path))
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    plane.data.materials.append(mat)
    return plane


def make_frame(w_m, h_m, frame_w_m, frame_d_m, color_rgba):
    inner_w, inner_h = w_m, h_m
    outer_w = inner_w + 2 * frame_w_m
    outer_h = inner_h + 2 * frame_w_m

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -frame_d_m / 2, 0))
    outer = bpy.context.active_object
    outer.scale = (outer_w, frame_d_m, outer_h)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -frame_d_m / 2, 0))
    inner = bpy.context.active_object
    inner.scale = (inner_w, frame_d_m * 1.05, inner_h)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    bool_mod = outer.modifiers.new("CutInner", "BOOLEAN")
    bool_mod.operation = "DIFFERENCE"
    bool_mod.object = inner
    bpy.context.view_layer.objects.active = outer
    bpy.ops.object.modifier_apply(modifier=bool_mod.name)
    bpy.data.objects.remove(inner, do_unlink=True)

    outer.name = "Frame"

    mat = bpy.data.materials.new(name="FrameMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color_rgba
    bsdf.inputs["Roughness"].default_value = 0.5
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = 0.1
    outer.data.materials.append(mat)
    return outer


def export_glb(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.abspath(path),
        export_format="GLB",
        export_apply=True,
    )


def export_usdz(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.wm.usd_export(filepath=os.path.abspath(path))


def main():
    args = parse_args()
    reset_scene()

    w_m = args.width * CM_TO_M
    h_m = args.height * CM_TO_M
    fw_m = args.frame_width * CM_TO_M
    fd_m = args.frame_depth * CM_TO_M

    make_artwork_plane(args.image, w_m, h_m)
    make_frame(w_m, h_m, fw_m, fd_m, hex_to_rgb(args.frame_color))

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.join() if len(bpy.context.selected_objects) > 1 else None

    export_glb(args.output)
    print(f"[ok] wrote {args.output}")

    usdz_path = os.path.splitext(args.output)[0] + ".usdz"
    try:
        export_usdz(usdz_path)
        print(f"[ok] wrote {usdz_path}")
    except Exception as e:
        print(f"[warn] USDZ export failed: {e}")
        print(f"[warn] iOS AR will not work until {usdz_path} exists.")


if __name__ == "__main__":
    main()
