"""
FROST 3D - headless Unreal build step.
Imports the generated meshes / textures / sounds, builds all materials (HLSL Custom nodes) and creates the level L_Frost.
Run:  UnrealEditor-Cmd.exe C:/Frost3D/Frost3D.uproject -run=pythonscript -script=C:/Frost3D/Tools/ue_build.py -unattended -nop4 -nosplash -nullrhi
Optional env FROST_STEPS = comma list of: tex,mesh,audio,mat,assign,level   (default: all)
"""
import os
import unreal

ROOT = r"C:\Frost3D"
GEN = os.path.join(ROOT, "Generated")
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
STEPS = [s.strip() for s in os.environ.get("FROST_STEPS", "tex,mesh,audio,mat,assign,level").split(",") if s.strip()]
MAT = "/Game/Frost/Materials"


def log(*a):
    unreal.log_warning("FROSTPY " + " ".join(str(x) for x in a))


def subsystem(cls):
    try:
        return unreal.get_editor_subsystem(cls)
    except Exception:
        return None


def lod_settings_get(sm):
    ses = subsystem(unreal.StaticMeshEditorSubsystem)
    if ses:
        return ses.get_lod_build_settings(sm, 0)
    return unreal.EditorStaticMeshLibrary.get_lod_build_settings(sm, 0)


def lod_settings_set(sm, bs):
    ses = subsystem(unreal.StaticMeshEditorSubsystem)
    if ses:
        return ses.set_lod_build_settings(sm, 0, bs)
    return unreal.EditorStaticMeshLibrary.set_lod_build_settings(sm, 0, bs)


def import_files(files, dest):
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        t.filename = f
        t.destination_path = dest
        t.automated = True
        t.save = False
        t.replace_existing = True
        tasks.append(t)
    AT.import_asset_tasks(tasks)
    out = []
    for t in tasks:
        out += [str(p) for p in t.imported_object_paths]
    return out


# ----------------------------------------------------------------------------------------------- textures
LINEAR = {"T_SnowD", "T_SastrugiD", "T_RockD", "T_NeedleD", "T_BarkD", "T_FabricD", "T_Macro", "T_Sparkle", "T_Puff"}


def step_tex():
    if EAL.does_directory_exist("/Game/_Probe"):
        EAL.delete_directory("/Game/_Probe")
    d = os.path.join(GEN, "Textures")
    files = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".png")]
    paths = import_files(files, "/Game/Frost/Textures")
    log("textures imported", len(paths), paths[:3])
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0]
        tex = unreal.load_asset(f"/Game/Frost/Textures/{name}")
        if not tex:
            log("MISSING texture", name)
            continue
        tex.set_editor_property("srgb", name not in LINEAR)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
        if name.startswith("T_Banner") or name == "T_SkiTop":
            tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
            tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        EAL.save_loaded_asset(tex)


# ----------------------------------------------------------------------------------------------- meshes
NANITE = ("SM_Terrain", "SM_Spruce", "SM_Rock")


def step_mesh():
    files = sorted(f for f in os.listdir(GEN) if f.startswith("SM_") and f.endswith(".glb"))
    only = os.environ.get("FROST_MESHES")
    if only:
        files = [f for f in files if any(f.startswith(o) for o in only.split(","))]
    for f in files:
        name = os.path.splitext(f)[0]
        final = f"/Game/Frost/Meshes/{name}"
        tmp = f"/Game/Frost/_Import/{name}"
        if EAL.does_asset_exist(final):
            EAL.delete_asset(final)
        paths = import_files([os.path.join(GEN, f)], tmp)
        sm = None
        for p in paths:
            a = unreal.load_asset(p)
            if isinstance(a, unreal.StaticMesh):
                sm = a
        if not sm:
            log("MESH IMPORT FAILED", name, paths)
            continue
        if not EAL.rename_asset(sm.get_path_name(), final):
            log("rename failed", name)
        sm = unreal.load_asset(final)
        # build settings: keep our normals, no lightmap UV generation (it would overwrite UV1), full precision UVs
        bs = lod_settings_get(sm)
        bs.set_editor_property("generate_lightmap_u_vs", False)
        bs.set_editor_property("recompute_normals", False)
        bs.set_editor_property("recompute_tangents", True)
        bs.set_editor_property("use_full_precision_u_vs", True)
        if name.startswith("SM_Spruce"):
            bs.set_editor_property("generate_distance_field_as_if_two_sided", True)
        lod_settings_set(sm, bs)
        ns = sm.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", name.startswith(NANITE))
        if name.startswith("SM_Terrain_D"):
            # complex collision is built from the fallback mesh: keep it at full detail
            for prop, val in (("fallback_target", getattr(unreal.NaniteFallbackTarget, "PERCENT_TRIANGLES", None)),
                              ("fallback_percent_triangles", 1.0), ("fallback_relative_error", 0.0)):
                try:
                    if val is not None:
                        ns.set_editor_property(prop, val)
                except Exception as e:
                    log("nanite prop n/a", prop, e)
        sm.set_editor_property("nanite_settings", ns)
        if name.startswith("SM_Terrain_D"):
            body = sm.get_editor_property("body_setup")
            if body:
                body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            else:
                log("no body setup on", name)
        EAL.save_loaded_asset(sm)
        log("mesh", name, "slots", [str(m.material_slot_name) for m in sm.static_materials])
    if EAL.does_directory_exist("/Game/Frost/_Import"):
        EAL.delete_directory("/Game/Frost/_Import")


