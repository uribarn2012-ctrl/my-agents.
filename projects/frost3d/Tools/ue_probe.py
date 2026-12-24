import unreal, json
out = {}
t = unreal.AssetImportTask()
t.filename = r"C:\Frost3D\Generated\test_axes.glb"
t.destination_path = "/Game/_Probe"
t.automated = True; t.save = True; t.replace_existing = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
out["imported"] = list(t.imported_object_paths)
for p in t.imported_object_paths:
    a = unreal.load_asset(p)
    if isinstance(a, unreal.StaticMesh):
        b = a.get_bounding_box()
        out["bounds"] = [b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z]
        out["slots"] = [str(m.material_slot_name) for m in a.static_materials]
skm = unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple')
out["manny_slots"] = [str(m.material_slot_name) for m in skm.materials]
skel = skm.skeleton
pose = unreal.AnimPoseExtensions.get_reference_pose(skel)
names = unreal.AnimPoseExtensions.get_bone_names(pose)
bones = {}
for n in names:
    s = str(n)
    if any(k in s for k in ("index", "middle", "ring", "pinky", "thumb", "twist", "corrective", "ik_", "interaction", "center_of_mass", "weapon")):
        continue
    w = unreal.AnimPoseExtensions.get_bone_pose(pose, n, unreal.AnimPoseSpaces.WORLD)
    l = unreal.AnimPoseExtensions.get_bone_pose(pose, n, unreal.AnimPoseSpaces.LOCAL)
    q = w.rotation
    bones[s] = {"w": [round(w.translation.x,2), round(w.translation.y,2), round(w.translation.z,2)],
                "wq": [round(q.x,4), round(q.y,4), round(q.z,4), round(q.w,4)],
                "l": [round(l.translation.x,2), round(l.translation.y,2), round(l.translation.z,2)]}
out["bones"] = bones
b = skm.get_bounds()
out["manny_bounds"] = [b.origin.x, b.origin.y, b.origin.z, b.box_extent.x, b.box_extent.y, b.box_extent.z]
pa = skm.physics_asset
out["physics_asset"] = pa.get_path_name() if pa else None
open(r"C:\Frost3D\Generated\probe.json", "w").write(json.dumps(out, indent=1))
