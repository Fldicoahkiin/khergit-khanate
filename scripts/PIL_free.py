import bpy, numpy as np
def loadmask(p):
    im = bpy.data.images.load(p, check_existing=True); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[..., :3]
