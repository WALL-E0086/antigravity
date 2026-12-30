"""Fast CLI geometry probe for Rifle1219.blend (replaces ad-hoc inline python-expr).

Usage (Blender background mode):
    E:\\blender\\blender.exe --background --python scripts/hk437_probe.py -- --bbox 437.009 Ring
    E:\\blender\\blender.exe --background --python scripts/hk437_probe.py -- --islands 437.009
    E:\\blender\\blender.exe --background --python scripts/hk437_probe.py -- --slice-yz 256 -15 -32 24 14 437.009 Ring@180 StockFB@180
    E:\\blender\\blender.exe --background --python scripts/hk437_probe.py -- --overlap 437.009 Ring@180
"""

import argparse
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hk437_lib as lib


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser(description="HK437 fast Blender geometry probe")
    p.add_argument("--blend", default=None, help="Override .blend path (defaults to Rifle1219.blend)")
    p.add_argument("--bbox", nargs="+", help="Print world bbox (mm), verts, faces, nm for objects (supports NAME@DEG)")
    p.add_argument("--islands", help="Print loose islands & per-island nm counts for an object")
    p.add_argument("--slice-yz", nargs="+", help="X Y_MAX Y_MIN Z_MAX Z_MIN OBJ1 [OBJ2...] (supports NAME@DEG)")
    p.add_argument("--overlap", nargs=2, help="Check BVH tri-pair overlap between OBJ_A and OBJ_B (supports NAME@DEG)")
    return p.parse_args(argv)


def resolve_obj_spec(spec):
    if "@" in spec:
        name, deg_str = spec.rsplit("@", 1)
        xf = lib.stock_fold_xf(float(deg_str))
    else:
        name, xf = spec, None
    assert name in bpy.data.objects, f"Object '{name}' not found in blend!"
    return bpy.data.objects[name], xf


def main():
    args = parse_args()
    lib.open_baseline(args.blend)

    if args.bbox:
        for spec in args.bbox:
            obj, xf = resolve_obj_spec(spec)
            M = (xf @ obj.matrix_world) if xf else obj.matrix_world
            ps = [(M @ v.co) * 1000.0 for v in obj.data.vertices]
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            nm = sum(1 for e in bm.edges if not e.is_manifold)
            bm.free()
            print(
                f"{spec:28s}: X=[{min(p.x for p in ps):6.2f},{max(p.x for p in ps):6.2f}] "
                f"Y=[{min(p.y for p in ps):6.2f},{max(p.y for p in ps):6.2f}] "
                f"Z=[{min(p.z for p in ps):6.2f},{max(p.z for p in ps):6.2f}] "
                f"V={len(ps)} nm={nm}"
            )

    if args.islands:
        obj, _ = resolve_obj_spec(args.islands)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        visited = set()
        idx = 0
        for f in bm.faces:
            if f.index in visited:
                continue
            stack, comp = [f], []
            visited.add(f.index)
            while stack:
                cf = stack.pop()
                comp.append(cf)
                for e in cf.edges:
                    for nf in e.link_faces:
                        if nf.index not in visited:
                            visited.add(nf.index)
                            stack.append(nf)
            pts = [v.co * 1000.0 for cf in comp for v in cf.verts]
            edges = {e for cf in comp for e in cf.edges}
            nm = sum(1 for e in edges if not e.is_manifold)
            print(
                f"  isl {idx}: F={len(comp):5d} nm={nm:2d} "
                f"X=[{min(p.x for p in pts):.1f},{max(p.x for p in pts):.1f}] "
                f"Y=[{min(p.y for p in pts):.1f},{max(p.y for p in pts):.1f}] "
                f"Z=[{min(p.z for p in pts):.1f},{max(p.z for p in pts):.1f}]"
            )
            idx += 1
        bm.free()

    if args.slice_yz:
        x_mm, y_max, y_min, z_max, z_min = map(float, args.slice_yz[:5])
        specs = args.slice_yz[5:]
        symbols = "ABCDEFGHIJKLMN"
        labeled = []
        print("Legend:", ", ".join(f"{symbols[i]}={s}" for i, s in enumerate(specs)))
        for i, spec in enumerate(specs):
            obj, xf = resolve_obj_spec(spec)
            labeled.append((symbols[i], lib.bvh_from_obj(obj, xf)))
        lib.print_ascii_slice_yz(labeled, x_mm, y_min, y_max, z_min, z_max)

    if args.overlap:
        oa, xfa = resolve_obj_spec(args.overlap[0])
        ob, xfb = resolve_obj_spec(args.overlap[1])
        hits = lib.check_overlap(oa, ob, xfa, xfb)
        print(f"OVERLAP {args.overlap[0]} <-> {args.overlap[1]}: {hits} tri pairs")


if __name__ == "__main__":
    main()
