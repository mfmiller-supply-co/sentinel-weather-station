"""Phase 7 Photorealistic Product Visualization Pipeline (Blender 5.3 — Physical Sky & Studio Lighting).

Imports the actual engineered glTF/GLB CAD assemblies from exports/ directly into
Blender, applies physically plausible PBR materials (Fresnel-mixed architectural
polycarbonate, textured matte clapboard siding, micro-roughness TPE/ABS/metals),
lights outdoor scenes with a raking Nishita physical sky + golden afternoon sun
and studio views with a sculptural 3-point softbox cyclorama, saves the interactive
.blend file, and renders all 8 product views into renders/.

Run from repository root:
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --python renders/render_blender.py
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
EXPORTS_DIR = ROOT / "exports"
RENDERS_DIR = ROOT / "renders"
RENDERS_DIR.mkdir(parents=True, exist_ok=True)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_render_engine(
    samples: int = 64,
    res_x: int = 1600,
    res_y: int = 1200,
    exposure: float = -0.35,
) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 12
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def make_pbr_material(
    name: str,
    base_color: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.35,
    specular: float = 0.5,
    coat: float = 0.0,
    noise_bump: float = 0.0,
    noise_scale: float = 250.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat

    if noise_bump > 0.0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = noise_bump
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_clear_polycarbonate_material() -> bpy.types.Material:
    """Architectural Fresnel-mixed optical polycarbonate: crystal-clear view of PCBs + crisp edge highlights."""
    mat = bpy.data.materials.new(name="ClearPolycarbonate")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.94, 0.97, 0.98, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.045

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.16

    # Keep interior visibility high (cap reflectivity at ~0.35 on grazing edges, ~0.05 head-on)
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.0
    map_r.inputs["From Max"].default_value = 1.0
    map_r.inputs["To Min"].default_value = 0.05
    map_r.inputs["To Max"].default_value = 0.42

    nt.links.new(lw.outputs["Fresnel"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_clapboard_siding_material() -> bpy.types.Material:
    """Matte painted residential fiber-cement / cedar clapboard siding with subtle horizontal wood grain."""
    mat = bpy.data.materials.new(name="ResidentialSiding")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.8, 1.8, 16.0)  # Stretched horizontal wood/brush grain

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.72

    # Rich slate-blue/charcoal architectural siding tone so white mast, louvers & clear lid pop
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.11, 0.15, 0.19, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.17, 0.22, 0.27, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_material_library() -> dict[str, bpy.types.Material]:
    return {
        "clear_pc": make_clear_polycarbonate_material(),
        "tpe_black": make_pbr_material(
            "TPEBlackRubber", (0.025, 0.026, 0.029, 1.0), metallic=0.0, roughness=0.78, specular=0.25, noise_bump=0.04, noise_scale=400.0
        ),
        "abs_black": make_pbr_material(
            "MatteBlackABS", (0.032, 0.034, 0.038, 1.0), metallic=0.0, roughness=0.52, specular=0.35, noise_bump=0.03, noise_scale=350.0
        ),
        "pcb_green": make_pbr_material(
            "PCBGreen", (0.015, 0.24, 0.075, 1.0), metallic=0.08, roughness=0.28, coat=0.45
        ),
        "pcb_blue": make_pbr_material(
            "PCBBlue", (0.015, 0.11, 0.34, 1.0), metallic=0.08, roughness=0.28, coat=0.45
        ),
        "aluminum_white": make_pbr_material(
            "WhitePowderCoatAlu", (0.86, 0.87, 0.86, 1.0), metallic=0.04, roughness=0.34, coat=0.18, noise_bump=0.015, noise_scale=500.0
        ),
        "aluminum_raw": make_pbr_material(
            "Brushed6061Alu", (0.70, 0.72, 0.75, 1.0), metallic=0.92, roughness=0.28, noise_bump=0.02, noise_scale=600.0
        ),
        "stainless_316": make_pbr_material(
            "Stainless316", (0.76, 0.77, 0.78, 1.0), metallic=0.97, roughness=0.18
        ),
        "shield_white": make_pbr_material(
            "UVWhiteABS", (0.89, 0.89, 0.87, 1.0), metallic=0.0, roughness=0.28, specular=0.45, coat=0.15
        ),
        "dark_anodized": make_pbr_material(
            "DarkAnodizedAlu", (0.045, 0.048, 0.055, 1.0), metallic=0.72, roughness=0.30
        ),
        "weipu_blue_black": make_pbr_material(
            "WeipuDarkBlue", (0.03, 0.14, 0.38, 1.0), metallic=0.0, roughness=0.36, coat=0.15
        ),
        "cable_black": make_pbr_material(
            "CableUVBlack", (0.022, 0.023, 0.025, 1.0), metallic=0.0, roughness=0.48, specular=0.35
        ),
        "ground_green": make_pbr_material(
            "GroundWireGreen", (0.025, 0.34, 0.09, 1.0), metallic=0.0, roughness=0.42
        ),
        "rf_shield": make_pbr_material(
            "NickelRFShield", (0.68, 0.69, 0.70, 1.0), metallic=0.96, roughness=0.22
        ),
        "siding_paint": make_clapboard_siding_material(),
        "studio_floor": make_pbr_material(
            "StudioBackdrop", (0.14, 0.16, 0.19, 1.0), metallic=0.0, roughness=0.82, specular=0.2
        ),
    }


def assign_materials_by_name(mats: dict[str, bpy.types.Material]) -> None:
    """Assign realistic materials to imported CAD meshes using preserved build123d labels."""
    for obj in bpy.data.objects:
        if obj.type != "MESH" or "siding" in obj.name.lower():
            continue
        nm = obj.name.lower()
        if "clear_lid" in nm or "base_pc" in nm or "optical_dome" in nm:
            mat = mats["clear_pc"]
        elif "tpe_liner" in nm or "epdm" in nm or "weather_cap" in nm:
            mat = mats["tpe_black"]
        elif "abs_mounting_plate" in nm or "skintop" in nm or "rg15_housing" in nm:
            mat = mats["abs_black"]
        elif "weipu" in nm:
            mat = mats["weipu_blue_black"]
        elif "carrier_pcb" in nm:
            mat = mats["pcb_blue"]
        elif "esp32_poe_iso_pcb" in nm or "sht45_5665_pcb" in nm or "bmp390_4816_pcb" in nm or "ltc4311" in nm:
            mat = mats["pcb_green"]
        elif "wroom" in nm or "rj45" in nm or "usb" in nm or "uext" in nm or "dcdc" in nm:
            mat = mats["rf_shield"]
        elif "jpipe" in nm:
            mat = mats["aluminum_white"]
        elif "davis_7714_white" in nm or "eth_sp_g2_housing" in nm or "shield_sensor_mount" in nm:
            mat = mats["shield_white"]
        elif "davis_6410" in nm:
            mat = mats["dark_anodized"]
        elif "mast_saddle" in nm or "rg15_standoff" in nm or "mast_bracket" in nm:
            mat = mats["aluminum_raw"]
        elif "ground_bond" in nm:
            mat = mats["ground_green"]
        elif "cat6" in nm or "sensor_" in nm or "cable" in nm:
            mat = mats["cable_black"]
        elif any(k in nm for k in ("ubolt", "bolt", "standoff", "washer", "lag", "hinge", "tie_rod", "nut")):
            mat = mats["stainless_316"]
        elif "latch" in nm:
            mat = mats["tpe_black"]
        else:
            mat = mats["aluminum_raw"]
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        for poly in obj.data.polygons:
            poly.use_smooth = True


def import_cad_glb(glb_path: Path, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    """Import a build123d glTF binary (.glb) — build123d already exports in meters."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    meshes = [o for o in imported if o.type == "MESH"]
    if meshes:
        pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        if max((mx - mn).x, (mx - mn).y, (mx - mn).z) > 20.0:
            for r in [o for o in imported if o.parent is None]:
                r.scale = (0.001, 0.001, 0.001)
            bpy.context.view_layer.update()
    assign_materials_by_name(mats)
    return imported


