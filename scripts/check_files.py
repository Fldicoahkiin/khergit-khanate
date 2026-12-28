"""检查 .blend 引用的外部文件是否齐全、路径是否为相对路径。"""
import bpy, os, json, sys
im = {}; bad = []; ab = []
for i in bpy.data.images:
    if i.source != 'FILE' or i.packed_file: continue
    p = os.path.normpath(bpy.path.abspath(i.filepath, library=i.library)); im[p] = 1
    if not os.path.exists(p): bad.append(i.filepath)
    if not i.filepath.startswith('//'): ab.append(i.filepath)
for l in bpy.data.libraries:
    if not l.filepath.startswith('//'): ab.append(l.filepath)
print('FILES', os.path.basename(bpy.data.filepath), 'images', len(im), 'missing', len(bad), bad[:5], 'absolute', len(ab), ab[:5])
if '--' in sys.argv: json.dump(sorted(im), open(sys.argv[-1], 'w'))