# ----------------------------------------------------------------------------------------------- audio
def step_audio():
    d = os.path.join(GEN, "Audio")
    files = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".wav")]
    paths = import_files(files, "/Game/Frost/Audio")
    log("audio imported", paths)
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0]
        s = unreal.load_asset(f"/Game/Frost/Audio/{name}")
        if not s:
            log("MISSING sound", name)
            continue
        s.set_editor_property("looping", name in ("S_Wind", "S_Carve"))
        EAL.save_loaded_asset(s)


# ----------------------------------------------------------------------------------------------- material helpers
F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
MP = unreal.MaterialProperty


def new_material(name):
    path = f"{MAT}/{name}"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    return AT.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())


def node(m, cls, x=-800, y=0):
    return MEL.create_material_expression(m, cls, x, y)


def tex_node(m, tex, x, y):
    e = node(m, unreal.MaterialExpressionTextureObject, x, y)
    t = unreal.load_asset(f"/Game/Frost/Textures/{tex}")
    e.set_editor_property("texture", t)
    srgb = t.get_editor_property("srgb")
    e.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if srgb else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    return e


def source(m, kind, x, y, arg=None):
    """Common input nodes by short name."""
    if kind == "WP":
        return node(m, unreal.MaterialExpressionWorldPosition, x, y)
    if kind == "VN":
        return node(m, unreal.MaterialExpressionVertexNormalWS, x, y)
    if kind in ("VC", "VCA"):
        return node(m, unreal.MaterialExpressionVertexColor, x, y)
    if kind == "CAM":
        return node(m, unreal.MaterialExpressionCameraPositionWS, x, y)
    if kind == "SUN":
        return node(m, unreal.MaterialExpressionSkyAtmosphereLightDirection, x, y)
    if kind == "UV":
        e = node(m, unreal.MaterialExpressionTextureCoordinate, x, y)
        e.set_editor_property("coordinate_index", arg or 0)
        return e
    if kind == "PSP":   # pre-skinned local position (vertex shader only, so interpolate it)
        psp = node(m, unreal.MaterialExpressionPreSkinnedPosition, x - 200, y)
        vi = node(m, unreal.MaterialExpressionVertexInterpolator, x, y)
        MEL.connect_material_expressions(psp, "", vi, "")
        return vi
    if kind == "PIC":   # per instance custom data
        e = node(m, unreal.MaterialExpressionPerInstanceCustomData, x, y)
        e.set_editor_property("data_index", arg or 0)
        return e
    if kind == "EAI":
        return node(m, unreal.MaterialExpressionEyeAdaptationInverse, x, y)
    if kind == "DEPTHFADE":
        e = node(m, unreal.MaterialExpressionDepthFade, x, y)
        e.set_editor_property("fade_distance_default", arg or 40.0)
        return e
    raise ValueError(kind)