def add_residential_siding_wall(mats: dict[str, bpy.types.Material]) -> None:
    """Create realistic matte painted horizontal lap clapboard siding + corner trim board at Y = 0."""
    plank_h = 0.165  # 6.5 in lap exposure
    wall_w = 3.4
    for idx in range(-6, 14):
        z0 = idx * plank_h
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.015, z0))
        plank = bpy.context.active_object
        plank.name = f"siding_plank_{idx}"
        plank.scale = (wall_w, 0.022, plank_h + 0.012)
        plank.rotation_euler = (math.radians(-4.5), 0.0, 0.0)
        plank.data.materials.append(mats["siding_paint"])

    # Clean white vertical exterior trim board far right for residential architectural context
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.28, 0.006, 0.65))
    trim = bpy.context.active_object
    trim.name = "siding_corner_trim"
    trim.scale = (0.11, 0.026, 3.2)
    trim.data.materials.append(mats["aluminum_white"])


def setup_outdoor_daylight() -> None:
    """Physically accurate golden-afternoon Nishita sky + crisp raking sunlight (zero flat front glare)."""
    world = bpy.data.worlds.new("OutdoorPhysicalSky")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(1.2)
    sky.sun_intensity = 0.85
    sky.sun_elevation = math.radians(28.0)   # Raking afternoon sun for deep architectural shadows
    sky.sun_rotation = math.radians(122.0)   # Cross-lighting from upper-right-front across siding & louvers
    sky.altitude = 320.0                     # Pennsylvania elevation (~1050 ft)
    sky.air_density = 1.15
    bg.inputs["Strength"].default_value = 0.35

    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Gentle cool sky bounce card from far left (never in front of clear lid reflection!)
    bounce_data = bpy.data.lights.new("SkyBounce", type="AREA")
    bounce_data.energy = 28.0
    bounce_data.color = (0.78, 0.88, 1.0)
    bounce_data.size = 1.8
    bounce = bpy.data.objects.new("SkyBounce", bounce_data)
    bpy.context.collection.objects.link(bounce)
    bounce.location = (-1.6, 1.2, 0.9)
    bounce.rotation_euler = (Vector((0.0, 0.35, 0.50)) - bounce.location).to_track_quat("-Z", "Y").to_euler()


