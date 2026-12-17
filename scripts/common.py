"""
common.py  -  shared helpers for the NECTARA ad (headless bpy, Blender 5.x).

Scale: 1 Blender unit = 10 cm (jar is ~0.93 wide). Because the scene is 10x real size,
an f-stop of 0.28 gives the same blur as a real f/2.8 macro lens.

Contents: scene / render setup, node helpers, materials (honey, glass, wax, paper, wood,
travertine, label), mesh helpers (lathe), lights, camera + handheld shake.
"""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "textures")
FPS = 24

# ---- palette (sRGB hex) ---------------------------------------------------------
CREAM = "#EDE4CF"
HONEY = "#D9920F"
BROWN = "#4A2E17"


def hexc(h, a=1.0):
    """sRGB hex -> linear RGBA tuple for shader inputs."""
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], a)


# ---- scene / render -------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.unit_settings.scale_length = 0.1
    return sc


def setup_render(sc, scale=50, samples=None, mblur=True):
    """Cycles CPU + OpenImageDenoise. scale is % of 1920x1080."""
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, scale
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 15
    r.use_motion_blur = mblur
    r.motion_blur_shutter = 0.5
    r.use_persistent_data = True
    r.threads_mode = "AUTO"
    c = sc.cycles
    c.device = "CPU"
    c.samples = samples or int(os.environ.get("NECTARA_SAMPLES", 20))
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03
    c.adaptive_min_samples = 8
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.denoising_prefilter = "FAST"
    c.max_bounces = 10
    c.diffuse_bounces = 3
    c.glossy_bounces = 4
    c.transmission_bounces = 8
    c.transparent_max_bounces = 12
    c.volume_bounces = 0
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.sample_clamp_indirect = 6.0
    c.sample_clamp_direct = 0.0
    c.blur_glossy = 0.6
    c.pixel_filter_type = "BLACKMAN_HARRIS"
    c.filter_width = 1.5
    try:
        c.use_light_tree = True
    except Exception:
        pass
    v = sc.view_settings
    v.view_transform = os.environ.get("NECTARA_VIEW", "Filmic")   # Filmic keeps backlit honey golden (AgX skews it salmon)
    for look in (os.environ.get("NECTARA_LOOK", ""), "AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            v.look = look
            break
        except Exception:
            pass
    v.exposure = 0.0
    v.gamma = 1.0
    sc.display_settings.display_device = "sRGB"
    return sc


def set_world(sc, color=(0.9, 0.78, 0.6), strength=0.25):
    w = bpy.data.worlds.new("WORLD")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength
    sc.world = w
    return w


def collection(name, parent=None):
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col


def link(ob, col=None):
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


# ---- node helper ---------------------------------------------------------------
class NT:
    """Tiny wrapper to build shader node trees in a few lines."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.nt.nodes.clear()
        self.out = self.nt.nodes.new("ShaderNodeOutputMaterial")

    def node(self, typ, **props):
        n = self.nt.nodes.new(typ)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def set(self, sock, val):
        if val is None:
            return
        if isinstance(val, bpy.types.NodeSocket):
            self.nt.links.new(val, sock)
        else:
            if hasattr(sock, "default_value"):
                try:
                    sock.default_value = val
                except Exception:
                    if isinstance(val, (int, float)):
                        sock.default_value = (val, val, val, 1.0)[: len(sock.default_value)]
                    else:
                        raise

    def math(self, op, a, b=None, c=None, clamp=False):
        if op == "SMOOTHSTEP":      # smoothstep(edge0=a, edge1=b, x=c) via Map Range
            n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
            self.set(n.inputs["Value"], c)
            self.set(n.inputs["From Min"], a)
            self.set(n.inputs["From Max"], b)
            return n.outputs[0]
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.set(n.inputs[0], a)
        if b is not None:
            self.set(n.inputs[1], b)
        if c is not None:
            self.set(n.inputs[2], c)
        return n.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        n.clamp_factor = True
        self.set(n.inputs["Factor"], fac)
        self.set(n.inputs[6], a)
        self.set(n.inputs[7], b)
        return n.outputs[2]

    def mixf(self, fac, a, b):
        n = self.node("ShaderNodeMix", data_type="FLOAT")
        self.set(n.inputs[0], fac)
        self.set(n.inputs[2], a)
        self.set(n.inputs[3], b)
        return n.outputs[0]

    def mixs(self, fac, a, b):
        n = self.node("ShaderNodeMixShader")
        self.set(n.inputs[0], fac)
        self.nt.links.new(a, n.inputs[1])
        self.nt.links.new(b, n.inputs[2])
        return n.outputs[0]

    def adds(self, a, b):
        n = self.node("ShaderNodeAddShader")
        self.nt.links.new(a, n.inputs[0])
        self.nt.links.new(b, n.inputs[1])
        return n.outputs[0]

    def ramp(self, fac, stops, interp="LINEAR"):
        n = self.node("ShaderNodeValToRGB")
        cr = n.color_ramp
        cr.interpolation = interp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = c if len(c) == 4 else (*c, 1)
        self.set(n.inputs[0], fac)
        return n.outputs[0]

    def coord(self, kind="Object", obj=None):
        n = self.node("ShaderNodeTexCoord")
        if obj is not None:
            n.object = obj
        return n.outputs[kind]

    def mapping(self, vec, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        n = self.node("ShaderNodeMapping")
        self.set(n.inputs[0], vec)
        n.inputs[1].default_value = loc
        n.inputs[2].default_value = rot
        n.inputs[3].default_value = scale
        return n.outputs[0]

    def noise(self, vec, scale=5.0, detail=3.0, rough=0.5, distortion=0.0, out="Fac"):
        n = self.node("ShaderNodeTexNoise")
        self.set(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = distortion
        return n.outputs[0] if out == "Fac" else n.outputs[1]

    def voronoi(self, vec, scale=5.0, feature="F1", out=0, randomness=1.0):
        n = self.node("ShaderNodeTexVoronoi", feature=feature)
        self.set(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Randomness"].default_value = randomness
        return n.outputs[out]

    def bump(self, height, strength=0.3, distance=0.01, normal=None):
        n = self.node("ShaderNodeBump")
        self.set(n.inputs["Height"], height)
        n.inputs["Strength"].default_value = strength
        n.inputs["Distance"].default_value = distance
        if normal is not None:
            self.nt.links.new(normal, n.inputs["Normal"])
        return n.outputs[0]

    def sep(self, vec):
        n = self.node("ShaderNodeSeparateXYZ")
        self.set(n.inputs[0], vec)
        return n.outputs

    def principled(self, **inputs):
        n = self.node("ShaderNodeBsdfPrincipled")
        for k, v in inputs.items():
            self.set(n.inputs[k.replace("_", " ")], v)
        return n

    def transparent(self, color=(1, 1, 1, 1)):
        n = self.node("ShaderNodeBsdfTransparent")
        self.set(n.inputs[0], color)
        return n.outputs[0]

    def emission(self, color, strength=1.0):
        n = self.node("ShaderNodeEmission")
        self.set(n.inputs[0], color)
        self.set(n.inputs[1], strength)
        return n.outputs[0]

    def lightpath(self, name="Is Shadow Ray"):
        return self.node("ShaderNodeLightPath").outputs[name]

    def surface(self, shader):
        self.nt.links.new(shader, self.out.inputs["Surface"])

    def volume(self, shader):
        self.nt.links.new(shader, self.out.inputs["Volume"])


# ---- materials -----------------------------------------------------------------
def mat_honey(name="MAT_Honey", density=4.5, color=(0.97, 0.78, 0.10), rough=0.03,
              glow=0.0, shadow_tint=(1.0, 0.80, 0.42), volume=True, surface_tint=(1.0, 0.62, 0.12)):
    """Real honey: clear dielectric (IOR 1.49) + amber volume absorption, so thin threads go
    pale gold and deep honey goes dark amber. Shadow rays pass through tinted (cheap fake caustic).
    Thin darker streaks come from a stretched noise mixed into the absorption density."""
    m = NT(name)
    co = m.coord("Object")
    # faint surface waviness = viscous flow lines, breaks up the perfect-CG highlight
    streak = m.noise(m.mapping(co, scale=(3.0, 3.0, 22.0)), scale=6.0, detail=2.0)
    bmp = m.bump(streak, strength=0.05, distance=0.004)
    # volume=False: tint at the surface instead (for thousands of instanced cells, where nested
    # volumes would make Cycles' camera volume-stack search crawl)
    p = m.principled(Base_Color=(1, 1, 1, 1) if volume else (*surface_tint, 1), Roughness=rough, IOR=1.49,
                     Transmission_Weight=1.0, Normal=bmp)
    if glow > 0:
        p.inputs["Emission Color"].default_value = (*color, 1)
        p.inputs["Emission Strength"].default_value = glow
        m.mat.cycles.emission_sampling = "NONE"     # a look, not a light: keep it out of the light tree
    sh = m.mixs(m.lightpath("Is Shadow Ray"), p.outputs[0], m.transparent((*shadow_tint, 1)))
    m.surface(sh)
    if not volume:
        return m.mat
    ab = m.node("ShaderNodeVolumeAbsorption")
    ab.inputs["Color"].default_value = (*color, 1)
    dens = m.math("MULTIPLY", m.mixf(streak, 0.8, 1.25), density)
    m.set(ab.inputs["Density"], dens)
    m.volume(ab.outputs[0])
    return m.mat


def mat_bubble(name="MAT_Bubble"):
    """Air bubble inside honey: dielectric with inverse IOR (1/1.49)."""
    m = NT(name)
    p = m.principled(Base_Color=(1, 1, 1, 1), Roughness=0.0, IOR=0.67, Transmission_Weight=1.0)
    sh = m.mixs(m.lightpath("Is Shadow Ray"), p.outputs[0], m.transparent())
    m.surface(sh)
    return m.mat


def mat_glass(name="MAT_Glass"):
    """Thick soda-lime glass: IOR 1.5, faint smudge roughness, very slight waviness."""
    m = NT(name)
    co = m.coord("Object")
    smudge = m.noise(co, scale=9.0, detail=4.0, rough=0.6)
    rough = m.mixf(m.math("SMOOTHSTEP", 0.45, 0.8, smudge), 0.004, 0.07)
    wav = m.noise(co, scale=5.0, detail=1.0)
    bmp = m.bump(wav, strength=0.035, distance=0.01)
    p = m.principled(Base_Color=(1, 1, 1, 1), Roughness=rough, IOR=1.5, Transmission_Weight=1.0, Normal=bmp)
    sh = m.mixs(m.lightpath("Is Shadow Ray"), p.outputs[0], m.transparent((0.93, 0.95, 0.93, 1)))
    m.surface(sh)
    return m.mat


def mat_wax(name="MAT_Wax", glow=0.0, glow_axis=2, glow_range=(-0.14, 0.0),
            cols=("#A8660F", "#CC8A1E", "#E3AE45"), sss=1.0):
    """Beeswax: subsurface scattering, uneven colour, soft waxy sheen.
    glow > 0 adds a backlit warm emission that is strongest at the cell bottom (object -Z)."""
    m = NT(name)
    co = m.coord("Object")
    n1 = m.noise(co, scale=14.0, detail=4.0, rough=0.6)
    n2 = m.noise(co, scale=90.0, detail=2.0)
    col = m.ramp(n1, [(0.25, hexc(cols[0])), (0.55, hexc(cols[1])), (0.85, hexc(cols[2]))])
    bmp = m.bump(m.math("ADD", m.math("MULTIPLY", n1, 0.7), m.math("MULTIPLY", n2, 0.3)), strength=0.35, distance=0.006)
    p = m.principled(Base_Color=col, Roughness=m.mixf(n1, 0.28, 0.5), Subsurface_Weight=sss,
                     Subsurface_Scale=0.02, Coat_Weight=0.25, Coat_Roughness=0.25, Normal=bmp)
    p.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.12)
    if glow > 0:
        z = m.sep(co)[glow_axis]
        g = m.math("SMOOTHSTEP", glow_range[1], glow_range[0], z)  # 1 at the bottom, 0 at the rim
        rnd = m.node("ShaderNodeObjectInfo").outputs["Random"]
        g = m.math("MULTIPLY", g, m.mixf(rnd, 0.35, 1.3))
        ecol = m.ramp(g, [(0.0, hexc("#5A2604")), (0.6, hexc("#E8820E")), (1.0, hexc("#FFC24A"))])
        m.set(p.inputs["Emission Color"], ecol)
        m.set(p.inputs["Emission Strength"], m.math("MULTIPLY", g, glow))
        m.mat.cycles.emission_sampling = "NONE"     # thousands of glowing cells must not become light sources
    m.surface(p.outputs[0])
    return m.mat


def paper_layers(m, co, scale=1.0):
    """Returns (colour multiplier 0..1 socket, height socket) for fibre paper."""
    grain = m.noise(co, scale=260.0 * scale, detail=3.0, rough=0.7)
    fib1 = m.noise(m.mapping(co, rot=(0, 0, 0.5), scale=(1.0, 26.0, 1.0)), scale=26.0 * scale, detail=2.0)
    fib2 = m.noise(m.mapping(co, rot=(0, 0, -0.9), scale=(30.0, 1.0, 1.0)), scale=20.0 * scale, detail=2.0)
    fibres = m.math("MAXIMUM", m.math("SMOOTHSTEP", 0.62, 0.74, fib1), m.math("SMOOTHSTEP", 0.64, 0.76, fib2))
    mott = m.noise(co, scale=7.0 * scale, detail=4.0, rough=0.55)
    h = m.math("ADD", m.math("ADD", m.math("MULTIPLY", grain, 0.5), m.math("MULTIPLY", fibres, 0.5)),
               m.math("MULTIPLY", mott, 0.6))
    return grain, fibres, mott, h


def mat_paper(name="MAT_Paper", color=CREAM, scale=1.0, bump=0.35):
    """Cream cotton paper: fine tooth, visible fibres, soft mottling. Never a flat colour."""
    m = NT(name)
    co = m.coord("Object")
    grain, fibres, mott, h = paper_layers(m, co, scale)
    base = hexc(color)
    dark = tuple(c * 0.86 for c in base[:3]) + (1,)
    light = tuple(min(1, c * 1.05) for c in base[:3]) + (1,)
    col = m.mix(m.math("SMOOTHSTEP", 0.3, 0.75, mott), dark, base)
    col = m.mix(m.math("MULTIPLY", fibres, 0.55), col, light)
    col = m.mix(m.math("MULTIPLY", grain, 0.12), col, dark)
    p = m.principled(Base_Color=col, Roughness=0.88, Sheen_Weight=0.08,
                     Normal=m.bump(h, strength=bump, distance=0.004))
    p.inputs["Specular IOR Level"].default_value = 0.25
    m.surface(p.outputs[0])
    return m.mat


def mat_torn_paper(name="MAT_TornPaper", color=CREAM, tear_dir=(0.55, 1.0), tear_offset=0.0, band=0.05):
    """Paper sheet with a torn (alpha) edge. The tear line is `dot(P.xy, tear_dir) = tear_offset`
    in object space, roughened with noise; just inside the tear the white fibre core shows."""
    m = NT(name)
    co = m.coord("Object")
    grain, fibres, mott, h = paper_layers(m, co, 1.0)
    x, y, z = m.sep(co)
    d = m.math("ADD", m.math("MULTIPLY", x, tear_dir[0]), m.math("MULTIPLY", y, tear_dir[1]))
    rough_big = m.noise(co, scale=1.3, detail=5.0, rough=0.62)
    rough_small = m.noise(co, scale=38.0, detail=3.0, rough=0.7)
    d = m.math("ADD", d, m.math("MULTIPLY", m.math("SUBTRACT", rough_big, 0.5), 0.9))
    d = m.math("ADD", d, m.math("MULTIPLY", m.math("SUBTRACT", rough_small, 0.5), 0.035))
    d = m.math("SUBTRACT", d, tear_offset)
    alpha = m.math("GREATER_THAN", d, 0.0)      # keep the side where d > 0
    rim = m.math("SMOOTHSTEP", band, 0.0, d)     # 1 right at the tear
    base = hexc(color)
    dark = tuple(c * 0.86 for c in base[:3]) + (1,)
    col = m.mix(m.math("SMOOTHSTEP", 0.3, 0.75, mott), dark, base)
    col = m.mix(m.math("MULTIPLY", rim, 0.85), col, hexc("#FBF7EC"))
    hh = m.math("ADD", h, m.math("MULTIPLY", rim, m.math("MULTIPLY", rough_small, 3.0)))
    p = m.principled(Base_Color=col, Roughness=0.9, Alpha=alpha, Normal=m.bump(hh, strength=0.5, distance=0.006))
    p.inputs["Specular IOR Level"].default_value = 0.2
    m.surface(p.outputs[0])
    return m.mat


def mat_wood(name="MAT_Wood", light="#C99A62", dark="#8A5A2E"):
    """Pale beech/oak: ring grain from a distorted wave, pores, satin finish."""
    m = NT(name)
    co = m.coord("Object")
    warp = m.noise(co, scale=2.2, detail=3.0, out="Color")
    w = m.node("ShaderNodeTexWave", wave_type="RINGS", rings_direction="Y")
    m.set(w.inputs["Vector"], m.mix(0.12, m.mapping(co, scale=(1.0, 0.12, 1.0)), warp))
    w.inputs["Scale"].default_value = 9.0
    w.inputs["Distortion"].default_value = 5.0
    w.inputs["Detail"].default_value = 3.0
    w.inputs["Detail Scale"].default_value = 2.0
    pores = m.noise(m.mapping(co, scale=(1.0, 0.06, 1.0)), scale=160.0, detail=2.0)
    g = m.math("ADD", m.math("MULTIPLY", w.outputs["Fac"], 0.7), m.math("MULTIPLY", pores, 0.3))
    col = m.ramp(g, [(0.15, hexc(dark)), (0.5, hexc(light)), (0.95, hexc("#D9B27F"))])
    col = m.mix(0.62, col, hexc(light))          # keep the grain subtle: real turned beech is low-contrast
    p = m.principled(Base_Color=col, Roughness=m.mixf(g, 0.42, 0.62),
                     Normal=m.bump(g, strength=0.18, distance=0.003))
    m.surface(p.outputs[0])
    return m.mat


def mat_travertine(name="MAT_Travertine"):
    """Travertine: layered cream bands, dark pits and voids, honed but not polished."""
    m = NT(name)
    co = m.coord("Object")
    bands = m.noise(m.mapping(co, scale=(1.0, 1.0, 5.0)), scale=2.2, detail=6.0, rough=0.7, distortion=1.2)
    fine = m.noise(co, scale=60.0, detail=3.0)
    pits_n = m.noise(m.mapping(co, scale=(1.0, 1.0, 2.2)), scale=30.0, detail=3.0, rough=0.65)
    pits = m.math("SMOOTHSTEP", 0.62, 0.70, pits_n)
    big = m.math("SMOOTHSTEP", 0.70, 0.76, m.noise(m.mapping(co, scale=(1.0, 1.0, 4.0)), scale=9.0, detail=2.0))
    pits = m.math("MAXIMUM", pits, big)
    col = m.ramp(bands, [(0.3, hexc("#CFC2A8")), (0.5, hexc("#DDD2BC")), (0.72, hexc("#E8DFCB"))])
    col = m.mix(m.math("MULTIPLY", fine, 0.15), col, hexc("#BFA67E"))
    col = m.mix(pits, col, hexc("#7A6748"))
    h = m.math("SUBTRACT", m.math("ADD", m.math("MULTIPLY", bands, 0.25), m.math("MULTIPLY", fine, 0.1)), pits)
    p = m.principled(Base_Color=col, Roughness=m.mixf(bands, 0.55, 0.8),
                     Normal=m.bump(h, strength=0.6, distance=0.012))
    m.surface(p.outputs[0])
    return m.mat


def mat_label(name="MAT_Label"):
    """Paper label from textures/label.png. Alpha channel = torn edge."""
    m = NT(name)
    img = bpy.data.images.load(os.path.join(TEX, "label.png"), check_existing=True)
    t = m.node("ShaderNodeTexImage", image=img, interpolation="Cubic")
    t.extension = "CLIP"
    co = m.coord("Object")
    grain, fibres, mott, h = paper_layers(m, co, 2.0)
    p = m.principled(Base_Color=t.outputs["Color"], Roughness=0.8, Alpha=t.outputs["Alpha"],
                     Normal=m.bump(h, strength=0.25, distance=0.003))
    p.inputs["Specular IOR Level"].default_value = 0.3
    m.surface(p.outputs[0])
    return m.mat


def mat_simple(name, color, rough=0.5, **kw):
    m = NT(name)
    p = m.principled(Base_Color=hexc(color) if isinstance(color, str) else color, Roughness=rough, **kw)
    m.surface(p.outputs[0])
    return m.mat


def mat_emit(name, color, strength):
    m = NT(name)
    m.surface(m.emission((*color, 1), strength))
    return m.mat


def mat_gradient_wall(name="MAT_WarmWall", dark="#1E1108", mid="#553314", hot="#B87A2A",
                      centre=(0.0, 0.0, 0.0), radius=4.0):
    """Warm studio backdrop like ref 2: dark brown falling off from a gold hot-spot. Paper bump on top."""
    m = NT(name)
    co = m.coord("Object")
    v = m.node("ShaderNodeVectorMath", operation="DISTANCE")
    m.set(v.inputs[0], co)
    v.inputs[1].default_value = centre
    d = m.math("DIVIDE", v.outputs["Value"], radius)
    col = m.ramp(d, [(0.0, hexc(hot)), (0.45, hexc(mid)), (1.0, hexc(dark))], interp="EASE")
    grain, fibres, mott, h = paper_layers(m, co, 1.0)
    col = m.mix(m.math("MULTIPLY", mott, 0.25), col, hexc(dark))
    p = m.principled(Base_Color=col, Roughness=0.9, Normal=m.bump(h, strength=0.3, distance=0.004))
    p.inputs["Specular IOR Level"].default_value = 0.2
    m.set(p.inputs["Emission Color"], col)
    p.inputs["Emission Strength"].default_value = 0.0
    m.surface(p.outputs[0])
    return m.mat, p


# ---- mesh helpers --------------------------------------------------------------
def mesh_obj(name, verts, faces, col=None, smooth=True, mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    link(ob, col)
    if mat:
        me.materials.append(mat)
    return ob


def lathe_data(profile, segs=48):
    """profile: list of (r, z) from bottom/axis outward. Points with r==0 become poles.
    Returns verts, faces."""
    verts, rings = [], []
    for (r, z) in profile:
        if r <= 1e-7:
            rings.append([len(verts)])
            verts.append((0.0, 0.0, z))
        else:
            ring = []
            for s in range(segs):
                a = 2 * math.pi * s / segs
                ring.append(len(verts))
                verts.append((r * math.cos(a), r * math.sin(a), z))
            rings.append(ring)
    faces = []
    for a, b in zip(rings[:-1], rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for s in range(segs):
            s2 = (s + 1) % segs
            if len(a) == 1:
                faces.append((a[0], b[s2], b[s]))
            elif len(b) == 1:
                faces.append((a[s], a[s2], b[0]))
            else:
                faces.append((a[s], a[s2], b[s2], b[s]))
    return verts, faces


def lathe(name, profile, segs=48, col=None, mat=None, subsurf=0, fix_normals=True):
    v, f = lathe_data(profile, segs)
    ob = mesh_obj(name, v, f, col, True, mat)
    if fix_normals:
        recalc_normals(ob.data)
    if subsurf:
        md = ob.modifiers.new("Subsurf", "SUBSURF")
        md.levels = md.render_levels = subsurf
    return ob


def update_lathe(ob, profile, segs=48):
    """Replace mesh data of a lathe object in place (used for per-frame honey shapes)."""
    v, f = lathe_data(profile, segs)
    old = ob.data
    me = bpy.data.meshes.new(old.name)
    me.from_pydata(v, [], f)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for mt in old.materials:
        me.materials.append(mt)
    recalc_normals(me)
    ob.data = me
    bpy.data.meshes.remove(old)


def recalc_normals(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()


def add_mod(ob, typ, **props):
    md = ob.modifiers.new(typ.title(), typ)
    for k, v in props.items():
        setattr(md, k, v)
    return md


def displace(ob, strength=0.01, scale=0.5, name="DisplaceTex", kind="CLOUDS"):
    tex = bpy.data.textures.new(name, kind)
    tex.noise_scale = scale
    md = ob.modifiers.new("Displace", "DISPLACE")
    md.texture = tex
    md.strength = strength
    md.texture_coords = "OBJECT" if False else "LOCAL"
    return md


def empty(name, loc=(0, 0, 0), col=None, parent=None):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    e.empty_display_size = 0.1
    link(e, col)
    if parent:
        e.parent = parent
    return e


def plane(name, size_x, size_y, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, col=None, subdiv=1):
    n = subdiv
    verts = [((i / n - 0.5) * size_x, (j / n - 0.5) * size_y, 0.0) for j in range(n + 1) for i in range(n + 1)]
    faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i)
             for j in range(n) for i in range(n)]
    ob = mesh_obj(name, verts, faces, col, False, mat)
    ob.location, ob.rotation_euler = loc, rot
    return ob


def sweep(name, width, depth, height, radius=1.0, mat=None, col=None, segs=16):
    """Photo-studio paper sweep: floor (z=0) curving up into a back wall at y=+depth."""
    prof = [(-depth, 0.0)]
    for i in range(segs + 1):
        a = -math.pi / 2 + (math.pi / 2) * i / segs
        prof.append((depth - radius + radius * math.cos(a), radius + radius * math.sin(a)))
    prof.append((depth, height))
    nx = 24
    verts, faces = [], []
    for (y, z) in prof:
        for i in range(nx + 1):
            verts.append(((i / nx - 0.5) * width, y, z))
    for j in range(len(prof) - 1):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    ob = mesh_obj(name, verts, faces, col, True, mat)
    return ob


# ---- lights --------------------------------------------------------------------
def area_light(name, loc, target, size=(1.0, 1.0), power=100.0, color=(1, 1, 1), col=None, spread=None, glossy=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size, ld.size_y = size
    ld.energy = power
    ld.color = color
    if spread is not None:
        ld.spread = spread
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    link(ob, col)
    look_at(ob, target)
    ob.visible_glossy = glossy          # fills can be hidden from reflections so only the key shows as a highlight
    return ob


def spot_light(name, loc, target, power=100.0, color=(1, 1, 1), angle=40.0, blend=0.6, size=0.2, col=None):
    ld = bpy.data.lights.new(name, "SPOT")
    ld.energy = power
    ld.color = color
    ld.spot_size = math.radians(angle)
    ld.spot_blend = blend
    ld.shadow_soft_size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    link(ob, col)
    look_at(ob, target)
    return ob


def light_card(name, loc, target, size=(1, 1), color=(1, 0.8, 0.5), strength=5.0, col=None, camera_visible=False):
    """Emissive card seen only in refraction/reflection: makes honey and glass glow from behind."""
    ob = plane(name, size[0], size[1], loc=loc, mat=mat_emit("MAT_" + name, color, strength), col=col)
    look_at(ob, target)
    ob.visible_camera = camera_visible
    ob.visible_diffuse = False
    ob.visible_shadow = False
    return ob


def look_at(ob, target, roll=0.0):
    d = Vector(target) - Vector(ob.location)
    q = d.to_track_quat("-Z", "Y")
    ob.rotation_euler = (q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, "Z")).to_euler()


# ---- camera --------------------------------------------------------------------
def make_camera(sc, name="CAM", lens=85.0, fstop=0.4, col=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start, cd.clip_end = 0.005, 500.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cd.dof.aperture_blades = 9
    cd.dof.aperture_ratio = 1.0
    ob = bpy.data.objects.new(name, cd)
    link(ob, col)
    sc.camera = ob
    return ob


def shake(f, seed=0.0, amp=1.0):
    """Handheld micro-shake: sums of slow sines. Returns (dx, dy, dz) offsets, unitless ~ +-1."""
    t = f / FPS
    s = seed * 7.13
    dx = 0.6 * math.sin(2 * math.pi * 0.31 * t + s) + 0.3 * math.sin(2 * math.pi * 0.83 * t + 1.7 + s) + 0.1 * math.sin(2 * math.pi * 2.1 * t + s * 2)
    dy = 0.6 * math.sin(2 * math.pi * 0.27 * t + 2.1 + s) + 0.3 * math.sin(2 * math.pi * 0.71 * t + 0.4 + s) + 0.1 * math.sin(2 * math.pi * 1.9 * t + s * 3)
    dz = 0.6 * math.sin(2 * math.pi * 0.19 * t + 4.2 + s) + 0.3 * math.sin(2 * math.pi * 0.57 * t + 2.9 + s)
    return dx * amp, dy * amp, dz * amp


def set_cam(cam, f, pos, target, focus=None, lens=None, fstop=None, roll=0.0, shake_amp=0.004, seed=0.0, key=True):
    """Place the camera for frame f with micro-shake on the aim point, and keyframe it."""
    dx, dy, dz = shake(f, seed, shake_amp)
    p = Vector(pos) + Vector((dx * 0.5, dz * 0.3, dy * 0.5))
    tg = Vector(target) + Vector((dx, 0.0, dy))
    cam.location = p
    look_at(cam, tg, roll + dz * 0.15)
    cd = cam.data
    cd.dof.focus_distance = focus if focus is not None else (Vector(target) - Vector(pos)).length
    if lens is not None:
        cd.lens = lens
    if fstop is not None:
        cd.dof.aperture_fstop = fstop
    if key:
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cd.dof.keyframe_insert("focus_distance", frame=f)
        if lens is not None:
            cd.keyframe_insert("lens", frame=f)
        if fstop is not None:
            cd.dof.keyframe_insert("aperture_fstop", frame=f)


def key_tf(ob, f, loc=None, rot=None, scale=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert("location", frame=f)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        ob.scale = scale if hasattr(scale, "__len__") else (scale, scale, scale)
        ob.keyframe_insert("scale", frame=f)


# ---- easing --------------------------------------------------------------------
def clamp01(x):
    return max(0.0, min(1.0, x))


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def smoother(x):
    x = clamp01(x)
    return x * x * x * (x * (x * 6 - 15) + 10)


def ease_in(x, p=2.0):
    return clamp01(x) ** p


def ease_out(x, p=2.0):
    return 1 - (1 - clamp01(x)) ** p


def remap(x, a, b):
    return clamp01((x - a) / (b - a)) if b != a else 0.0


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)


# ---- render loop ----------------------------------------------------------------
def render_frames(sc, frames, outdir, update=None, prefix="f", skip_existing=True):
    skip_existing = skip_existing and not os.environ.get("NECTARA_FORCE")
    """Render a list of frames to outdir/prefix_####.png. `update(f)` rebuilds any
    procedural (per-frame) geometry before the frame is rendered."""
    import time
    os.makedirs(outdir, exist_ok=True)
    for f in frames:
        path = os.path.join(outdir, "%s_%04d.png" % (prefix, f))
        if skip_existing and os.path.exists(path) and os.path.getsize(path) > 1000:
            continue
        t0 = time.time()
        sc.frame_set(f)
        if update:
            update(f)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("RENDERED %s  %.1fs" % (path, time.time() - t0), flush=True)


def parse_args():
    """Common CLI:  --frames 0-95 | 0,48,95   --scale 50   --samples 48   --out DIR   --save"""
    import sys, argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="")
    ap.add_argument("--scale", type=int, default=50)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--out", default="")
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    fr = []
    for part in a.frames.split(","):
        if not part:
            continue
        if "-" in part:
            s, e = part.split("-")
            fr += list(range(int(s), int(e) + 1, a.step))
        else:
            fr.append(int(part))
    a.frame_list = fr
    return a


# ---- keyframe-free motion: smooth spline through (frame, value) keys -----------------
def spline(keys, f):
    """Catmull-Rom style interpolation through keys = [(frame, value), ...]; value may be a
    float or a tuple. Velocity is continuous through keys and zero at the two ends, so camera
    moves ease in/out and never look linear."""
    if f <= keys[0][0]:
        return keys[0][1]
    if f >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        f0, v0 = keys[i]
        f1, v1 = keys[i + 1]
        if f0 <= f <= f1:
            break
    vec = hasattr(v0, "__len__")
    V = (lambda v: Vector(v)) if vec else (lambda v: v)
    p0, p1 = V(v0), V(v1)
    if i > 0:
        fa, va = keys[i - 1]
        m0 = (p1 - V(va)) * (1.0 / (f1 - fa))
    else:
        m0 = (p1 - p0) * 0.0
    if i + 2 < len(keys):
        fb, vb = keys[i + 2]
        m1 = (V(vb) - p0) * (1.0 / (fb - f0))
    else:
        m1 = (p1 - p0) * 0.0
    h = f1 - f0
    t = (f - f0) / h
    t2, t3 = t * t, t * t * t
    out = p0 * (2 * t3 - 3 * t2 + 1) + m0 * ((t3 - 2 * t2 + t) * h) + p1 * (-2 * t3 + 3 * t2) + m1 * ((t3 - t2) * h)
    return tuple(out) if vec else out