def custom_material(name, code, inputs, outputs, setup=None, x=-400):
    """inputs: list of (pin, kind[, arg]) where kind is a source name or 'tex:T_Name'.
       outputs: dict MaterialProperty -> (pin name, type); pin 'return' is the main output."""
    m = new_material(name)
    if setup:
        setup(m)
    c = node(m, unreal.MaterialExpressionCustom, x, 0)
    c.set_editor_property("code", code)
    c.set_editor_property("description", name)
    ret_type = F3
    extra = []
    for prop, (pin, typ) in outputs.items():
        if pin == "return":
            ret_type = typ
        else:
            co = unreal.CustomOutput()
            co.set_editor_property("output_name", pin)
            co.set_editor_property("output_type", typ)
            extra.append(co)
    c.set_editor_property("output_type", ret_type)
    ins = []
    for spec in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", spec[0])
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    c.set_editor_property("additional_outputs", extra)
    y = -600
    for spec in inputs:
        pin, kind = spec[0], spec[1]
        arg = spec[2] if len(spec) > 2 else None
        src = tex_node(m, kind[4:], x - 500, y) if kind.startswith("tex:") else source(m, kind, x - 500, y, arg)
        out_pin = "A" if kind == "VCA" else ""
        if not MEL.connect_material_expressions(src, out_pin, c, pin):
            log("connect failed", name, pin)
        y += 130
    for prop, (pin, typ) in outputs.items():
        out_name = pin if pin != "return" else ("return" if extra else "")
        if not MEL.connect_material_property(c, out_name, prop):
            log("property connect failed", name, pin, prop)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def flags(**kw):
    def f(m):
        for k, v in kw.items():
            m.set_editor_property(k, v)
    return f


def param_material(name, two_sided=False):
    """Simple PBR parent with vector/scalar parameters (gear, props)."""
    m = new_material(name)
    m.set_editor_property("two_sided", two_sided)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    m.set_editor_property("used_with_skeletal_mesh", True)
    bc = node(m, unreal.MaterialExpressionVectorParameter, -600, -200)
    bc.set_editor_property("parameter_name", "BaseColor")
    bc.set_editor_property("default_value", unreal.LinearColor(0.5, 0.5, 0.5, 1))
    MEL.connect_material_property(bc, "", MP.MP_BASE_COLOR)
    for i, (pname, prop, dv) in enumerate([("Roughness", MP.MP_ROUGHNESS, 0.5), ("Metallic", MP.MP_METALLIC, 0.0), ("Specular", MP.MP_SPECULAR, 0.5)]):
        s = node(m, unreal.MaterialExpressionScalarParameter, -600, i * 120)
        s.set_editor_property("parameter_name", pname)
        s.set_editor_property("default_value", dv)
        MEL.connect_material_property(s, "", prop)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def tex_param_material(name, two_sided=False):
    m = new_material(name)
    m.set_editor_property("two_sided", two_sided)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    t = node(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, -200)
    t.set_editor_property("parameter_name", "Tex")
    t.set_editor_property("texture", unreal.load_asset("/Game/Frost/Textures/T_SkiTop"))
    MEL.connect_material_property(t, "RGB", MP.MP_BASE_COLOR)
    for i, (pname, prop, dv) in enumerate([("Roughness", MP.MP_ROUGHNESS, 0.35), ("Specular", MP.MP_SPECULAR, 0.5)]):
        s = node(m, unreal.MaterialExpressionScalarParameter, -600, 100 + i * 120)
        s.set_editor_property("parameter_name", pname)
        s.set_editor_property("default_value", dv)
        MEL.connect_material_property(s, "", prop)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def mi(name, parent, vec=None, scal=None, tex=None):
    path = f"{MAT}/{name}"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    inst = AT.create_asset(name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(inst, parent)
    for k, v in (vec or {}).items():
        MEL.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v))
    for k, v in (scal or {}).items():
        MEL.set_material_instance_scalar_parameter_value(inst, k, v)
    for k, v in (tex or {}).items():
        MEL.set_material_instance_texture_parameter_value(inst, k, unreal.load_asset(f"/Game/Frost/Textures/{v}"))
    MEL.update_material_instance(inst)
    EAL.save_loaded_asset(inst)
    return inst


