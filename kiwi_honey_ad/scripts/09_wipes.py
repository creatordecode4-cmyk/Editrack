"""Two things that sweep past the lens and hide a cut, rendered with a clear background (RGBA PNG).
  honey: a wave of honey, studio -> forest (shot 6 -> 7).   leaf: sal leaves brushing the lens, hero -> end card (shot 7 -> 8).
usage: python 09_wipes.py <honey|leaf> <w> <h> <samples> <out_dir> [--frames a-b]     30 frames each, the picture is fully covered at frame 14 and 15"""
import argparse, os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiwi_lib import *
N_ = 30


def stage(a):
    reset(a.w, a.h, a.spp); s = bpy.context.scene; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; s.cycles.max_bounces = 6; s.cycles.transmission_bounces = 4
    c = bpy.data.cameras.new("cam"); o = link(bpy.data.objects.new("cam", c)); c.type = 'ORTHO'; c.ortho_scale = 2; o.location = (0, 0, 5); s.camera = o; s.frame_start, s.frame_end = 0, N_-1


def honey():
    """Thick sheet with a fingered front, a thin torn tail, slow ripples and flung drops. Colour follows thickness: thin = bright gold, thick = deep amber."""
    world("rainforest_trail_4k.hdr", rot=60, light=.20, cam=0)
    n = N("MAT_WaveHoney"); th = n.a("ShaderNodeAttribute", attribute_name="thick").outputs["Fac"]; col = n.ramp(th, [(.0, (1, .52, .05)), (.30, (.80, .27, .010)), (.55, (.44, .115, .003)), (1, (.17, .036, .001))])
    p = n.pbsdf(Base_Color=n.mix(.72, col, (0, 0, 0)), Roughness=.05, IOR=1.49, Coat_Weight=.6, Coat_Roughness=.02, Emission_Color=col, Emission_Strength=1.0); tr = n.a("ShaderNodeBsdfTransparent"); m = n.surf(n.a("ShaderNodeMixShader", {0: n.ramp(th, [(0, (.55,)*3), (.22, (1, 1, 1))]), 1: tr.outputs[0], 2: p.outputs[0]}))
    NX, NY, W = 420, 150, 3.75; X = np.linspace(0, 1, NX); Y = np.linspace(-.80, .80, NY); nz = lambda a, b, c: mnoise.noise((a, b, c))
    def shape(q):                                             # q 0..1: the wave changes while it runs
        V = np.zeros((NY, NX, 3)); T = np.zeros((NY, NX))
        for j, y in enumerate(Y):
            front = -.30*math.sin(y*2.1+.5+q*1.2)+.20*nz(y*2.6, 3.1, q*1.3)+.10*nz(y*7, 1.7, q*2.2)-.16*max(0, nz(y*4.4, 8.2, q*.8)); tail = W+.34*math.sin(y*1.7-1+q)+.26*nz(y*2.4, 11, q*1.5)+.10*nz(y*8, 5, q*2)
            for i, x in enumerate(X):
                w = front+(tail-front)*x; e0 = min(1, (w-front)/.17); e1 = min(1, (tail-w)/.42); r = math.sqrt(max(0, 1-(1-e0)**2))*(1-(1-e1)**2.4)
                h = r*(.17+.16*math.exp(-((w-front-.20)/.20)**2)+.050*math.sin(w*3.6+y*3.1+q*5+2*nz(w*1.1, y*1.3, q))+.09*nz(w*1.6, y*2.1, q*2+4)+.005*nz(w*5, y*6, q*3))
                V[j, i] = (w, y+.05*nz(w*1.5, y*2, q*2), h); T[j, i] = min(1, max(0, h/.33))
        return V.reshape(-1, 3), T.ravel()
    F = [(j*NX+i, j*NX+i+1, (j+1)*NX+i+1, (j+1)*NX+i) for j in range(NY-1) for i in range(NX-1)]; keys = [shape(q) for q in (0, .33, .66, 1)]
    o = mesh_obj("Wave", keys[0][0].tolist(), F, m); at = o.data.attributes.new("thick", 'FLOAT', 'POINT'); at.data.foreach_set("value", keys[1][1].astype(np.float32)); o.shape_key_add(name="Basis"); kb = []
    for i, (V, _) in enumerate(keys): b = o.shape_key_add(name=f"k{i}"); b.data.foreach_set("co", V.astype(np.float32).ravel()); kb.append(b)
    R = random.Random(5); drops = []
    for i in range(34):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1); me = bpy.data.meshes.new("d"); bm.to_mesh(me); bm.free(); me.polygons.foreach_set("use_smooth", [True]*len(me.polygons)); me.materials.append(m)
        a = me.attributes.new("thick", 'FLOAT', 'POINT'); a.data.foreach_set("value", [.30]*len(me.vertices)); d = link(bpy.data.objects.new("d", me)); ahead = i < 24; r = R.uniform(.006, .030)*(1 if ahead else .8); d.scale = (r*R.uniform(1.1, 1.9), r, r)
        d["x"] = (-R.uniform(.10, .75) if ahead else W+R.uniform(.05, .5)); d["y"] = R.uniform(-.55, .55); d["v"] = -R.uniform(0, .5) if ahead else R.uniform(0, .3); d["g"] = R.uniform(.05, .35); drops.append(d)
    for i in range(-1, N_+1):
        q = i/(N_-1); x = 1.72-q*(1.72+W+1.62); o.location = (x, 0, 0); o.keyframe_insert("location", frame=i); pz = min(1, max(0, q))*3
        for j, b in enumerate(kb): b.value = max(0, 1-abs(pz-j)); b.keyframe_insert("value", frame=i)
        for d in drops: d.location = (x+d["x"]+d["v"]*(q-.3), d["y"]*(1+.3*q)-d["g"]*(q-.2)**2, .25); d.keyframe_insert("location", frame=i)
    area("K1", (-1.4, 1.5, 2.2), (0, 0, 0), 20, .5, 2.6, (1, .93, .80)); area("K2", (1.8, -.9, 1.6), (0, 0, 0), 9, .25, 2.2, (1, .80, .50)); area("K3", (0, 2.2, .8), (0, 0, 0), 11, 3, .2, (1, 1, 1))


