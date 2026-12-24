extends SceneTree
# raw/*.bin -> addons/figures867/mesh/*.res     usage: godot --headless -s tools/build_meshes.gd -- name name ...
const OUT="res://addons/figures867/mesh/"
var raw=ProjectSettings.globalize_path("res://").path_join("../raw/")
func load_raw(n):
	var j=JSON.parse_string(FileAccess.get_file_as_string(raw+n+".json"));var f=FileAccess.open(raw+n+".bin",FileAccess.READ);var o={"meta":j.meta}
	for k in j.arrays:
		var a=j.arrays[k];f.seek(int(a[0]));var b=f.get_buffer(int(a[1]));o[k]=b.to_float32_array() if a[2]=="f" else b.to_int32_array();o[k+"_shape"]=a[3]
	return o
func v3(a,from,n):
	var o=PackedVector3Array();o.resize(n);var p=from*3
	for i in n:o[i]=Vector3(a[p],a[p+1],a[p+2]);p+=3
	return o
func mesh(n):
	var r=load_raw(n);var m=ArrayMesh.new();var morphs=r.meta.get("morphs",[]);var nv=int(r.v_shape[1]) if r.v_shape.size()==3 else int(r.v_shape[0])
	m.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_NORMALIZED
	for k in morphs:m.add_blend_shape(k)
	var a=[];a.resize(Mesh.ARRAY_MAX);a[Mesh.ARRAY_VERTEX]=v3(r.v,0,nv);a[Mesh.ARRAY_NORMAL]=v3(r.n,0,nv)
	var uv=PackedVector2Array();uv.resize(nv)
	for i in nv:uv[i]=Vector2(r.uv[i*2],r.uv[i*2+1])
	a[Mesh.ARRAY_TEX_UV]=uv
	if r.has("uv2"):
		var u2=PackedVector2Array();u2.resize(nv)
		for i in nv:u2[i]=Vector2(r.uv2[i*2],r.uv2[i*2+1])
		a[Mesh.ARRAY_TEX_UV2]=u2
	var idx=r.idx
	for i in range(0,idx.size(),3):var t=idx[i+1];idx[i+1]=idx[i+2];idx[i+2]=t
	a[Mesh.ARRAY_INDEX]=idx
	if r.has("bi"):a[Mesh.ARRAY_BONES]=r.bi;a[Mesh.ARRAY_WEIGHTS]=r.bw
	var flags=0
	if r.has("tan"):a[Mesh.ARRAY_TANGENT]=r.tan
	if r.has("col"):
		var c=PackedColorArray();c.resize(nv)
		for i in nv:c[i]=Color(r.col[i*4],r.col[i*4+1],r.col[i*4+2],r.col[i*4+3])
		a[Mesh.ARRAY_COLOR]=c
	if r.has("c0"):a[Mesh.ARRAY_CUSTOM0]=r.c0;flags|=Mesh.ARRAY_CUSTOM_RGBA_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
	if r.has("c1"):a[Mesh.ARRAY_CUSTOM1]=r.c1;flags|=Mesh.ARRAY_CUSTOM_RGBA_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT
	var bs=[]
	for i in morphs.size():bs.append([v3(r.v,(i+1)*nv,nv),v3(r.n,(i+1)*nv,nv),null])
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,bs,{},flags)
	for k in r.meta:if k!="morphs":m.set_meta(k,r.meta[k])
	ResourceSaver.save(m,OUT+n+".res",ResourceSaver.FLAG_COMPRESS)
func rig(n):
	# bones + joint deltas + region deltas (half float texture array used by hair, beard and headgear)
	var r=load_raw(n);var res=load("res://addons/figures867/rig.gd").new();var nb=r.meta.bones.size()
	res.bones=PackedStringArray(r.meta.bones);res.parents=PackedInt32Array(r.meta.parents);res.morphs=PackedStringArray(r.meta.morphs)
	res.joints=v3(r.j,0,nb);res.joint_delta=v3(r.j,nb,nb*r.meta.morphs.size());res.region=r.region;res.region_base=v3(r.rbase,0,r.region.size())
	var W=80;var H=int(ceil(r.region.size()/float(W)));var ims=[];var nr=r.region.size()
	for i in r.meta.morphs.size():
		var f=PackedFloat32Array();f.resize(W*H*4)
		for k in nr:
			var p=(i*nr+k)*3;f[k*4]=r.delta[p];f[k*4+1]=r.delta[p+1];f[k*4+2]=r.delta[p+2]
		var im=Image.create_from_data(W,H,false,Image.FORMAT_RGBAF,f.to_byte_array());im.convert(Image.FORMAT_RGBAH);ims.append(im)
	res.region_images.assign(ims)
	ResourceSaver.save(res,OUT+n+".res",ResourceSaver.FLAG_COMPRESS)
func _init():
	for n in OS.get_cmdline_user_args():
		if n.begins_with("rig"):rig(n)
		else:mesh(n)
		print("built ",n)
	quit()