# ----------------------------------------------------------------------------------------------- HLSL
SNOW_CODE = r"""
float3 P = WP * 0.01;
float dist = length(CAM - WP) * 0.01;
float4 s1 = Texture2DSample(TSnow, TSnowSampler, P.xy / 4.0);
float4 s2 = Texture2DSample(TSnow, TSnowSampler, P.xy / 1.3 + float2(0.37, 0.71));
float4 sa = Texture2DSample(TSast, TSastSampler, P.xy / 7.0);
float4 rk = Texture2DSample(TRockD, TRockDSampler, P.xy / 3.0);
float3 rc = Texture2DSample(TRockC, TRockCSampler, P.xy / 3.0).rgb;
float3 mac = Texture2DSample(TMacro, TMacroSampler, P.xy / 90.0).rgb;
float3 mac2 = Texture2DSample(TMacro, TMacroSampler, P.xy / 17.0).rgb;
float3 N0 = normalize(VN);
float groom = saturate(VC.r);
float steep = saturate((0.70 - N0.z) * 6.0);
float rock = saturate(max(VC.g, steep * 0.9));

float2 g = (s1.rg - 0.5) * 2.0 * 0.9 + (s2.rg - 0.5) * 2.0 * 0.6;
float2 gs = (sa.rg - 0.5) * 2.0 * 1.2;
float fineFade = saturate(1.4 - dist / 45.0);
g = lerp(g * 0.8 + gs, g * 0.45, groom) * lerp(0.55, 1.0, fineFade);

float d = UV1.x;
float ribF = 1.0 / 0.03;
float fw = max(fwidth(d), 1e-5);
float ribFade = saturate(1.0 - fw * ribF * 1.5);
float rib = cos(d * ribF * 6.2831853);
float pan = frac(d / 4.4);
float seam = exp(-pow((pan - 0.5) * 4.4 / 0.07, 2.0)) * sign(pan - 0.5);
float wear = saturate(mac2.g * 1.7 - 0.45);
float cord = groom * saturate(1.0 - wear * 0.8);
float2 Rv = UV2.xy;
Rv = Rv / max(length(Rv), 1e-4);
g += Rv * (rib * ribFade * 0.35 * cord + seam * 0.28 * groom * fineFade);

float3 G3 = float3(g, 0.0);
G3 -= N0 * dot(G3, N0);
float3 Ns = normalize(N0 - G3 * 0.32);
float2 gr = (rk.rg - 0.5) * 2.0;
float3 Gr = float3(gr, 0.0);
Gr -= N0 * dot(Gr, N0);
float3 Nr = normalize(N0 - Gr * 0.9);

float3 snow = float3(0.86, 0.90, 0.965) * lerp(0.92, 1.03, mac.r) * lerp(0.965, 1.0, s1.b);
snow *= lerp(1.0, 0.95, groom * (1.0 - cord * 0.5));
float snowOnRock = saturate((Nr.z - 0.55) * 3.0) * saturate(rk.b * 1.6 - 0.25);
float rockMask = rock * (1.0 - snowOnRock);
float3 rockC = rc * float3(0.80, 0.78, 0.76);
float3 Nf = normalize(lerp(Ns, Nr, rockMask));

float3 V = normalize(CAM - WP);
float3 L = normalize(SUN);
float sp1 = Texture2DSample(TSpark, TSparkSampler, P.xy * 2.3 + V.xy * 0.04).r;
float sp2 = Texture2DSample(TSpark, TSparkSampler, P.xy * 3.1 - V.xy * 0.06 + 0.5).g;
float glint = saturate((sp1 * sp2 - 0.62) * 10.0) * (1.0 - rockMask) * saturate(1.6 - dist / 40.0);
float3 H = normalize(V + L);
float facing = pow(saturate(dot(Nf, H)), 6.0) * saturate(dot(Nf, L) * 3.0);
Emis = float3(1.0, 0.96, 0.88) * glint * facing * 2.2 * EAI;
Rough = lerp(lerp(0.66, 0.52, groom), 0.85, rockMask) * (1.0 - glint * 0.6);
Spec = lerp(0.5, 0.35, rockMask);
Nrm = Nf;
return lerp(snow, rockC, rockMask);
"""

