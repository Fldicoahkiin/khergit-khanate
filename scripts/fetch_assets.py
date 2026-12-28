"""下载 Poly Haven 的 CC0 贴图 / 模型 / HDRI。全部资源均为 CC0 1.0，见 docs/ASSET_CREDITS.md
用法: python3 fetch_assets.py            (可重复执行，已有文件会跳过)"""
import json, os, urllib.request, concurrent.futures as cf, time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA={'User-Agent':'asset-fetcher/1.0'}
TEX={ # 名称: 分辨率
 'clay_plaster':'2k','patterned_clay_plaster':'2k','rough_plaster_broken':'2k','clay_block_wall':'2k','rough_plaster_brick_02':'2k',
 'old_stone_wall_02':'2k','clay_floor_001':'1k','rustic_stone_wall':'2k','rustic_stone_wall_02':'1k','stacked_stone_wall':'1k',
 'dirt_floor':'2k','dry_ground_rocks':'2k','rocky_trail':'1k','stone_pathway':'2k','withered_grass':'2k','grass_path_2':'2k','farm_soil':'1k',
 'rock_face_03':'1k','dry_ground_01':'1k','weathered_brown_planks':'1k','old_planks_02':'1k','medieval_wood':'1k','rough_wood':'1k',
 'bark_brown_02':'1k','poly_wool_herringbone':'1k','brown_leather':'1k','dirty_carpet':'1k','thatch_roof_angled':'1k','rusty_metal_02':'1k','cobblestone_floor_08':'1k'}
MOD=['shrub_01','shrub_02','shrub_03','shrub_04','grass_medium_01','grass_medium_02','grass_bermuda_01','pine_tree_01','tree_small_02','island_tree_01','island_tree_02',
 'searsia_burchellii','searsia_lucida','wild_rooibos_bush','boulder_01','namaqualand_boulder_02','namaqualand_boulder_03','namaqualand_boulder_05','namaqualand_boulders_01','rock_moss_set_01',
 'sand_rocks_small_01','namaqualand_stones_01','wooden_barrels_01','wine_barrel_01','wicker_basket_01','wicker_basket_02','wooden_bucket_01','wooden_bucket_02','wooden_crate_01',
 'ceramic_vase_02','ceramic_vase_04','brass_pot_01','brass_pot_02','brass_vase_02','treasure_chest','kite_shield','wooden_axe','wooden_hammer_01','cross_pein_hammer','rusted_spade_01',
 'stone_fire_pit','wooden_lantern_01','wooden_stool_01','wooden_table_02','wooden_bowl_01','dry_branches_medium_01','dead_tree_trunk','namaqualand_cliff_02','food_pomegranate_01','food_apple_01','yellow_onion','large_castle_door']
HDRI={'qwantani_afternoon_puresky':'2k','kloofendal_48d_partly_cloudy_puresky':'2k','rosendal_park_sunset_puresky':'2k','wasteland_clouds_puresky':'2k','syferfontein_6d_clear_puresky':'2k'}
def J(u): return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read())
def dl(u,p):
    if os.path.exists(p) and os.path.getsize(p)>0: return
    os.makedirs(os.path.dirname(p),exist_ok=True)
    for k in range(4):
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=120).read(); open(p,'wb').write(b); return
        except Exception as e: err=e; time.sleep(2+2*k)
    print('FAIL',u,err)
jobs=[]
def tex(t):
    f=J('https://api.polyhaven.com/files/'+t[0]); out=[]
    for k,s in (('Diffuse','diff'),('nor_gl','nor'),('arm','arm'),('Displacement','disp')):
        if k in f and not (k=='Displacement' and t[1]=='1k'):
            out.append((f[k]['1k' if s=='disp' else t[1]]['jpg']['url'],f'{ROOT}/textures/{t[0]}/{t[0]}_{s}.jpg'))
        else: print('no',k,t[0]) if s!='disp' else None
    return out
def mod(m):
    f=J('https://api.polyhaven.com/files/'+m); g=f['blend']['1k']['blend']
    out=[(g['url'],f'{ROOT}/assets/{m}/{m}.blend')]
    for k,v in g.get('include',{}).items(): out.append((v['url'],f'{ROOT}/assets/{m}/{k}'))
    return out
def hdr(h):
    f=J('https://api.polyhaven.com/files/'+h[0]); return [(f['hdri'][h[1]]['hdr']['url'],f'{ROOT}/textures/hdri/{h[0]}.hdr')]
with cf.ThreadPoolExecutor(8) as ex:
    for fn,L in ((tex,TEX.items()),(mod,MOD),(hdr,HDRI.items())):
        for r in ex.map(fn,L): jobs+=r
    list(ex.map(lambda j:dl(*j),jobs))
print('files',len(jobs))
