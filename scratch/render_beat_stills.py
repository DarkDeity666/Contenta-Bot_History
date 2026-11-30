import bpy
import math
import os

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Full Native 1080x1920 Vertical @ 30 FPS
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.frame_start = 1
scene.frame_end = 1796
scene.render.engine = 'BLENDER_EEVEE_NEXT'

if hasattr(scene.eevee, 'taa_render_samples'):
    scene.eevee.taa_render_samples = 8
if hasattr(scene.eevee, 'use_raytracing'):
    scene.eevee.use_raytracing = False
if hasattr(scene.eevee, 'use_shadows'):
    scene.eevee.use_shadows = True
if hasattr(scene.eevee, 'shadow_ray_count'):
    scene.eevee.shadow_ray_count = 1
if hasattr(scene.eevee, 'shadow_step_count'):
    scene.eevee.shadow_step_count = 4

try:
    scene.view_settings.view_transform = 'Standard'
except Exception:
    pass

scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'MEDIUM'
scene.render.ffmpeg.ffmpeg_preset = 'REALTIME'
scene.render.filepath = r"E:\Yt_Bot\Contenta Bot History\output\raw_3d_custom_how_hitler_influenced_an_entire_nat_c6824d.mp4"

# ---------------- World Sky + Mist ----------------
is_golden = True
topic_type = 'hitler'
world = bpy.data.worlds.new("ToonWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()

w_out = wn.new('ShaderNodeOutputWorld')
w_bg = wn.new('ShaderNodeBackground')
w_tc = wn.new('ShaderNodeTexCoord')
w_sep = wn.new('ShaderNodeSeparateXYZ')
w_ramp = wn.new('ShaderNodeValToRGB')

if is_golden:
    # Moody twilight/dusk gradient (#f4ba7c horizon -> #242654 deep theater night zenith)
    w_ramp.color_ramp.elements[0].position = 0.0
    w_ramp.color_ramp.elements[0].color = (0.94, 0.72, 0.48, 1.0)
    el_mid = w_ramp.color_ramp.elements.new(0.18)
    el_mid.color = (0.64, 0.43, 0.56, 1.0)
    w_ramp.color_ramp.elements[2].position = 0.48
    w_ramp.color_ramp.elements[2].color = (0.14, 0.16, 0.34, 1.0)
    w_bg.inputs['Strength'].default_value = 1.05
    horizon_col = (0.86, 0.65, 0.52, 1.0)
else:
    w_ramp.color_ramp.elements[0].position = 0.0
    w_ramp.color_ramp.elements[0].color = (0.72, 0.82, 0.93, 1.0)
    el_mid = w_ramp.color_ramp.elements.new(0.18)
    el_mid.color = (0.42, 0.62, 0.88, 1.0)
    w_ramp.color_ramp.elements[2].position = 0.50
    w_ramp.color_ramp.elements[2].color = (0.20, 0.45, 0.80, 1.0)
    w_bg.inputs['Strength'].default_value = 1.15
    horizon_col = (0.72, 0.82, 0.93, 1.0)

wl.new(w_tc.outputs['Generated'], w_sep.inputs['Vector'])
wl.new(w_sep.outputs['Z'], w_ramp.inputs['Fac'])
wl.new(w_ramp.outputs['Color'], w_bg.inputs['Color'])
wl.new(w_bg.outputs['Background'], w_out.inputs['Surface'])

world.mist_settings.use_mist = True
world.mist_settings.start = 18.0
world.mist_settings.depth = 165.0
world.mist_settings.falloff = 'QUADRATIC'

vl = scene.view_layers[0]
vl.use_pass_normal = True
vl.use_pass_mist = True
vl.use_pass_cryptomatte_object = True

NOINK_NAMES = []
def mark_world(obj):
    obj.pass_index = 1
    return obj

def mark_noink(obj, name=None):
    if name:
        obj.name = name
    obj.pass_index = 2
    NOINK_NAMES.append(obj.name)
    return obj

# ---------------- Two-Tone Toon World Shader (with clean world-box UV projection!) ----------------
def make_toon_mat(name, color=None, tex_path=None, scale_uv=1.0, emit=0.0, box_map=False, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')

    if emit >= 1.0 and alpha >= 0.99:
        em = nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = color
        em.inputs['Strength'].default_value = emit
        links.new(em.outputs['Emission'], out.inputs['Surface'])
        return mat

    if alpha < 0.99:
        # Smooth non-dithered translucent beam / glow in EEVEE-Next
        if hasattr(mat, 'surface_render_method'):
            mat.surface_render_method = 'BLENDED'
        tr = nodes.new('ShaderNodeBsdfTransparent')
        em = nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = color
        em.inputs['Strength'].default_value = max(0.8, emit)
        mixs = nodes.new('ShaderNodeMixShader')
        mixs.inputs['Fac'].default_value = alpha
        links.new(tr.outputs['BSDF'], mixs.inputs[1])
        links.new(em.outputs['Emission'], mixs.inputs[2])
        links.new(mixs.outputs['Shader'], out.inputs['Surface'])
        return mat

    if tex_path and os.path.exists(tex_path):
        mp = nodes.new('ShaderNodeMapping')
        tx = nodes.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(tex_path)
        if box_map:
            geom = nodes.new('ShaderNodeNewGeometry')
            mp.inputs['Scale'].default_value = (scale_uv * 0.28, scale_uv * 0.28, scale_uv * 0.28)
            tx.projection = 'BOX'
            tx.projection_blend = 0.04
            links.new(geom.outputs['Position'], mp.inputs['Vector'])
        else:
            tc = nodes.new('ShaderNodeTexCoord')
            mp.inputs['Scale'].default_value = (scale_uv, scale_uv, scale_uv)
            links.new(tc.outputs['UV'], mp.inputs['Vector'])
        links.new(mp.outputs['Vector'], tx.inputs['Vector'])
        base_sock = tx.outputs['Color']
    else:
        rgb = nodes.new('ShaderNodeRGB')
        rgb.outputs['Color'].default_value = color
        base_sock = rgb.outputs['Color']

    diff = nodes.new('ShaderNodeBsdfDiffuse')
    diff.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
    s2r = nodes.new('ShaderNodeShaderToRGB')
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (0.42, 0.43, 0.69, 1.0) if is_golden else (0.50, 0.51, 0.72, 1.0)
    ramp.color_ramp.elements[1].position = 0.42
    ramp.color_ramp.elements[1].color = (1.14, 1.06, 0.96, 1.0) if is_golden else (1.16, 1.14, 1.08, 1.0)

    mul = nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1.0

    links.new(diff.outputs['BSDF'], s2r.inputs['Shader'])
    links.new(s2r.outputs['Color'], ramp.inputs['Fac'])
    links.new(base_sock, mul.inputs[6])
    links.new(ramp.outputs['Color'], mul.inputs[7])
    links.new(mul.outputs[2], out.inputs['Surface'])
    return mat

def make_unlit_tex_mat(name, tex_path):
    """Unlit crisp material for painted signs so side light never dims lettering."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    em = nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 0.92
    tx = nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(tex_path)
    links.new(tx.outputs['Color'], em.inputs['Color'])
    links.new(em.outputs['Emission'], out.inputs['Surface'])
    return mat

# Materials
mat_cobble     = make_toon_mat("Cobble", tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\cobble_hd_v3.png", scale_uv=18.0)
mat_planks     = make_toon_mat("Planks", tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\planks_hd_v2.png", scale_uv=4.0)
mat_grass      = make_toon_mat("Grass",  tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\grass_hd.png", scale_uv=14.0)
mat_parlor     = make_toon_mat("ParlorWall", tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\parlor_wall.png", scale_uv=1.0)
mat_rug        = make_toon_mat("ParlorRug",  tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\parlor_rug.png", scale_uv=1.0)
mat_painting   = make_toon_mat("Painting",   tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\parlor_painting.png", scale_uv=1.0)
mat_radio      = make_unlit_tex_mat("RadioFace", r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\radio_face_v3.png")
mat_cash       = make_toon_mat("Cash", tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\cash_sheet.png", scale_uv=1.0)

# Clean seamless tiled wall materials (box-mapped in object space!)
mat_wall_cream = make_toon_mat("WallCream", tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\wall_cream_tile_v2.png", scale_uv=1.6, box_map=True)
mat_wall_ochre = make_toon_mat("WallOchre", tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\wall_ochre_tile_v2.png", scale_uv=1.6, box_map=True)
mat_wall_terra = make_toon_mat("WallTerra", tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\wall_terra_tile_v2.png", scale_uv=1.6, box_map=True)
mat_wall_sage  = make_toon_mat("WallSage",  tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\wall_sage_tile_v2.png",  scale_uv=1.6, box_map=True)
mat_wall_brick = make_toon_mat("WallBrick", tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\wall_brick_tile.png", scale_uv=2.0, box_map=True)

mat_roof_terra = make_toon_mat("RoofTerra", tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\roof_terra_hd.png", scale_uv=2.2)
mat_roof_slate = make_toon_mat("RoofSlate", tex_path=r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\roof_slate_hd.png", scale_uv=2.2)

mat_stone      = make_toon_mat("StoneTrim", color=(0.76, 0.72, 0.65, 1.0))
mat_curb       = make_toon_mat("Sidewalk",  color=(0.82, 0.78, 0.70, 1.0))
mat_trim       = make_toon_mat("LightTrim", color=(0.93, 0.90, 0.82, 1.0))
mat_wood       = make_toon_mat("DarkWood",  color=(0.48, 0.31, 0.19, 1.0))
mat_shutter_bl = make_toon_mat("ShutBlue",  color=(0.24, 0.43, 0.68, 1.0))
mat_shutter_gr = make_toon_mat("ShutGreen", color=(0.20, 0.44, 0.30, 1.0))
mat_banner     = make_toon_mat("ClothRed",  color=(0.74, 0.22, 0.21, 1.0))
mat_cloth_cr   = make_toon_mat("ClothCream",color=(0.93, 0.89, 0.80, 1.0))
mat_gold       = make_toon_mat("GoldTrim",  color=(0.88, 0.69, 0.28, 1.0))
mat_steel      = make_toon_mat("Steel",     color=(0.46, 0.52, 0.58, 1.0))
mat_glass_sky  = make_toon_mat("WinBlue",   color=(0.38, 0.64, 0.84, 1.0))
mat_win_glow   = make_toon_mat("WinWarm",   color=(1.0, 0.78, 0.38, 1.0), emit=1.6)
mat_green1     = make_toon_mat("LeafGreen1",color=(0.35, 0.66, 0.24, 1.0))
mat_green2     = make_toon_mat("LeafGreen2",color=(0.28, 0.58, 0.22, 1.0))
mat_amber_glow = make_toon_mat("GlowAmber", color=(1.0, 0.80, 0.36, 1.0), emit=2.8)
mat_lamp_iron  = make_toon_mat("LampIron",  color=(0.20, 0.22, 0.26, 1.0))
mat_bread      = make_toon_mat("BreadCol",  color=(0.86, 0.58, 0.28, 1.0))
mat_book_red   = make_toon_mat("BookRed",   color=(0.76, 0.22, 0.22, 1.0))
mat_book_blue  = make_toon_mat("BookBlue",  color=(0.24, 0.42, 0.68, 1.0))
mat_paper      = make_toon_mat("PaperCol",  color=(0.95, 0.92, 0.84, 1.0))
mat_sofa       = make_toon_mat("SofaCol",   color=(0.45, 0.26, 0.28, 1.0))
mat_curtain    = make_toon_mat("Curtain",   color=(0.64, 0.25, 0.26, 1.0))
mat_spot_beam  = make_toon_mat("SpotBeam",  color=(1.0, 0.92, 0.70, 1.0), emit=1.15, alpha=0.14)
mat_wave_glow  = make_toon_mat("WaveGlow",  color=(1.0, 0.72, 0.28, 1.0), emit=1.8, alpha=0.65)
mat_night_win  = make_toon_mat("NightWin",  color=(0.14, 0.19, 0.38, 1.0), emit=0.5)
mat_water      = make_toon_mat("Water",     color=(0.22, 0.54, 0.84, 1.0))

mat_sign_brot  = make_unlit_tex_mat("SignBrot",  r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\sign_brot.png")
mat_sign_bank  = make_unlit_tex_mat("SignBank",  r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\sign_bank.png")
mat_sign_books = make_unlit_tex_mat("SignBooks", r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\sign_books.png")
mat_sign_radio = make_unlit_tex_mat("SignRadio", r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\sign_radio.png")

# ---------------- SET 1: Rich European Town Plaza with 3D Architectural Relief ----------------
bpy.ops.mesh.primitive_plane_add(size=100, location=(0, 8, 0))
ground = mark_world(bpy.context.active_object)
ground.name = "PlazaGround"
ground.data.materials.append(mat_cobble)

# Sidewalk curbs flanking left, right, and rear buildings
for sx, sy, sw, sd in ((-9.2, 10.0, 4.8, 22.0), (9.2, 10.0, 4.8, 22.0), (0.0, 21.8, 22.0, 4.8)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, 0.08))
    sw_obj = mark_world(bpy.context.active_object)
    sw_obj.scale = (sw, sd, 0.16)
    sw_obj.data.materials.append(mat_curb)

def build_detailed_house(name, x, y, w, d, h, wall_mat, roof_mat, shut_mat, rot_z=0.0, timber=False, warm_windows=False):
    # Main building shell with seamless box-mapped wall material
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, h / 2.0))
    body = mark_world(bpy.context.active_object)
    body.name = name
    body.scale = (w, d, h)
    body.rotation_euler[2] = rot_z
    body.data.materials.append(wall_mat)

    # Stone plinth + eaves cornice
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, 0.30))
    pl = mark_world(bpy.context.active_object)
    pl.scale = (w + 0.22, d + 0.22, 0.60)
    pl.rotation_euler[2] = rot_z
    pl.data.materials.append(mat_stone)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, h - 0.14))
    corn = mark_world(bpy.context.active_object)
    corn.scale = (w + 0.32, d + 0.32, 0.28)
    corn.rotation_euler[2] = rot_z
    corn.data.materials.append(mat_trim)

    # Overhanging pitched roof + chimney
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=max(w, d) * 0.80, depth=2.8, location=(x, y, h + 1.40))
    roof = mark_world(bpy.context.active_object)
    roof.scale = (w / max(w, d), d / max(w, d), 1.0)
    roof.rotation_euler[2] = rot_z + math.radians(45)
    roof.data.materials.append(roof_mat)

    cs, sn = math.cos(rot_z), math.sin(rot_z)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x + w * 0.22 * cs, y + w * 0.22 * sn, h + 2.15))
    ch = mark_world(bpy.context.active_object)
    ch.scale = (0.78, 0.78, 1.65)
    ch.rotation_euler[2] = rot_z
    ch.data.materials.append(mat_wall_brick)

    # Helper to place relief pieces in house local coords (front face is local -Y at -d/2)
    def loc_pt(lx, ly, lz):
        return (x + lx * cs - ly * sn, y + lx * sn + ly * cs, lz)

    # Real 3D Half-Timber Beams if timber=True
    if timber:
        for bx in (-w * 0.46, 0.0, w * 0.46):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(bx, -d / 2.0 - 0.03, h * 0.5))
            bm = mark_world(bpy.context.active_object)
            bm.scale = (0.18, 0.08, h - 0.4)
            bm.rotation_euler[2] = rot_z
            bm.data.materials.append(mat_wood)
        for bz in (h * 0.36, h * 0.68):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(0.0, -d / 2.0 - 0.03, bz))
            hb = mark_world(bpy.context.active_object)
            hb.scale = (w + 0.04, 0.08, 0.20)
            hb.rotation_euler[2] = rot_z
            hb.data.materials.append(mat_wood)

    # Real 3D Shuttered Windows (2 floors x 2 columns)
    win_mat = mat_win_glow if warm_windows else mat_glass_sky
    for wz in (h * 0.46, h * 0.77):
        for wx in (-w * 0.26, w * 0.26):
            # White frame
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(wx, -d / 2.0 - 0.05, wz))
            wf = mark_world(bpy.context.active_object)
            wf.scale = (1.16, 0.12, 1.56)
            wf.rotation_euler[2] = rot_z
            wf.data.materials.append(mat_trim)
            # Pane
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(wx, -d / 2.0 - 0.08, wz))
            wp = mark_world(bpy.context.active_object)
            wp.scale = (0.94, 0.08, 1.32)
            wp.rotation_euler[2] = rot_z
            wp.data.materials.append(win_mat)
            # Flanking 3D Shutters
            for sh_s in (-1, 1):
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(wx + sh_s * 0.78, -d / 2.0 - 0.06, wz))
                sh = mark_world(bpy.context.active_object)
                sh.scale = (0.38, 0.10, 1.44)
                sh.rotation_euler[2] = rot_z
                sh.data.materials.append(shut_mat)
            # Stone sill
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(wx, -d / 2.0 - 0.12, wz - 0.82))
            sl = mark_world(bpy.context.active_object)
            sl.scale = (1.30, 0.22, 0.14)
            sl.rotation_euler[2] = rot_z
            sl.data.materials.append(mat_stone)

    # Real 3D Front Door + Stone Doorstep
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(0.0, -d / 2.0 - 0.05, 1.20))
    df = mark_world(bpy.context.active_object)
    df.scale = (1.34, 0.14, 2.25)
    df.rotation_euler[2] = rot_z
    df.data.materials.append(mat_trim)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(0.0, -d / 2.0 - 0.08, 1.15))
    dr = mark_world(bpy.context.active_object)
    dr.scale = (1.06, 0.10, 2.05)
    dr.rotation_euler[2] = rot_z
    dr.data.materials.append(mat_wood)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(0.0, -d / 2.0 - 0.26, 0.14))
    ds = mark_world(bpy.context.active_object)
    ds.scale = (1.65, 0.48, 0.28)
    ds.rotation_euler[2] = rot_z
    ds.data.materials.append(mat_stone)

# Build the European Plaza Houses with clean 3D detail!
warm_win = is_golden
build_detailed_house("H_L1", -9.0,  5.5, 5.8, 5.2, 7.8, mat_wall_cream, mat_roof_terra, mat_shutter_bl, math.radians(-16), timber=True,  warm_windows=warm_win)
build_detailed_house("H_L2", -9.8, 13.8, 6.2, 5.4, 9.2, mat_wall_ochre, mat_roof_slate, mat_shutter_gr, math.radians(-8),  timber=False, warm_windows=warm_win)
build_detailed_house("H_R1",  9.0,  5.8, 5.8, 5.2, 7.8, mat_wall_brick, mat_roof_terra, mat_shutter_gr, math.radians(16),  timber=False, warm_windows=warm_win)
build_detailed_house("H_R2",  9.8, 14.0, 6.2, 5.4, 9.0, mat_wall_terra, mat_roof_slate, mat_shutter_bl, math.radians(8),   timber=False, warm_windows=warm_win)
build_detailed_house("H_BG1", -4.4, 21.8, 6.8, 5.4, 9.6, mat_wall_brick, mat_roof_slate, mat_shutter_bl, 0.0, timber=False, warm_windows=True)
build_detailed_house("H_BG2",  4.6, 22.0, 6.8, 5.4, 10.4,mat_wall_cream, mat_roof_terra, mat_shutter_gr, 0.0, timber=True,  warm_windows=True)

# Trees + Streetlamps + Street Props (crates, barrels, benches)
def build_tree(tx, ty, h=4.2, variant=0):
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.26, radius2=0.14, depth=h * 0.45, location=(tx, ty, h * 0.225))
    tr = mark_world(bpy.context.active_object)
    tr.data.materials.append(mat_wood)
    bpy.ops.object.shade_smooth()
    leaf_m = mat_green1 if variant % 2 == 0 else mat_green2
    lobes = [(0, 0, h * 0.65, 1.15), (-0.75, 0.25, h * 0.58, 0.88), (0.75, -0.2, h * 0.60, 0.90), (0.15, 0.72, h * 0.56, 0.85), (0, -0.1, h * 0.84, 0.80)]
    for lx, ly, lz, lr in lobes:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=lr, location=(tx + lx, ty + ly, lz))
        lb = mark_world(bpy.context.active_object)
        lb.scale = (1.0, 1.0, 0.90)
        lb.data.materials.append(leaf_m)
        bpy.ops.object.shade_smooth()

for idx_t, (tx, ty) in enumerate(((-5.4, 9.2), (5.6, 9.5), (-6.8, 16.5), (6.6, 16.8))):
    build_tree(tx, ty, 4.4, idx_t)

for lx, ly in ((-5.2, 3.4), (5.2, 3.6), (-5.2, 12.2), (5.2, 12.4)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.07, depth=3.7, location=(lx, ly, 1.85))
    pole = mark_world(bpy.context.active_object)
    pole.data.materials.append(mat_lamp_iron)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.23, location=(lx, ly, 3.82))
    bulb = mark_noink(bpy.context.active_object)
    bulb.data.materials.append(mat_amber_glow)

# Clouds (NOINK)
cloud_mat = make_toon_mat("CloudMat", color=(0.98, 0.96, 0.93, 1.0))
for cx, cy, cz, cs in ((-10, 44, 16, 3.2), (6, 48, 18, 3.8), (18, 42, 15, 2.9)):
    for ox, oz, r_c in ((0, 0, cs), (-cs * 0.65, -0.25, cs * 0.72), (cs * 0.7, -0.2, cs * 0.74)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=r_c, location=(cx + ox, cy, cz + oz))
        cl = mark_noink(bpy.context.active_object)
        cl.scale = (1.35, 0.55, 0.80)
        cl.data.materials.append(cloud_mat)
        bpy.ops.object.shade_smooth()

# ---------------- GRAND STAGE & TOPIC-SPECIFIC SET PIECES ("SHOW WHAT IT SAYS") ----------------
# Grand Stage with columns & banners at (0, 6.2)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 6.2, 0.55))
stage_base = mark_world(bpy.context.active_object)
stage_base.scale = (5.8, 3.8, 1.10)
stage_base.data.materials.append(mat_stone)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4.05, 0.28))
stage_step = mark_world(bpy.context.active_object)
stage_step.scale = (3.8, 0.7, 0.56)
stage_step.data.materials.append(mat_trim)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 6.2, 1.14))
stage_deck = mark_world(bpy.context.active_object)
stage_deck.scale = (5.6, 3.6, 0.08)
stage_deck.data.materials.append(mat_planks)

# Fluted-look Columns & Header Beam behind Stage
for cx_col in (-2.5, -1.25, 1.25, 2.5):
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.22, depth=4.2, location=(cx_col, 7.6, 3.2))
    col_m = mark_world(bpy.context.active_object)
    col_m.data.materials.append(mat_trim)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 7.6, 5.45))
arch = mark_world(bpy.context.active_object)
arch.scale = (5.8, 0.75, 0.45)
arch.data.materials.append(mat_stone)

# Banners flanking stage
for bx in (-2.35, 2.35):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.055, depth=4.6, location=(bx, 6.9, 2.6))
    bp = mark_world(bpy.context.active_object)
    bp.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(bx, 6.9, 4.95))
    fin = mark_world(bpy.context.active_object)
    fin.data.materials.append(mat_gold)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(bx, 6.82, 3.3))
    cloth = mark_world(bpy.context.active_object)
    cloth.rotation_euler = (math.radians(90), 0, 0)
    cloth.scale = (0.95, 2.75, 1.0)
    cloth.data.materials.append(mat_banner)
    # Crisp cream vertical stripe + medallion on banner
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.30, depth=0.04, location=(bx, 6.79, 3.5))
    med = mark_world(bpy.context.active_object)
    med.rotation_euler = (math.radians(90), 0, 0)
    med.data.materials.append(mat_cloth_cr)

# Detailed Stage Lectern with Slanted Desk Top, Front Molding & Dual Microphones
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4.95, 1.64))
lectern = mark_world(bpy.context.active_object)
lectern.scale = (1.20, 0.65, 0.96)
lectern.data.materials.append(mat_wood)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4.95, 2.16))
l_top = mark_world(bpy.context.active_object)
l_top.scale = (1.32, 0.76, 0.10)
l_top.rotation_euler[0] = math.radians(10)
l_top.data.materials.append(mat_trim)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4.61, 1.64))
l_pan = mark_world(bpy.context.active_object)
l_pan.scale = (0.88, 0.06, 0.64)
l_pan.data.materials.append(mat_stone)
for mx_mic in (-0.36, 0.36):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.22, location=(mx_mic, 4.82, 2.25))
    mpole = mark_world(bpy.context.active_object)
    mpole.data.materials.append(mat_lamp_iron)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.048, location=(mx_mic, 4.82, 2.38))
    mhead = mark_world(bpy.context.active_object)
    mhead.data.materials.append(mat_steel)

# --- STORY-SPECIFIC BEAT SHOWPIECES IN SET 1 ---
if topic_type == "hitler":
    # 1. BEAT 2 (SETTING): WEIMAR HYPERINFLATION BAKERY STALL + WHEELBARROW OF CASH at (-3.8, -0.6)
    BX, BY = -3.7, -0.4
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(BX, BY, 0.55))
    stall_cnt = mark_world(bpy.context.active_object)
    stall_cnt.scale = (2.3, 1.0, 1.1)
    stall_cnt.rotation_euler[2] = math.radians(18)
    stall_cnt.data.materials.append(mat_wood)
    # Awning posts & striped canopy
    for ax in (-0.95, 0.95):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2.3, location=(BX + ax * 0.95, BY - ax * 0.30, 1.15))
        ap = mark_world(bpy.context.active_object)
        ap.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(BX, BY, 2.38))
    awn = mark_world(bpy.context.active_object)
    awn.scale = (2.5, 1.35, 0.14)
    awn.rotation_euler = (math.radians(18), 0, math.radians(18))
    awn.data.materials.append(mat_banner)
    # Bread loaves on counter
    for lx in (-0.5, 0.0, 0.5):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.20, location=(BX + lx, BY, 1.22))
        loaf = mark_world(bpy.context.active_object)
        loaf.scale = (1.3, 0.75, 0.65)
        loaf.data.materials.append(mat_bread)
    # Crisp Unlit Sign "BACKEREI / BROT: 1,000,000 RM" cleanly below awning
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(BX + 0.1, BY - 0.56, 1.72))
    sb = mark_noink(bpy.context.active_object, "SignBrotPlane")
    sb.rotation_euler = (math.radians(90), 0, math.radians(18))
    sb.scale = (1.75, 0.86, 1.0)
    sb.data.materials.append(mat_sign_brot)

    # Wheelbarrow overflowing with Paper Banknotes at (-1.55, -0.35)!
    WX, WY = -1.65, -0.35
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(WX, WY, 0.48))
    wb = mark_world(bpy.context.active_object)
    wb.scale = (1.15, 0.72, 0.46)
    wb.rotation_euler[2] = math.radians(-16)
    wb.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.26, depth=0.10, location=(WX + 0.62, WY - 0.16, 0.26))
    whl = mark_world(bpy.context.active_object)
    whl.rotation_euler = (math.radians(90), 0, math.radians(-16))
    whl.data.materials.append(mat_lamp_iron)
    # Towering Cash Stacks piled inside wheelbarrow + bills scattered on ground
    for si, (ox, oy, oz) in enumerate(((0, 0, 0.80), (-0.25, 0.1, 0.76), (0.24, -0.05, 0.78), (0.05, 0.02, 0.96))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(WX + ox, WY + oy, oz))
        cs_obj = mark_world(bpy.context.active_object)
        cs_obj.scale = (0.42, 0.22, 0.24)
        cs_obj.rotation_euler[2] = math.radians(-16 + si * 15)
        cs_obj.data.materials.append(mat_cash)
    for bi in range(8):
        ang = bi * 0.8
        bpy.ops.mesh.primitive_plane_add(size=0.28, location=(WX - 0.6 + math.cos(ang) * 0.7, WY - 0.5 + math.sin(ang) * 0.45, 0.02))
        bl = mark_world(bpy.context.active_object)
        bl.scale = (1.2, 0.65, 1.0)
        bl.rotation_euler[2] = ang
        bl.data.materials.append(mat_cash)

    # 2. BEAT 3A (ESCALATION): CLEAN SMOOTH SPOTLIGHT BEAMS BEHIND STAGE
    spot_beams = []
    for sb_x, tilt_y in ((-3.8, -24), (0.0, 0), (3.8, 24)):
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.28, radius2=2.6, depth=14.0, location=(sb_x, 8.8, 8.6))
        bm = mark_noink(bpy.context.active_object, f"RallyBeam_{sb_x}")
        bm.rotation_euler = (math.radians(-10), math.radians(tilt_y), 0)
        bm.visible_shadow = False
        bm.data.materials.append(mat_spot_beam)
        spot_beams.append(bm)
    for f in range(1, 1796 + 1, 2):
        show_beams = (503 <= f < 870)
        for bm in spot_beams:
            bm.hide_render = not show_beams
            bm.keyframe_insert(data_path="hide_render", frame=f)

    # 3. BEAT 3B (REWRITTEN SCHOOLBOOKS TABLE) at (3.6, 0.2)
    TX, TY = 3.6, 0.35
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(TX, TY, 0.82))
    btbl = mark_world(bpy.context.active_object)
    btbl.scale = (1.75, 0.95, 0.12)
    btbl.data.materials.append(mat_wood)
    for lx in (-0.7, 0.7):
        for ly in (-0.35, 0.35):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.80, location=(TX + lx, TY + ly, 0.40))
            tlg = mark_world(bpy.context.active_object)
            tlg.data.materials.append(mat_wood)
    # Tall Stack of Red/Blue Rewritten Hardcover Schoolbooks + Open Book
    for bi in range(5):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(TX - 0.35, TY, 0.94 + bi * 0.13))
        bk = mark_world(bpy.context.active_object)
        bk.scale = (0.48, 0.36, 0.11)
        bk.rotation_euler[2] = math.radians((bi - 2) * 8)
        bk.data.materials.append(mat_book_red if bi % 2 == 0 else mat_book_blue)
    # Open book on right side of desk + sign
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(TX + 0.38, TY, 0.92))
    obk = mark_world(bpy.context.active_object)
    obk.scale = (0.58, 0.40, 0.05)
    obk.data.materials.append(mat_paper)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(TX, TY - 0.50, 0.45))
    sbk = mark_noink(bpy.context.active_object, "SignBooksPlane")
    sbk.rotation_euler = (math.radians(90), 0, math.radians(-14))
    sbk.scale = (1.35, 0.68, 1.0)
    sbk.data.materials.append(mat_sign_books)

    # 4. BEAT 4 (MYSTERY): RADIO BROADCAST TOWER SEATED ON ROOFTOP + EXPANDING WAVES (shown in Mystery Beat!)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.65, radius2=0.10, depth=5.5, location=(0.0, 21.8, 12.2))
    twr = mark_world(bpy.context.active_object)
    twr.data.materials.append(mat_lamp_iron)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.28, location=(0.0, 21.8, 15.0))
    ant = mark_noink(bpy.context.active_object, "TowerTip")
    ant.data.materials.append(mat_amber_glow)
    rings = [twr, ant]
    for ri in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.2 + ri * 1.1, minor_radius=0.06, location=(0.0, 21.8, 15.0))
        rg = mark_noink(bpy.context.active_object, f"SignalRing_{ri}")
        rg.rotation_euler = (math.radians(78), 0, 0)
        rg.data.materials.append(mat_wave_glow)
        rings.append(rg)
    for f in range(1, 1796 + 1, 2):
        show_r = (870 <= f < 1064)
        for ri, rg in enumerate(rings):
            rg.hide_render = not show_r
            if ri >= 2:
                sc = 0.8 + ((f * 0.08 + (ri - 2) * 0.4) % 1.4)
                rg.scale = (sc, sc, sc)
                rg.keyframe_insert(data_path="scale", frame=f)
            rg.keyframe_insert(data_path="hide_render", frame=f)

elif topic_type == "bank":
    # Bank Sign & Columns + Gold Bars Pile
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 7.2, 4.4))
    sbnk = mark_noink(bpy.context.active_object, "SignBankPlane")
    sbnk.rotation_euler = (math.radians(90), 0, 0)
    sbnk.scale = (3.4, 1.5, 1.0)
    sbnk.data.materials.append(mat_sign_bank)
    for gi in range(4):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.2, 2.2, 0.18 + gi * 0.22))
        gb = mark_world(bpy.context.active_object)
        gb.scale = (0.75, 0.38, 0.20)
        gb.data.materials.append(mat_gold)

elif topic_type == "pepsi":
    # Ocean Water in background + Stylized 3D Submarine silhouette!
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 32, -0.05))
    sea = mark_world(bpy.context.active_object)
    sea.data.materials.append(mat_water)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.85, depth=7.5, location=(0, 14.5, 0.35))
    sub = mark_world(bpy.context.active_object)
    sub.rotation_euler[1] = math.radians(90)
    sub.data.materials.append(mat_steel)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 14.5, 1.35))
    con = mark_world(bpy.context.active_object)
    con.scale = (1.5, 0.55, 1.1)
    con.data.materials.append(mat_steel)

# ---------------- SET 2: Richly Detailed 1930s Living Room / Parlor (x=48, y=0) ----------------
S2X = 48.0
bpy.ops.mesh.primitive_plane_add(size=14, location=(S2X, 2.0, 0.0))
room_floor = mark_world(bpy.context.active_object)
room_floor.data.materials.append(mat_planks)

# Woven Persian Rug on floor
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X + 0.1, 2.1, 0.015))
rug = mark_world(bpy.context.active_object)
rug.scale = (4.8, 3.6, 1.0)
rug.data.materials.append(mat_rug)

# Back & Left Walls scaled to exact 5.5m height from floor z=0 so oak wainscoting stays cleanly at waist height!
bpy.ops.mesh.primitive_plane_add(size=14, location=(S2X, 6.2, 2.75))
back_wall = mark_world(bpy.context.active_object)
back_wall.rotation_euler = (math.radians(90), 0, 0)
back_wall.scale = (1.1, 0.393, 1.0)
back_wall.data.materials.append(mat_parlor)

bpy.ops.mesh.primitive_plane_add(size=14, location=(S2X - 4.5, 1.5, 2.75))
left_wall = mark_world(bpy.context.active_object)
left_wall.rotation_euler = (math.radians(90), 0, math.radians(90))
left_wall.scale = (1.1, 0.393, 1.0)
left_wall.data.materials.append(mat_parlor)

# Framed Painting + Tall Curtained Night Window with Mullions on Back Wall
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X - 2.05, 6.12, 2.95))
pnt = mark_world(bpy.context.active_object)
pnt.rotation_euler = (math.radians(90), 0, 0)
pnt.scale = (1.40, 1.02, 1.0)
pnt.data.materials.append(mat_painting)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.15, 6.10, 3.25))
wfrm = mark_world(bpy.context.active_object)
wfrm.scale = (1.85, 0.14, 2.05)
wfrm.data.materials.append(mat_trim)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.15, 6.06, 3.25))
wgla = mark_world(bpy.context.active_object)
wgla.scale = (1.60, 0.08, 1.80)
wgla.data.materials.append(mat_night_win if is_golden else mat_glass_sky)
# Window cross mullions + moon sphere
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.15, 6.02, 3.25))
wmul_v = mark_world(bpy.context.active_object)
wmul_v.scale = (0.08, 0.06, 1.82)
wmul_v.data.materials.append(mat_trim)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.15, 6.02, 3.25))
wmul_h = mark_world(bpy.context.active_object)
wmul_h.scale = (1.62, 0.06, 0.08)
wmul_h.data.materials.append(mat_trim)
for cx_curt in (-0.90, 0.90):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.15 + cx_curt, 5.96, 3.25))
    curt = mark_world(bpy.context.active_object)
    curt.scale = (0.38, 0.14, 2.25)
    curt.data.materials.append(mat_curtain)

# Bookshelf with colorful books on left wall
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X - 3.9, 4.6, 1.35))
shf = mark_world(bpy.context.active_object)
shf.scale = (0.65, 1.8, 2.7)
shf.data.materials.append(mat_wood)
for bk_z in (1.15, 1.75, 2.35):
    for bk_y in (-0.5, -0.2, 0.1, 0.4):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X - 3.65, 4.6 + bk_y, bk_z))
        bk_i = mark_world(bpy.context.active_object)
        bk_i.scale = (0.28, 0.16, 0.34)
        bk_i.data.materials.append(mat_book_red if int((bk_y + 1) * 10) % 2 == 0 else mat_book_blue)

# Warm Standing Floor Lamp beside Sofa
bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2.1, location=(S2X - 2.35, 3.8, 1.05))
lmp_p = mark_world(bpy.context.active_object)
lmp_p.data.materials.append(mat_lamp_iron)
bpy.ops.mesh.primitive_cone_add(radius1=0.45, radius2=0.22, depth=0.48, location=(S2X - 2.35, 3.8, 2.15))
lmp_s = mark_noink(bpy.context.active_object, "ParlorLampShade")
lmp_s.data.materials.append(mat_amber_glow)

if topic_type == "bank":
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.3, 2.4, 0.85))
    desk = mark_world(bpy.context.active_object)
    desk.scale = (2.8, 1.4, 0.14)
    desk.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.55, depth=0.35, location=(S2X, 5.9, 2.1))
    vault = mark_world(bpy.context.active_object)
    vault.rotation_euler = (math.radians(90), 0, 0)
    vault.data.materials.append(mat_steel)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X + 0.3, 2.1, 0.94))
    dl_bill = mark_world(bpy.context.active_object)
    dl_bill.scale = (0.75, 0.40, 1.0)
    dl_bill.data.materials.append(mat_cash)
else:
    # Cozy Sofa with Backrest & Armrests + Side Table + Detailed 1930s Volksempfaenger Radio!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X - 1.45, 4.15, 0.34))
    sofa_seat = mark_world(bpy.context.active_object)
    sofa_seat.scale = (2.15, 0.90, 0.42)
    sofa_seat.data.materials.append(mat_sofa)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X - 1.45, 4.54, 0.72))
    sofa_back = mark_world(bpy.context.active_object)
    sofa_back.scale = (2.15, 0.22, 0.72)
    sofa_back.data.materials.append(mat_sofa)
    for ax_s in (-1.02, 1.02):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X - 1.45 + ax_s, 4.15, 0.56))
        sofa_arm = mark_world(bpy.context.active_object)
        sofa_arm.scale = (0.20, 0.92, 0.48)
        sofa_arm.data.materials.append(mat_sofa)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.72, 2.55, 0.88))
    tbl = mark_world(bpy.context.active_object)
    tbl.scale = (1.65, 1.05, 0.12)
    tbl.data.materials.append(mat_wood)
    for lx in (-0.65, 0.65):
        for ly in (-0.38, 0.38):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.84, location=(S2X + 0.72 + lx, 2.55 + ly, 0.42))
            tleg = mark_world(bpy.context.active_object)
            tleg.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.72, 2.55, 1.46))
    rbox = mark_world(bpy.context.active_object)
    rbox.scale = (0.98, 0.60, 1.04)
    rbox.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X + 0.72, 2.24, 1.46))
    rface = mark_noink(bpy.context.active_object, "RadioFacePlane")
    rface.rotation_euler = (math.radians(90), 0, 0)
    rface.scale = (0.90, 0.96, 1.0)
    rface.data.materials.append(mat_radio)
    if topic_type == "hitler":
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X + 0.72, 2.24, 0.44))
        srad = mark_noink(bpy.context.active_object, "SignRadioPlane")
        srad.rotation_euler = (math.radians(90), 0, 0)
        srad.scale = (1.45, 0.72, 1.0)
        srad.data.materials.append(mat_sign_radio)

# ---------------- 2D Cartoon Cast + Contact Blobs + Beat-Synchronized Acting ----------------
def add_sprite_card(name, img_path, loc, height_m=1.85, rot_z=0.0, width_ratio=0.6, emit=0.14, add_blob=True):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(loc[0], loc[1], loc[2] + height_m / 2.0))
    plane = mark_noink(bpy.context.active_object, name=name)
    plane.scale = (height_m * width_ratio, height_m, 1.0)
    plane.rotation_euler = (math.radians(90), 0, math.radians(rot_z))
    plane.visible_shadow = False

    mat = bpy.data.materials.new(f"CardMat_{name}")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.95
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
    tx = nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(img_path)
    tx.image.alpha_mode = 'STRAIGHT'
    links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
    links.new(tx.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = emit
    alpha_clip = nodes.new('ShaderNodeMath')
    alpha_clip.operation = 'GREATER_THAN'
    alpha_clip.inputs[1].default_value = 0.45
    links.new(tx.outputs['Alpha'], alpha_clip.inputs[0])
    links.new(alpha_clip.outputs['Value'], bsdf.inputs['Alpha'])
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    plane.data.materials.append(mat)

    if add_blob:
        bpy.ops.mesh.primitive_plane_add(size=0.95, location=(loc[0], loc[1], loc[2] + 0.012))
        blob = mark_noink(bpy.context.active_object, name=f"Blob_{name}")
        blob.visible_shadow = False
        bmat = bpy.data.materials.new(f"BlobMat_{name}")
        bmat.use_nodes = True
        bn = bmat.node_tree.nodes
        bl = bmat.node_tree.links
        bn.clear()
        bo = bn.new('ShaderNodeOutputMaterial')
        bt_bsdf = bn.new('ShaderNodeBsdfPrincipled')
        bt_tx = bn.new('ShaderNodeTexImage')
        bt_tx.image = bpy.data.images.load(r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\fx_blob.png")
        bl.new(bt_tx.outputs['Color'], bt_bsdf.inputs['Base Color'])
        bl.new(bt_tx.outputs['Alpha'], bt_bsdf.inputs['Alpha'])
        bl.new(bt_bsdf.outputs['BSDF'], bo.inputs['Surface'])
        blob.data.materials.append(bmat)
    return plane

# Lead Speaker on Set 1 Stage (8 expressive acting + lip-sync + half/full blink states!)
lead_cards = {
    "closed":     add_sprite_card("LeadClosed", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\lead_closed.png",     (0.0, 5.55, 1.18), height_m=1.98, add_blob=True),
    "talk_s":     add_sprite_card("LeadTalkS",  r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\lead_talk_s.png",     (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "talk_o":     add_sprite_card("LeadTalkO",  r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\lead_talk_o.png",     (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "talk_w":     add_sprite_card("LeadTalkW",  r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\lead_talk_w.png",     (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "talk_shout": add_sprite_card("LeadShout",  r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\lead_talk_shout.png", (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "scheming":   add_sprite_card("LeadScheme", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\lead_scheming.png",   (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "half_blink": add_sprite_card("LeadHBlk",   r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\lead_hblink.png", (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "blink":      add_sprite_card("LeadBlk",    r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\lead_blink.png",      (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
}

talk_states = ['closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'closed', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'closed', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_o', 'talk_shout', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_s', 'talk_w', 'talk_o', 'talk_s', 'talk_w', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_s', 'talk_w', 'talk_s', 'talk_s', 'talk_w', 'talk_o', 'talk_w', 'talk_s', 'talk_o', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'talk_shout', 'talk_w', 'talk_w', 'talk_shout', 'talk_shout', 'talk_w', 'closed', 'closed', 'closed', 'closed', 'closed', 'closed']
for f in range(1, 1796 + 1):
    m42 = f % 42
    if m42 == 21 or m42 == 24:
        active = "half_blink"
    elif m42 in (22, 23):
        active = "blink"
    elif 1064 <= f < 1376 and (f % 36 < 12):
        active = "scheming"
    else:
        active = talk_states[f]
    for k, card in lead_cards.items():
        card.hide_render = (k != active)
        card.keyframe_insert(data_path="hide_render", frame=f)

# Dynamic Beat-Driven Plaza Crowd Cast
# Citizen 1: Hook Newspaper Shock -> Weimar Crisis Despair -> Rally Cheer -> Mystery Skeptical -> Payoff Dazed!
cit1_cards = {
    "shock":      add_sprite_card("Cit1Shock",  r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit1_shock.png",      (-0.65, 0.55, 0.0), 1.82, 8,  add_blob=True),
    "nervous":    add_sprite_card("Cit1Nerv",   r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit1_nervous.png",    (-2.30, -0.55, 0.0), 1.82, -16, add_blob=False),
    "cheer":      add_sprite_card("Cit1Cheer",  r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit1_cheer.png",      (-1.15, 2.35, 0.0), 1.82, 12, add_blob=False),
    "skeptical":  add_sprite_card("Cit1Skep",   r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit1_skep.png",  (-0.55, 1.95, 0.0), 1.82, 6,  add_blob=False),
    "dazed":      add_sprite_card("Cit1Dazed",  r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit1_dazed.png",      (-0.95, 1.65, 0.0), 1.82, 4,  add_blob=False),
    "half_blink": add_sprite_card("Cit1HBlk",   r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit1_hblink.png", (-0.95, 1.65, 0.0), 1.82, 4,  add_blob=False),
    "blink":      add_sprite_card("Cit1Blk",    r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit1_blink.png",      (-0.95, 1.65, 0.0), 1.82, 4,  add_blob=False),
}

for f in range(1, 1796 + 1):
    # 4-frame smooth blink + reaction blink at beat cuts!
    is_cut_blink = any(abs(f - cf) <= 1 for cf in (237, 503, 870, 1376))
    m38 = (f + 7) % 38
    if is_cut_blink or m38 in (18, 19):
        c1_st = "blink"
    elif m38 in (17, 20):
        c1_st = "half_blink"
    elif f < 237:
        c1_st = "shock"
    elif f < 503:
        c1_st = "nervous"
    elif f < 870:
        c1_st = "cheer"
    elif f < 1064:
        c1_st = "skeptical"
    else:
        c1_st = "dazed"
    for k, cd in cit1_cards.items():
        cd.hide_render = (k != c1_st)
        cd.keyframe_insert(data_path="hide_render", frame=f)

# Citizen 2: Pained near bakery/crisis -> Laugh/Cheer during rallies
cit2_cards = {
    "pained": add_sprite_card("Cit2Pain",  r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit2_pain.png", (-2.95, -0.95, 0.0), 1.80, 14, add_blob=True),
    "cheer":  add_sprite_card("Cit2Cheer", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit2_cheer.png",  (1.55, 2.25, 0.0),   1.82, -16, add_blob=True),
    "blink":  add_sprite_card("Cit2Blk",   r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit2_blink.png",  (1.55, 2.25, 0.0),   1.82, -16, add_blob=False),
}
for f in range(1, 1796 + 1, 2):
    if f < 503:
        c2_st = "pained"
    elif (f + 12) % 44 in (20, 22):
        c2_st = "blink"
    else:
        c2_st = "cheer"
    for k, cd in cit2_cards.items():
        cd.hide_render = (k != c2_st)
        cd.keyframe_insert(data_path="hide_render", frame=f)

# Citizen 3 + Extra Crowd + Kid beside Schoolbooks Table!
def add_blinking_actor(tag, open_img, blink_img, loc, height_m=1.80, rot_z=0.0, phase_off=0):
    co = add_sprite_card(f"{tag}_O", open_img, loc, height_m=height_m, rot_z=rot_z, add_blob=True)
    cb = add_sprite_card(f"{tag}_B", blink_img, loc, height_m=height_m, rot_z=rot_z, add_blob=False)
    for f in range(1, 1796 + 1, 2):
        blk = ((f + phase_off) % 46 in (18, 20))
        co.hide_render = blk
        cb.hide_render = not blk
        co.keyframe_insert(data_path="hide_render", frame=f)
        cb.keyframe_insert(data_path="hide_render", frame=f)
    return co, cb

cit3_o, cit3_b = add_blinking_actor("Cit3", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit3_cheer.png", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit3_blink.png", (-2.25, 2.65, 0.0), 1.78, 18, 11)
cit4_o, cit4_b = add_blinking_actor("Cit4", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit2_cheer.png", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit2_blink.png", (2.65, 2.85, 0.0),  1.80, -24, 29)
cit5_o, cit5_b = add_blinking_actor("Cit5", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit3_nerv.png", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\cit3_blink.png", (0.45, 2.60, 0.0), 1.78, -6, 17)

# Kid actor standing cleanly beside Rewritten Schoolbooks desk (never clipping table!)
kid_o, kid_b = add_blinking_actor("YouthKid", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\kid_shock.png", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\kid_blink.png", (2.15, 0.25, 0.0), 1.48, -10, 5)

# Weight bounce on rally crowd
for f in range(1, 1796 + 1, 4):
    bounce = abs(math.sin(f * 0.28)) * 0.055 if (503 <= f < 870) else 0.0
    for idx_c, (co, cb) in enumerate(((cit3_o, cit3_b), (cit4_o, cit4_b))):
        z_new = 0.90 + (bounce if idx_c % 2 == 0 else 0.055 - bounce)
        co.location[2] = z_new
        cb.location[2] = z_new
        co.keyframe_insert(data_path="location", index=2, frame=f)
        cb.keyframe_insert(data_path="location", index=2, frame=f)

# Set 2 Interior Family (Father + Mother + Kid gathered cleanly around Radio!)
fath_cards = {
    "skeptical": add_sprite_card("FathSkep",  r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\fath_skep.png", (S2X - 0.78, 2.35, 0.0), 1.84, 14, add_blob=True),
    "nervous":   add_sprite_card("FathNerv",  r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\fath_nerv.png",   (S2X - 0.78, 2.35, 0.0), 1.84, 14, add_blob=False),
    "dazed":     add_sprite_card("FathDazed", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\fath_dazed.png",     (S2X - 0.78, 2.35, 0.0), 1.84, 14, add_blob=False),
    "blink":     add_sprite_card("FathBlk",   r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\fath_blink.png",     (S2X - 0.78, 2.35, 0.0), 1.84, 14, add_blob=False),
}
for f in range(1, 1796 + 1, 2):
    mid_piv = (1064 + 1376) // 2
    if (f + 5) % 44 in (20, 22):
        fst = "blink"
    elif f < 1064 + 18:
        fst = "skeptical"
    elif f < mid_piv:
        fst = "nervous"
    else:
        fst = "dazed"
    for k, cd in fath_cards.items():
        cd.hide_render = (k != fst)
        cd.keyframe_insert(data_path="hide_render", frame=f)

mom_o, mom_b = add_blinking_actor("Set2Mom", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\mom_shock.png", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\mom_blink.png", (S2X - 1.52, 2.55, 0.0), 1.78, 18, 19)
lkid_o, lkid_b = add_blinking_actor("Set2Kid", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\kid_dazed.png", r"E:\Yt_Bot\Contenta Bot History\assets\cast_custom_how_hitler_influenced_an_entire_nat_c6824d\kid_blink.png", (S2X - 0.12, 1.95, 0.0), 1.44, -14, 9)

# 2D Cartoon FX Cards synced to story beats!
fx_shock    = add_sprite_card("FxShock",    r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\fx_shock.png",    (-0.65, 0.50, 1.86), height_m=0.62, width_ratio=1.0, emit=0.55, add_blob=False)
fx_burst    = add_sprite_card("FxBurst",    r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\fx_burst.png",    (0.0, 5.45, 2.95),   height_m=1.15, width_ratio=1.0, emit=0.60, add_blob=False)
fx_question = add_sprite_card("FxQuestion", r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\fx_question.png", (-0.95, 1.55, 2.25), height_m=0.65, width_ratio=1.0, emit=0.65, add_blob=False)
fx_wave     = add_sprite_card("FxWave",     r"E:\Yt_Bot\Contenta Bot History\assets\toon_textures\fx_wave.png",     (S2X + 0.12, 2.18, 1.65), height_m=0.88, rot_z=180.0, width_ratio=1.0, emit=0.70, add_blob=False)

for f in range(1, 1796 + 1, 2):
    fx_shock.hide_render    = not (4 <= f <= 237)
    fx_burst.hide_render    = not (503 <= f <= 503 + 18)
    fx_question.hide_render = not (870 <= f <= 1064)
    fx_wave.hide_render     = not (1064 <= f <= 1376 and (f % 16 < 11))
    for fxo in (fx_shock, fx_burst, fx_question, fx_wave):
        fxo.keyframe_insert(data_path="hide_render", frame=f)

# ---------------- Lighting ----------------
sun_data = bpy.data.lights.new("KeySun", type='SUN')
sun_data.energy = 2.8 if is_golden else 3.6
sun_data.color = (1.0, 0.84, 0.64) if is_golden else (1.0, 0.96, 0.89)
sun_obj = bpy.data.objects.new("KeySun", sun_data)
scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(52), math.radians(-22), math.radians(38))

fill_data = bpy.data.lights.new("CoolFill", type='AREA')
fill_data.energy = 850
fill_data.size = 16.0
fill_data.color = (0.48, 0.52, 0.94)
fill_obj = bpy.data.objects.new("CoolFill", fill_data)
scene.collection.objects.link(fill_obj)
fill_obj.location = (-8.0, -7.0, 9.0)
fill_obj.rotation_euler = (math.radians(52), 0, math.radians(-38))

int_lamp = bpy.data.lights.new("ParlorSpot", type='SPOT')
int_lamp.energy = 1900
int_lamp.spot_size = math.radians(65)
int_lamp.spot_blend = 0.45
int_lamp.color = (1.0, 0.86, 0.64)
int_obj = bpy.data.objects.new("ParlorSpot", int_lamp)
scene.collection.objects.link(int_obj)
int_obj.location = (S2X - 2.2, 0.1, 4.4)
int_obj.rotation_euler = (math.radians(52), math.radians(-18), math.radians(-25))

# ---------------- Camera Grammar (Beat-Driven Show-Don't-Tell Cuts & Creeping Push-Ins) ----------------
cam_data = bpy.data.cameras.new("MainCam")
cam_data.lens = 40.0
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 3.2
cam_obj = bpy.data.objects.new("MainCam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

target = bpy.data.objects.new("CamTarget", None)
scene.collection.objects.link(target)
track = cam_obj.constraints.new('TRACK_TO')
track.target = target
track.track_axis = 'TRACK_NEGATIVE_Z'
track.up_axis = 'UP_Y'

# Beat 2 Focus Target frames full Bakery + "BROT 1,000,000 RM" + Cash Wheelbarrow cleanly!
if topic_type == "hitler":
    b2_pos0, b2_tgt0, b2_lens0, b2_dof0, b2_f0 = (-1.15, -6.20, 2.05), (-2.65, -0.45, 1.05), 29.0, 6.0, 5.6
    b2_pos1, b2_tgt1, b2_lens1, b2_dof1, b2_f1 = (-1.30, -5.10, 1.75), (-2.60, -0.45, 1.05), 32.0, 4.9, 4.5
    b3b_pos0, b3b_tgt0, b3b_lens0, b3b_dof0, b3b_f0 = (2.15, -3.95, 1.75), (2.95, 0.25, 1.00), 34.0, 4.3, 3.6
    b3b_pos1, b3b_tgt1, b3b_lens1, b3b_dof1, b3b_f1 = (2.30, -3.10, 1.62), (2.95, 0.25, 1.00), 37.0, 3.5, 3.0
    b4_pos0, b4_tgt0, b4_lens0, b4_dof0, b4_f0 = (-2.40, -6.50, 4.40), (-0.20, 12.00, 6.20), 27.0, 16.0, 8.0
    b4_pos1, b4_tgt1, b4_lens1, b4_dof1, b4_f1 = (-1.65, -4.90, 3.60), (-0.20, 10.50, 5.20), 30.0, 13.0, 6.4
else:
    b2_pos0, b2_tgt0, b2_lens0, b2_dof0, b2_f0 = (-3.40, -7.80, 4.80), (0.00, 6.20, 2.50), 32.0, 14.2, 8.0
    b2_pos1, b2_tgt1, b2_lens1, b2_dof1, b2_f1 = (-2.00, -5.40, 3.60), (0.00, 6.20, 2.35), 35.0, 11.8, 7.0
    b3b_pos0, b3b_tgt0, b3b_lens0, b3b_dof0, b3b_f0 = (-0.85, 2.00, 2.38), (0.00, 5.55, 2.40), 46.0, 3.6, 2.6
    b3b_pos1, b3b_tgt1, b3b_lens1, b3b_dof1, b3b_f1 = (-0.30, 2.75, 2.50), (0.00, 5.55, 2.45), 52.0, 2.9, 2.4
    b4_pos0, b4_tgt0, b4_lens0, b4_dof0, b4_f0 = (-2.40, -2.40, 1.75), (-0.55, 1.95, 1.38), 44.0, 4.8, 2.8
    b4_pos1, b4_tgt1, b4_lens1, b4_dof1, b4_f1 = (-1.65, -1.20, 1.62), (-0.55, 1.95, 1.38), 48.0, 3.3, 2.4

SHOT_KEYS = [
    # 1. Hook CU on shocked newspaper citizen
    (1,               (-0.95, -2.55, 1.42), (-0.65, 0.55, 1.25), 46.0, 3.1, 2.4, False),
    (237-1,  (-0.70, -1.90, 1.46), (-0.65, 0.55, 1.30), 50.0, 2.5, 2.4, False),
    # 2. Setting: Show Hyperinflation / Street Context
    (237,    b2_pos0, b2_tgt0, b2_lens0, b2_dof0, b2_f0, True),
    (503-1,       b2_pos1, b2_tgt1, b2_lens1, b2_dof1, b2_f1, False),
    # 3A. Escalation MS: Orator + Banners + Columns + Spotlights
    (503,         (-1.15, 0.75, 2.35),  (0.00, 5.55, 2.38), 38.0, 4.9, 3.2, True),
    (686-1,   (-0.55, 1.65, 2.45),  (0.00, 5.55, 2.44), 43.0, 4.0, 2.8, False),
    # 3B. Escalation Mid-Cut: Show Rewritten Schoolbooks & Youth
    (686,     b3b_pos0, b3b_tgt0, b3b_lens0, b3b_dof0, b3b_f0, True),
    (870-1,       b3b_pos1, b3b_tgt1, b3b_lens1, b3b_dof1, b3b_f1, False),
    # 4. Mystery Beat: Show Town Rooftop Radio Tower & Glowing Houses
    (870,         b4_pos0, b4_tgt0, b4_lens0, b4_dof0, b4_f0, True),
    (1064-1,       b4_pos1, b4_tgt1, b4_lens1, b4_dof1, b4_f1, False),
    # 5. Pivot Hard Cut: Full Family + Volksempfaenger Radio + Parlor Window & Rug!
    (1064,         (S2X - 0.30, -3.20, 1.65), (S2X - 0.20, 2.35, 1.25), 29.0, 5.6, 4.2, True),
    (1376-1,       (S2X - 0.05, -2.05, 1.55), (S2X - 0.05, 2.45, 1.28), 33.0, 4.5, 3.4, False),
    # 6. Payoff & Closing Pull-out across synchronized Plaza
    (1376,         (-2.80, -6.50, 4.20), (0.00, 5.20, 2.25), 34.0, 12.0, 5.8, True),
    (1796,  (-1.80, -4.80, 3.40), (0.00, 5.20, 2.15), 38.0, 10.2, 5.2, False),
]

cut_frames = set()
for fr, pos, tgt, lens, dof_d, fstop, is_cut in SHOT_KEYS:
    fr = max(1, min(1796, fr))
    cam_obj.location = pos
    cam_obj.keyframe_insert(data_path="location", frame=fr)
    target.location = tgt
    target.keyframe_insert(data_path="location", frame=fr)
    cam_data.lens = lens
    cam_data.keyframe_insert(data_path="lens", frame=fr)
    cam_data.dof.focus_distance = dof_d
    cam_data.keyframe_insert(data_path="dof.focus_distance", frame=fr)
    cam_data.dof.aperture_fstop = fstop
    cam_data.keyframe_insert(data_path="dof.aperture_fstop", frame=fr)
    if is_cut:
        cut_frames.add(fr)

for holder in (cam_obj, target, cam_data):
    if holder.animation_data and holder.animation_data.action:
        for fc in holder.animation_data.action.fcurves:
            kps = fc.keyframe_points
            for idx_k, kp in enumerate(kps):
                nxt_fr = int(round(kps[idx_k + 1].co[0])) if idx_k + 1 < len(kps) else -1
                kp.interpolation = 'CONSTANT' if nxt_fr in cut_frames else 'BEZIER'

# ---------------- Compositor: Ink + Haze + Bloom + Grade + Vignette ----------------
scene.use_nodes = True
ct = scene.node_tree
cn = ct.nodes
cl = ct.links
cn.clear()

rl = cn.new('CompositorNodeRLayers')
comp = cn.new('CompositorNodeComposite')

mist_mul = cn.new('CompositorNodeMath')
mist_mul.operation = 'MULTIPLY'
mist_mul.inputs[1].default_value = 0.40
cl.new(rl.outputs['Mist'], mist_mul.inputs[0])

mix_haze = cn.new('CompositorNodeMixRGB')
mix_haze.blend_type = 'MIX'
mix_haze.inputs[2].default_value = horizon_col
cl.new(mist_mul.outputs['Value'], mix_haze.inputs['Fac'])
cl.new(rl.outputs['Image'], mix_haze.inputs['Image'])

sob_norm = cn.new('CompositorNodeFilter')
sob_norm.filter_type = 'SOBEL'
cl.new(rl.outputs['Normal'], sob_norm.inputs['Image'])

norm_sub = cn.new('CompositorNodeMath')
norm_sub.operation = 'SUBTRACT'
norm_sub.inputs[1].default_value = 0.34
cl.new(sob_norm.outputs['Image'], norm_sub.inputs[0])

norm_gain = cn.new('CompositorNodeMath')
norm_gain.operation = 'MULTIPLY'
norm_gain.use_clamp = True
norm_gain.inputs[1].default_value = 4.5
cl.new(norm_sub.outputs['Value'], norm_gain.inputs[0])

sob_mist = cn.new('CompositorNodeFilter')
sob_mist.filter_type = 'SOBEL'
cl.new(rl.outputs['Mist'], sob_mist.inputs['Image'])

mist_sub = cn.new('CompositorNodeMath')
mist_sub.operation = 'SUBTRACT'
mist_sub.inputs[1].default_value = 0.035
cl.new(sob_mist.outputs['Image'], mist_sub.inputs[0])

mist_gain = cn.new('CompositorNodeMath')
mist_gain.operation = 'MULTIPLY'
mist_gain.use_clamp = True
mist_gain.inputs[1].default_value = 14.0
cl.new(mist_sub.outputs['Value'], mist_gain.inputs[0])

edge_max = cn.new('CompositorNodeMath')
edge_max.operation = 'MAXIMUM'
edge_max.use_clamp = True
cl.new(norm_gain.outputs['Value'], edge_max.inputs[0])
cl.new(mist_gain.outputs['Value'], edge_max.inputs[1])

crypto = cn.new('CompositorNodeCryptomatteV2')
crypto.source = 'RENDER'
crypto.layer_name = 'ViewLayer.CryptoObject'
crypto.matte_id = ",".join(NOINK_NAMES)
cl.new(rl.outputs['Image'], crypto.inputs['Image'])

noink_dilate = cn.new('CompositorNodeDilateErode')
noink_dilate.mode = 'DISTANCE'
noink_dilate.distance = 2
cl.new(crypto.outputs['Matte'], noink_dilate.inputs['Mask'])

inv_noink = cn.new('CompositorNodeMath')
inv_noink.operation = 'SUBTRACT'
inv_noink.use_clamp = True
inv_noink.inputs[0].default_value = 1.0
cl.new(noink_dilate.outputs['Mask'], inv_noink.inputs[1])

ink_fac = cn.new('CompositorNodeMath')
ink_fac.operation = 'MULTIPLY'
ink_fac.use_clamp = True
cl.new(edge_max.outputs['Value'], ink_fac.inputs[0])
cl.new(inv_noink.outputs['Value'], ink_fac.inputs[1])

ink_opacity = cn.new('CompositorNodeMath')
ink_opacity.operation = 'MULTIPLY'
ink_opacity.use_clamp = True
ink_opacity.inputs[1].default_value = 0.85
cl.new(ink_fac.outputs['Value'], ink_opacity.inputs[0])

mix_ink = cn.new('CompositorNodeMixRGB')
mix_ink.blend_type = 'MIX'
mix_ink.inputs[2].default_value = (0.043, 0.039, 0.047, 1.0)
cl.new(ink_opacity.outputs['Value'], mix_ink.inputs['Fac'])
cl.new(mix_haze.outputs['Image'], mix_ink.inputs['Image'])

glare = cn.new('CompositorNodeGlare')
glare.glare_type = 'FOG_GLOW'
glare.quality = 'MEDIUM'
glare.threshold = 1.05
glare.size = 6
glare.mix = 0.0
cl.new(mix_ink.outputs['Image'], glare.inputs['Image'])

cb = cn.new('CompositorNodeColorBalance')
cb.correction_method = 'LIFT_GAMMA_GAIN'
cb.lift = (1.01, 0.995, 1.015)
cb.gamma = (1.02, 1.01, 0.995)
cb.gain = (1.04, 1.02, 0.98)
cl.new(glare.outputs['Image'], cb.inputs['Image'])

vig_mask = cn.new('CompositorNodeEllipseMask')
vig_mask.width = 0.88
vig_mask.height = 0.88
vig_blur = cn.new('CompositorNodeBlur')
vig_blur.size_x = 340
vig_blur.size_y = 340
cl.new(vig_mask.outputs['Mask'], vig_blur.inputs['Image'])

vig_mix = cn.new('CompositorNodeMixRGB')
vig_mix.blend_type = 'MIX'
vig_mix.inputs[1].default_value = (0.84, 0.82, 0.86, 1.0)
cl.new(vig_blur.outputs['Image'], vig_mix.inputs['Fac'])

final_mul = cn.new('CompositorNodeMixRGB')
final_mul.blend_type = 'MULTIPLY'
final_mul.inputs['Fac'].default_value = 0.85
cl.new(cb.outputs['Image'], final_mul.inputs[1])
cl.new(vig_mix.outputs['Image'], final_mul.inputs[2])

cl.new(final_mul.outputs['Image'], comp.inputs['Image'])

# 4-frame White Hook Flash
for df, ex_val in ((0, 3.0), (1, 1.9), (2, 0.9), (3, 0.3)):
    fr_f = min(1796, 237 + df)
    scene.view_settings.exposure = ex_val
    scene.view_settings.keyframe_insert(data_path="exposure", frame=fr_f)
for fr_ok in (max(1, 237 - 1), min(1796, 237 + 4)):
    scene.view_settings.exposure = 0.0
    scene.view_settings.keyframe_insert(data_path="exposure", frame=fr_ok)

print("[*] Rendering Detailed Show-Don't-Tell 3D Toon World in Blender 4.2 EEVEE-Next...")

scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 92
for fr, fn in [(15, 'v2_hook.jpg'), (242, 'v2_hyperinflation.jpg'), (508, 'v2_rally.jpg'), (691, 'v2_books.jpg'), (875, 'v2_mystery.jpg'), (1081, 'v2_radio.jpg')]:
    scene.frame_set(min(scene.frame_end, max(1, fr)))
    scene.render.filepath = r"E:\Yt_Bot\Contenta Bot History\scratch\inspect_frames" + "\\" + fn
    bpy.ops.render.render(write_still=True)

print("[+] 3D Toon World render complete ->", r"E:\Yt_Bot\Contenta Bot History\output\raw_3d_custom_how_hitler_influenced_an_entire_nat_c6824d.mp4")