MOUNTAIN_CODE = r"""
float3 P = WP * 0.01;
float3 N0 = normalize(VN);
float3 mac = Texture2DSample(TMacro, TMacroSampler, P.xy / 600.0).rgb;
float3 mac2 = Texture2DSample(TMacro, TMacroSampler, P.xy / 130.0).rgb;
// triplanar-ish rock detail: side projection for cliffs, top projection for gentle slopes
float2 sideUV = abs(N0.x) > abs(N0.y) ? P.yz : P.xz;
float cliff = saturate((0.8 - N0.z) * 3.0);
float4 d1 = lerp(Texture2DSample(TRockD, TRockDSampler, P.xy / 70.0), Texture2DSample(TRockD, TRockDSampler, sideUV / 70.0), cliff);
float4 d2 = lerp(Texture2DSample(TRockD, TRockDSampler, P.xy / 17.0), Texture2DSample(TRockD, TRockDSampler, sideUV / 17.0), cliff);
float3 rc = lerp(Texture2DSample(TRockC, TRockCSampler, P.xy / 45.0).rgb, Texture2DSample(TRockC, TRockCSampler, sideUV / 45.0).rgb, cliff);
float2 g = (d1.rg - 0.5) * 2.0 * 1.1 + (d2.rg - 0.5) * 2.0 * 0.5;
float3 G = abs(N0.x) > abs(N0.y) ? lerp(float3(g, 0), float3(0, g.x, g.y), cliff) : lerp(float3(g, 0), float3(g.x, 0, g.y), cliff);
G -= N0 * dot(G, N0);
float3 Nr = normalize(N0 - G * 0.9);
float3 Ns = normalize(N0 - G * 0.22);
float h = d1.b * 0.6 + d2.b * 0.4;
float rock = saturate(VC.g * 0.8 + saturate((0.74 - Nr.z) * 4.0));
rock = saturate((rock - (1.0 - h) * 0.35 - mac2.b * 0.25) * 3.0);
float forest = saturate(VC.b) * (1.0 - rock);
float3 snow = float3(0.86, 0.90, 0.965) * lerp(0.92, 1.03, mac2.r);
float3 rockC = rc * 0.62 * lerp(0.75, 1.1, mac.g);
float fn = Texture2DSample(TMacro, TMacroSampler, P.xy / 9.0).r;
float fn2 = Texture2DSample(TMacro, TMacroSampler, P.xy / 31.0).g;
float3 forestC = lerp(float3(0.03, 0.05, 0.04), float3(0.55, 0.6, 0.66), saturate(fn * fn2 * 2.6 - 0.75));
float3 base = lerp(snow, rockC, rock);
base = lerp(base, forestC, forest);
Rough = lerp(0.66, 0.85, max(rock, forest));
Nrm = normalize(lerp(Ns, Nr, rock));
return base;
"""

ROCK_CODE = r"""
float3 P = WP * 0.005;
float3 n = normalize(VN);
float3 w = pow(abs(n), 4.0); w /= (w.x + w.y + w.z);
float3 cx = Texture2DSample(TRockC, TRockCSampler, P.yz).rgb;
float3 cy = Texture2DSample(TRockC, TRockCSampler, P.xz).rgb;
float3 cz = Texture2DSample(TRockC, TRockCSampler, P.xy).rgb;
float3 rc = cx * w.x + cy * w.y + cz * w.z;
float4 dx = Texture2DSample(TRockD, TRockDSampler, P.yz);
float4 dy = Texture2DSample(TRockD, TRockDSampler, P.xz);
float4 dz = Texture2DSample(TRockD, TRockDSampler, P.xy);
float3 G = float3(0, dx.r - 0.5, dx.g - 0.5) * 2.0 * w.x + float3(dy.r - 0.5, 0, dy.g - 0.5) * 2.0 * w.y + float3(dz.r - 0.5, dz.g - 0.5, 0) * 2.0 * w.z;
G -= n * dot(G, n);
float3 N = normalize(n - G * 0.9);
float h = dx.b * w.x + dy.b * w.y + dz.b * w.z;
float snowAmt = saturate(VC.r * 1.1 + saturate((N.z - 0.5) * 3.0) * 0.7 - (1.0 - h) * 0.4);
snowAmt = saturate((snowAmt - 0.45) * 4.0);
Rough = lerp(0.82, 0.62, snowAmt);
Nrm = normalize(lerp(N, n, snowAmt * 0.5));
return lerp(rc * 0.78, float3(0.86, 0.9, 0.96), snowAmt);
"""

SPRUCE_CODE = r"""
float4 nd = Texture2DSample(TNeedle, TNeedleSampler, UV0 * float2(2.0, 1.0));
float4 nd2 = Texture2DSample(TNeedle, TNeedleSampler, UV0 * float2(6.1, 3.0) + 0.3);
float2 g = (nd.rg - 0.5) * 2.0 * 1.3 + (nd2.rg - 0.5) * 2.0 * 0.7;
float3 Nt = normalize(float3(-g, 1.0));
float h = nd.b * 0.65 + nd2.b * 0.35;
float3 needle = lerp(float3(0.014, 0.03, 0.02), float3(0.05, 0.085, 0.045), h) * lerp(0.8, 1.15, VC.g);
float snow = saturate(VC.r * 1.3 + (abs(VN.z) - 0.6) * 0.5 - (1.0 - h) * 0.45);
snow = saturate((snow - 0.36) * 3.5);
Rough = lerp(0.78, 0.62, snow);
Nrm = normalize(lerp(Nt, float3(0, 0, 1), snow * 0.55));
return lerp(needle, float3(0.85, 0.89, 0.95), snow);
"""