def setup_studio_lighting(mats: dict[str, bpy.types.Material]) -> None:
    """High-contrast dark-slate studio product photography rig (3-point softbox key/rim/fill)."""
    world = bpy.data.worlds.new("StudioDarkSlate")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.09, 0.11, 0.135, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm Key Softbox (upper right-front 45 deg)
    key_d = bpy.data.lights.new("StudioKey", type="AREA")
    key_d.shape = "RECTANGLE"
    key_d.size = 1.4
    key_d.size_y = 2.0
    key_d.energy = 165.0
    key_d.color = (1.0, 0.96, 0.91)
    key = bpy.data.objects.new("StudioKey", key_d)
    bpy.context.collection.objects.link(key)
    key.location = (1.6, 1.5, 1.5)
    key.rotation_euler = (Vector((0.0, 0.30, 0.50)) - key.location).to_track_quat("-Z", "Y").to_euler()

    # Cool Rim Edge Strip (back-left to carve crisp highlights on white louvers, metal & glass)
    rim_d = bpy.data.lights.new("StudioRim", type="AREA")
    rim_d.shape = "RECTANGLE"
    rim_d.size = 0.5
    rim_d.size_y = 2.4
    rim_d.energy = 140.0
    rim_d.color = (0.76, 0.87, 1.0)
    rim = bpy.data.objects.new("StudioRim", rim_d)
    bpy.context.collection.objects.link(rim)
    rim.location = (-1.5, -0.45, 0.95)
    rim.rotation_euler = (Vector((0.0, 0.30, 0.50)) - rim.location).to_track_quat("-Z", "Y").to_euler()

    # Low subtle fill from lower-left-front so matte black PCBs/ABS retain detail
    fill_d = bpy.data.lights.new("StudioFill", type="AREA")
    fill_d.size = 1.6
    fill_d.energy = 32.0
    fill_d.color = (0.85, 0.90, 0.98)
    fill = bpy.data.objects.new("StudioFill", fill_d)
    bpy.context.collection.objects.link(fill)
    fill.location = (-1.4, 1.6, 0.25)
    fill.rotation_euler = (Vector((0.0, 0.30, 0.45)) - fill.location).to_track_quat("-Z", "Y").to_euler()