def leaf():
    """Three sal leaves on one pivot swing across; the big one covers the frame."""
    world("rainforest_trail_4k.hdr", rot=205, light=.35, cam=0); m = mat_sal(); piv = link(bpy.data.objects.new("PIV", None))
    for (x, y, z), rz, rx, s in (((0, 0, 0), 4, 8, 30), ((-1.05, .55, -.4), 38, 20, 17), ((1.25, -.50, -.5), -30, -16, 17), ((.3, .75, -.7), -14, 24, 19), ((-.3, -.80, -.8), 16, -22, 19)):
        o = sal_leaf(mat=m, curl=.008); b = [Vector(c) for c in o.bound_box]; c = sum(b, Vector())/8; d = max(b, key=lambda v: v.x).x-min(b, key=lambda v: v.x).x, max(b, key=lambda v: v.y).y-min(b, key=lambda v: v.y).y
        q = Matrix.Rotation(math.radians(rz)+(0 if d[0] > d[1] else math.pi/2), 4, 'Z') @ Matrix.Rotation(math.radians(rx), 4, 'X'); o.matrix_world = Matrix.Translation((x, y, z)) @ q @ Matrix.Scale(s, 4) @ Matrix.Translation(-c); mw = o.matrix_world.copy(); o.parent = piv; o.matrix_parent_inverse = Matrix(); o.matrix_basis = mw
    for i in range(-1, N_+1):
        q = i/(N_-1); piv.location = (4.0-8.0*q, .55*(q-.5)**2*4*(-1 if q < .5 else 1)*.4, 0); piv.rotation_euler = (.12*math.sin(q*5), .25*(q-.5), math.radians(-16+32*q)); piv.keyframe_insert("location", frame=i); piv.keyframe_insert("rotation_euler", frame=i)
    area("S", (1.5, 2, 3), (0, 0, 0), 120, .6, color=(1, .80, .48)); area("B", (-1, 1.5, -2.5), (0, 0, 0), 150, 1.2, color=(1, .86, .45)); area("F", (-2, -1, 3), (0, 0, 0), 16, 1.5, color=(.8, .95, 1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("kind"); [ap.add_argument(x, type=int) for x in ("w", "h", "spp")]; ap.add_argument("out"); ap.add_argument("--frames"); A = ap.parse_args(); bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    stage(A); globals()[A.kind](); s = bpy.context.scene; s.render.use_persistent_data = True; os.makedirs(A.out, exist_ok=True); a, b = map(int, A.frames.split("-")) if A.frames else (0, N_-1)
    for f in range(a, b+1):
        p = os.path.join(os.path.abspath(A.out), f"f{f:04d}.png")
        if not os.path.exists(p): s.frame_set(f); s.render.image_settings.color_mode = 'RGBA'; render(p+".part.png"); os.replace(p+".part.png", p); print("FRAME", A.kind, f, flush=True)