BARK_CODE = r"""
float4 b = Texture2DSample(TBark, TBarkSampler, UV0);
float2 g = (b.rg - 0.5) * 2.0 * 1.5;
Nrm = normalize(float3(-g, 1.0));
Rough = 0.85;
return float3(0.16, 0.12, 0.09) * lerp(0.5, 1.15, b.b);
"""

# outfit masks use the pre-skinned (reference pose) position of the UE5 Mannequin: +Y forward, +X left, Z up, cm
OUTFIT_CODE = r"""
float3 p = PSP;
float4 f = Texture2DSample(TFab, TFabSampler, UV0 * 6.0);
float2 g = (f.rg - 0.5) * 2.0;
float ax = abs(p.x);
float hands = step(41.0, ax) * step(p.z, 118.0);
float head = step(150.0, p.z) * step(ax, 14.0);
float jacket = step(86.0, p.z) * (1.0 - head) * (1.0 - hands);
float pants = (1.0 - jacket) * (1.0 - head) * (1.0 - hands);
float sleeve = step(21.0, ax);
float shoulder = step(136.0, p.z) * step(9.0, ax);
float panel = saturate(sleeve * step(p.z, 135.0) * step(abs(p.y + 1.0), 4.0) + shoulder);
float piping = (1.0 - step(0.6, abs(p.z - 136.0))) * step(9.0, ax);
float3 orange = float3(0.78, 0.2, 0.035);
float3 navy = float3(0.025, 0.035, 0.065);
float3 jacketC = lerp(orange, navy, panel);
jacketC = lerp(jacketC, float3(0.8, 0.8, 0.8), piping);
float3 pantsC = lerp(float3(0.03, 0.035, 0.05), float3(0.06, 0.065, 0.08), step(40.0, p.z) * step(p.z, 60.0));
float3 glove = float3(0.02, 0.02, 0.022);
float3 balaclava = float3(0.03, 0.03, 0.04);
float3 c = jacketC * jacket + pantsC * pants + glove * hands + balaclava * head;
Rough = jacket * 0.5 + pants * 0.72 + hands * 0.55 + head * 0.8;
Nrm = normalize(float3(-g * (jacket * 0.5 + pants * 0.8 + hands * 0.3 + head * 0.6), 1.0));
return c;
"""

SPRAY_CODE = r"""
// unlit, but in exposed units (EAI = inverse exposure): sunlit powder with cool, thinner edges
float4 t = Texture2DSample(TPuff, TPuffSampler, UV0);
Op = saturate(t.r * A * DF);
return lerp(float3(0.80, 0.85, 0.93), float3(1.08, 1.04, 0.98), saturate(t.r * 1.6)) * EAI;
"""

TRACK_CODE = r"""
float x = (UV0.x - 0.5) * 2.0;
float depth = lerp(0.6, 1.2, VC.r);
float dh = -0.9 * x * exp(-x * x * 2.2) * depth;
Nrm = normalize(float3(dh, 0.0, 1.0));
float edge = 1.0 - smoothstep(0.78, 1.0, abs(x));
float n = Texture2DSample(TSpark, TSparkSampler, UV0 * float2(0.3, 1.7)).b;
OpM = saturate(edge * VA * 1.3 - n * 0.25);
Rough = 0.45;
return float3(0.78, 0.83, 0.915) * (1.0 - 0.10 * exp(-x * x * 4.0));
"""

NET_CODE = r"""
float2 c = frac(UV0 * 1.5);
float2 l = min(c, 1.0 - c);
float ln = 1.0 - smoothstep(0.07, 0.10, min(l.x, l.y));
float border = step(9.9, UV0.y) + step(UV0.y, 0.8);
OpM = saturate(ln + border);
Rough = 0.7;
return lerp(float3(0.9, 0.22, 0.02), float3(0.95, 0.4, 0.05), saturate(border));
"""