def render_camera(
    out_file: Path,
    cam_pos: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float = 48.0,
    fstop: float | None = None,
) -> None:
    cam_data = bpy.data.cameras.new("RenderCam")
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.005
    cam_data.clip_end = 50.0
    if fstop is not None:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = (Vector(target) - Vector(cam_pos)).length
        cam_data.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new("RenderCam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = Vector(cam_pos)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    bpy.context.scene.render.filepath = str(out_file)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)


def render_all_views(save_blend_only: bool = False) -> None:
    # 1. Outdoor assembled views against matte slate residential clapboard siding (Nishita physical sky)
    clear_scene()
    configure_render_engine(samples=64, res_x=1500, res_y=1125, exposure=-0.30)
    mats = build_material_library()
    setup_outdoor_daylight()
    add_residential_siding_wall(mats)
    import_cad_glb(EXPORTS_DIR / "sentinel_station_assembled.glb", mats)

    # Save interactive ready-to-open Blender 5.3 scene with hero camera active
    hero_cam_data = bpy.data.cameras.new("HeroCamera")
    hero_cam_data.lens = 35.0
    hero_cam_data.clip_start = 0.005
    hero_cam_data.clip_end = 50.0
    hero_cam = bpy.data.objects.new("HeroCamera", hero_cam_data)
    bpy.context.collection.objects.link(hero_cam)
    hero_cam.location = Vector((1.05, 1.82, 0.70))
    hero_cam.rotation_euler = (Vector((0.0, 0.28, 0.52)) - hero_cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = hero_cam
    blend_path = RENDERS_DIR / "sentinel_weather_station.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print("Saved interactive Blender scene:", blend_path)
    if save_blend_only:
        return
    bpy.data.objects.remove(hero_cam, do_unlink=True)
    bpy.data.cameras.remove(hero_cam_data, do_unlink=True)
    outdoor_only = "--outdoor-only" in sys.argv

    # View 1: Hero assembled station on textured residential siding
    render_camera(
        RENDERS_DIR / "01_assembled_siding.png",
        cam_pos=(1.05, 1.82, 0.70),
        target=(0.0, 0.28, 0.52),
        lens_mm=35.0,
        fstop=5.6,
    )
    # View 2: Transparent enclosure close-up with crystal-clear view of ESP32 & Carrier PCB
    render_camera(
        RENDERS_DIR / "02_transparent_enclosure_closeup.png",
        cam_pos=(0.16, 0.72, 0.55),
        target=(0.0, 0.37, 0.52),
        lens_mm=65.0,
        fstop=4.0,
    )
    # View 6: Rear mounting hardware (wall plate, lag bolts, mast saddle, U-bolts)
    render_camera(
        RENDERS_DIR / "06_rear_mounting_hardware.png",
        cam_pos=(-0.86, 0.48, 0.38),
        target=(0.0, 0.20, 0.30),
        lens_mm=36.0,
        fstop=5.6,
    )
    # View 7: Cable routing & drip-loop detail (ETH-SP-G2 + bottom glands/Weipu SP13)
    render_camera(
        RENDERS_DIR / "07_cable_routing.png",
        cam_pos=(0.45, 0.88, 0.28),
        target=(0.01, 0.35, 0.28),
        lens_mm=52.0,
        fstop=4.5,
    )

    # 2. Open enclosure outdoor view (115 deg left-swung lid)
    clear_scene()
    configure_render_engine(samples=64, res_x=1500, res_y=1125, exposure=-0.30)
    mats = build_material_library()
    setup_outdoor_daylight()
    add_residential_siding_wall(mats)
    import_cad_glb(EXPORTS_DIR / "sentinel_station_open_enclosure.glb", mats)
    render_camera(
        RENDERS_DIR / "03_open_enclosure.png",
        cam_pos=(0.24, 0.80, 0.58),
        target=(-0.03, 0.38, 0.52),
        lens_mm=52.0,
        fstop=4.5,
    )
    if outdoor_only:
        print("Outdoor siding renders + .blend refreshed cleanly.")
        return

    # 3. Studio Exploded Assembly view (dark-slate 3-point softbox lighting)
    clear_scene()
    configure_render_engine(samples=64, res_x=1600, res_y=1100, exposure=-0.20)
    mats = build_material_library()
    setup_studio_lighting(mats)
    import_cad_glb(EXPORTS_DIR / "sentinel_station_exploded.glb", mats)
    render_camera(
        RENDERS_DIR / "04_exploded_assembly.png",
        cam_pos=(1.35, 2.12, 0.90),
        target=(0.0, 0.34, 0.55),
        lens_mm=36.0,
    )

    # 4. Studio Radiation Shield Cutaway (Davis 7714 + SHT45/BMP390)
    clear_scene()
    configure_render_engine(samples=64, res_x=1400, res_y=1050, exposure=-0.25)
    mats = build_material_library()
    setup_studio_lighting(mats)
    import_cad_glb(EXPORTS_DIR / "sentinel_radiation_shield_cutaway.glb", mats)
    render_camera(
        RENDERS_DIR / "05_sensor_modules_shield_cutaway.png",
        cam_pos=(0.26, -0.36, 0.16),
        target=(-0.03, 0.0, 0.0),
        lens_mm=52.0,
        fstop=4.0,
    )

    # 5. Studio Maintenance Detail (unmated Weipu SP13 plugs + unseated ESP32)
    clear_scene()
    configure_render_engine(samples=64, res_x=1500, res_y=1125, exposure=-0.20)
    mats = build_material_library()
    setup_studio_lighting(mats)
    import_cad_glb(EXPORTS_DIR / "sentinel_station_maintenance.glb", mats)
    render_camera(
        RENDERS_DIR / "08_mechanical_details_maintenance.png",
        cam_pos=(0.30, 0.78, 0.44),
        target=(-0.02, 0.37, 0.48),
        lens_mm=56.0,
        fstop=4.0,
    )
    print("All 8 upgraded photorealistic Blender renders completed in", RENDERS_DIR)


if __name__ == "__main__":
    render_all_views(save_blend_only="--save-blend-only" in sys.argv)
