"""资产库样片: blender -b library/khergit_kit.blend -P preview_kit.py -- out.png "item1,item2,..." [宽,高,采样,俯角]"""
import bpy, sys, math, numpy as np, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
jobs = sys.argv[sys.argv.index('--')+1:]; sc = bpy.context.scene
PAL = [(.42, .10, .07, 1), (.62, .52, .38, 1), (.12, .18, .28, 1), (.55, .33, .10, 1), (.30, .22, .38, 1), (.20, .30, .26, 1), (.70, .64, .54, 1), (.36, .16, .10, 1)]
COAT = [(.23, .105, .045, 1), (.40, .28, .15, 1), (.10, .055, .035, 1), (.52, .47, .40, 1), (.32, .13, .05, 1), (.46, .34, .20, 1), (.03, .026, .024, 1), (.60, .55, .48, 1)]
src = {o.name: o for o in bpy.data.objects}
for c in list(bpy.data.collections): 
    if c.name.startswith('KIT_'): bpy.context.view_layer.layer_collection.children[c.name].exclude = True
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(ROOT+'/textures/hdri/kloofendal_48d_partly_cloudy_puresky.hdr'); nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .55
s = bpy.data.lights.new('S', 'SUN'); s.energy = 3.2; s.angle = .01; so = bpy.data.objects.new('S', s); sc.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(35))
me = bpy.data.meshes.new('g'); me.from_pydata([(-200, -200, 0), (200, -200, 0), (200, 200, 0), (-200, 200, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new('g', me); sc.collection.objects.link(g); m = bpy.data.materials.new('gm'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.30, .235, .165, 1); me.materials.append(m)
cam = bpy.data.cameras.new('C'); co = bpy.data.objects.new('C', cam); sc.collection.objects.link(co); sc.camera = co; cam.lens = 55
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .05; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.use_persistent_data = True
for k in range(0, len(jobs), 3):
    out, items, opt = jobs[k:k+3]; W, H, spp, el, cols = map(float, opt.split(',')); tmp = []; x = 0; y = 0; rh = 0; xmax = 0; n = 0; names = items.split(',')
    for it in names:
        nm, _, c = it.partition('@'); o = src[nm]; bb = np.array(o.bound_box); wd = np.ptp(bb[:, 0]); d = np.ptp(bb[:, 1]); q = bpy.data.objects.new('t', o.data); q.location = (x-bb[:, 0].min(), y-bb[:, 1].max(), 0 if bb[:, 2].min() > -.5 else (-bb[:, 2].min() if o['kit_category'] in ('Awnings', 'Textiles', 'Structure') else 0)); q.color = (COAT if nm.startswith(('horse', 'sheep')) else PAL)[int(c or 0)]; sc.collection.objects.link(q); tmp.append(q); x += wd+.55; rh = max(rh, d); xmax = max(xmax, x); n += 1
        if n % int(cols) == 0: x = 0; y -= rh+.9; rh = 0
    bpy.context.view_layer.update(); P = np.array([list(q.matrix_world@Vector(c)) for q in tmp for c in q.bound_box]); ce = (P.min(0)+P.max(0))/2; sc.render.resolution_x = int(W); sc.render.resolution_y = int(H); a = math.radians(el); d = Vector((-.22, -math.cos(a), math.sin(a))).normalized(); co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
    R = np.array(co.matrix_world.to_3x3()); L = (P-ce)@R; fx = cam.sensor_width/2/cam.lens; fy = fx*H/W; dist = max((abs(L[:, 0])/fx+L[:, 2]).max(), (abs(L[:, 1])/fy+L[:, 2]).max())*1.03; co.location = Vector(ce)+d*dist; cam.clip_end = 2000
    sc.cycles.samples = int(spp); sc.render.filepath = out; bpy.ops.render.render(write_still=True); print('OUT', out)
    for q in tmp: bpy.data.objects.remove(q)