def step_mat():
    O = MP.MP_BASE_COLOR
    R, N, S, E = MP.MP_ROUGHNESS, MP.MP_NORMAL, MP.MP_SPECULAR, MP.MP_EMISSIVE_COLOR
    custom_material("M_Snow", SNOW_CODE,
                    [("WP", "WP"), ("VN", "VN"), ("VC", "VC"), ("UV1", "UV", 1), ("UV2", "UV", 2), ("CAM", "CAM"), ("SUN", "SUN"), ("EAI", "EAI"),
                     ("TSnow", "tex:T_SnowD"), ("TSast", "tex:T_SastrugiD"), ("TRockD", "tex:T_RockD"), ("TRockC", "tex:T_RockC"),
                     ("TMacro", "tex:T_Macro"), ("TSpark", "tex:T_Sparkle")],
                    {O: ("return", F3), R: ("Rough", F1), S: ("Spec", F1), N: ("Nrm", F3), E: ("Emis", F3)},
                    flags(tangent_space_normal=False, used_with_nanite=True))
    custom_material("M_Mountain", MOUNTAIN_CODE,
                    [("WP", "WP"), ("VN", "VN"), ("VC", "VC"), ("TMacro", "tex:T_Macro"), ("TRockC", "tex:T_RockC"), ("TRockD", "tex:T_RockD")],
                    {O: ("return", F3), R: ("Rough", F1), N: ("Nrm", F3)},
                    flags(tangent_space_normal=False, used_with_nanite=True))
    custom_material("M_Rock", ROCK_CODE,
                    [("WP", "WP"), ("VN", "VN"), ("VC", "VC"), ("TRockC", "tex:T_RockC"), ("TRockD", "tex:T_RockD")],
                    {O: ("return", F3), R: ("Rough", F1), N: ("Nrm", F3)},
                    flags(tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True))
    custom_material("M_Spruce", SPRUCE_CODE,
                    [("UV0", "UV", 0), ("VN", "VN"), ("VC", "VC"), ("TNeedle", "tex:T_NeedleD")],
                    {O: ("return", F3), R: ("Rough", F1), N: ("Nrm", F3)},
                    flags(used_with_nanite=True, used_with_instanced_static_meshes=True, two_sided=True))
    custom_material("M_Bark", BARK_CODE, [("UV0", "UV", 0), ("TBark", "tex:T_BarkD")],
                    {O: ("return", F3), R: ("Rough", F1), N: ("Nrm", F3)},
                    flags(used_with_nanite=True, used_with_instanced_static_meshes=True))
    for nm in ("M_OutfitTorso", "M_OutfitLegs"):
        custom_material(nm, OUTFIT_CODE, [("PSP", "PSP"), ("UV0", "UV", 0), ("TFab", "tex:T_FabricD")],
                        {O: ("return", F3), R: ("Rough", F1), N: ("Nrm", F3)},
                        flags(used_with_skeletal_mesh=True))
    custom_material("M_Spray", SPRAY_CODE, [("UV0", "UV", 0), ("A", "PIC", 0), ("DF", "DEPTHFADE", 45.0), ("EAI", "EAI"), ("TPuff", "tex:T_Puff")],
                    {E: ("return", F3), MP.MP_OPACITY: ("Op", F1)},
                    flags(blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, used_with_instanced_static_meshes=True,
                          shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True))
    custom_material("M_Track", TRACK_CODE, [("UV0", "UV", 0), ("VC", "VC"), ("VA", "VCA"), ("TSpark", "tex:T_Sparkle")],
                    {O: ("return", F3), R: ("Rough", F1), N: ("Nrm", F3), MP.MP_OPACITY_MASK: ("OpM", F1)},
                    flags(blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True))
    custom_material("M_Net", NET_CODE, [("UV0", "UV", 0)],
                    {O: ("return", F3), R: ("Rough", F1), MP.MP_OPACITY_MASK: ("OpM", F1)},
                    flags(blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True, used_with_instanced_static_meshes=True))

    simple = param_material("M_Simple")
    simple2 = param_material("M_Simple2S", two_sided=True)
    texm = tex_param_material("M_Textured")
    texm2 = tex_param_material("M_Textured2S", two_sided=True)
    table = {
        "MI_SkiBase": ((0.015, 0.015, 0.018, 1), 0.3, 0.0),
        "MI_Binding": ((0.08, 0.085, 0.09, 1), 0.35, 0.7),
        "MI_Boot": ((0.035, 0.037, 0.045, 1), 0.24, 0.0),
        "MI_BootSole": ((0.02, 0.02, 0.02, 1), 0.8, 0.0),
        "MI_BootLiner": ((0.04, 0.04, 0.045, 1), 0.9, 0.0),
        "MI_Buckle": ((0.75, 0.75, 0.78, 1), 0.3, 1.0),
        "MI_Helmet": ((0.86, 0.86, 0.88, 1), 0.16, 0.0),
        "MI_HelmetInner": ((0.02, 0.02, 0.025, 1), 0.9, 0.0),
        "MI_Lens": ((1.0, 0.52, 0.12, 1), 0.04, 1.0),
        "MI_Frame": ((0.015, 0.015, 0.018, 1), 0.45, 0.0),
        "MI_Strap": ((0.6, 0.12, 0.04, 1), 0.8, 0.0),
        "MI_PoleShaft": ((0.55, 0.57, 0.6, 1), 0.28, 1.0),
        "MI_PoleGrip": ((0.02, 0.02, 0.022, 1), 0.6, 0.0),
        "MI_Basket": ((0.03, 0.03, 0.035, 1), 0.5, 0.0),
        "MI_Marker": ((0.75, 0.04, 0.02, 1), 0.4, 0.0),
        "MI_NetPost": ((0.08, 0.08, 0.09, 1), 0.5, 0.3),
        "MI_ArchTube": ((0.7, 0.06, 0.035, 1), 0.42, 0.0),
    }
    for nm, (c, r, mtl) in table.items():
        mi(nm, simple, {"BaseColor": c}, {"Roughness": r, "Metallic": mtl})
    mi("MI_Flag", simple2, {"BaseColor": (0.8, 0.05, 0.02, 1)}, {"Roughness": 0.75})
    mi("MI_SkiTop", texm, tex={"Tex": "T_SkiTop"}, scal={"Roughness": 0.18})
    mi("MI_BannerStart", texm2, tex={"Tex": "T_BannerStart"}, scal={"Roughness": 0.6})
    mi("MI_BannerFinish", texm2, tex={"Tex": "T_BannerFinish"}, scal={"Roughness": 0.6})
    log("materials done")


SLOT_MAP = {
    "Snow": "M_Snow", "Mountain": "M_Mountain", "Rock": "M_Rock", "Spruce": "M_Spruce", "Bark": "M_Bark",
    "SkiTop": "MI_SkiTop", "SkiBase": "MI_SkiBase", "Binding": "MI_Binding", "Boot": "MI_Boot", "BootSole": "MI_BootSole",
    "BootLiner": "MI_BootLiner", "Buckle": "MI_Buckle", "Helmet": "MI_Helmet", "HelmetInner": "MI_HelmetInner",
    "Lens": "MI_Lens", "Frame": "MI_Frame", "Strap": "MI_Strap", "PoleShaft": "MI_PoleShaft", "PoleGrip": "MI_PoleGrip",
    "Basket": "MI_Basket", "Marker": "MI_Marker", "Flag": "MI_Flag", "NetPost": "MI_NetPost", "Net": "M_Net",
    "ArchTube": "MI_ArchTube", "Banner": "MI_BannerFinish", "Spray": "M_Spray",
}


def step_assign():
    for a in EAL.list_assets("/Game/Frost/Meshes", recursive=False):
        sm = unreal.load_asset(a)
        if not isinstance(sm, unreal.StaticMesh):
            continue
        for i, s in enumerate(sm.static_materials):
            slot = str(s.material_slot_name)
            key = slot if slot in SLOT_MAP else next((k for k in SLOT_MAP if slot.lower().startswith(k.lower())), None)
            if not key:
                log("no material for slot", sm.get_name(), slot)
                continue
            sm.set_material(i, unreal.load_asset(f"{MAT}/{SLOT_MAP[key]}"))
        EAL.save_loaded_asset(sm)
    log("assigned")


def step_level():
    path = "/Game/Frost/Maps/L_Frost"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    les = subsystem(unreal.LevelEditorSubsystem)
    if les:
        log("new level (subsystem)", les.new_level(path))
    else:
        world = unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
        log("new blank map", world)
    eas = subsystem(unreal.EditorActorSubsystem)
    spawn = eas.spawn_actor_from_class if eas else unreal.EditorLevelLibrary.spawn_actor_from_class
    env = spawn(unreal.FrostEnvironment, unreal.Vector(0, 0, 0))
    wld = spawn(unreal.FrostWorld, unreal.Vector(0, 0, 0))
    ps = spawn(unreal.PlayerStart, unreal.Vector(700, 0, 300))
    log("spawned", env, wld, ps)
    if les:
        les.save_current_level()
    else:
        w = unreal.EditorLevelLibrary.get_editor_world()
        log("save map", unreal.EditorLoadingAndSavingUtils.save_map(w, path))
    log("level saved", EAL.does_asset_exist(path))


for st in STEPS:
    log("== step", st)
    try:
        globals()["step_" + st]()
    except Exception as ex:
        import traceback
        log("STEP FAILED", st, ex, traceback.format_exc())
        raise
log("ALL DONE")
