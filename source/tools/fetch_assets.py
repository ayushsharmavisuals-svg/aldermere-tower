"""Fetch the CC0 assets used by the site from Poly Haven. usage: fetch_assets.py <outdir>"""
import json,os,sys,urllib.request,concurrent.futures as cf
out=sys.argv[1]; UA={'User-Agent':'asset-fetch/1.0'}
MODELS='''pachira_aquatica_01 potted_plant_01 potted_plant_02 potted_plant_04 anthurium_botany_01 calathea_orbifolia_01 fern_02
marble_bust_01 ceramic_vase_01 ceramic_vase_02 ceramic_vase_03 ceramic_vase_04 brass_vase_01 brass_vase_03 antique_ceramic_vase_01
modern_arm_chair_01 mid_century_lounge_chair dining_chair_02 bar_chair_round_01 side_table_01 decorative_book_set_01 brass_candleholders
wine_bottles_01 modern_coffee_table_02 throw_pillows_01 planter_box_01 tea_set_01 gallinera_chair wooden_bowl_02 bronze_whale_statue
jacaranda_tree island_tree_01 island_tree_02 island_tree_03 tree_small_02 searsia_lucida shrub_01 shrub_02 shrub_03 shrub_04 grass_medium_01 grass_bermuda_01
quiver_tree_01 outdoor_table_chair_set_01 sofa_03'''.split()
TEX='''wool_boucle walnut_veneer walnut_veneer_02 smoked_walnut_veneer natural_walnut_veneer rough_linen velour_velvet brown_leather fabric_leather_02
curly_teddy_natural wood_floor_deck white_plaster_02 clean_asphalt asphalt_02 concrete_pavement leafy_grass sparse_grass aerial_grass_rock sand_01
american_walnut_veneer sapele_veneer precast_stone_paving palm_tree_bark cotton_jersey granite_tile_03 large_floor_tiles_02 grass_path_2 brushed_concrete'''.split()
HDR='qwantani_afternoon_puresky kloofendal_48d_partly_cloudy_puresky qwantani_late_afternoon_puresky kloppenheim_06_puresky'.split()
def get(u,b=False):
    r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=120).read()
    return r if b else json.loads(r)
def save(u,p):
    if os.path.exists(p): return 0
    os.makedirs(os.path.dirname(p),exist_ok=True); d=get(u,True); open(p+'.part','wb').write(d); os.replace(p+'.part',p); return len(d)
jobs=[]
def info(k):
    try: return k,get('https://api.polyhaven.com/files/'+k)
    except Exception as e: print('ERR',k,e); return k,None
with cf.ThreadPoolExecutor(8) as ex:
    I=dict(ex.map(info,MODELS+TEX+HDR))
for k in MODELS:
    if not I[k] or 'gltf' not in I[k]: print('NO GLTF',k, list(I[k] or {})); continue
    g=I[k]['gltf']['1k']['gltf']; base=f'{out}/models/{k}/'
    jobs.append((g['url'],base+k+'.gltf'))
    for r,v in g.get('include',{}).items(): jobs.append((v['url'],base+r))
for k in TEX:
    if not I[k]: continue
    for m in ('Diffuse','nor_gl','Rough','AO','arm'):
        if m in I[k] and '1k' in I[k][m] and 'jpg' in I[k][m]['1k']:
            jobs.append((I[k][m]['1k']['jpg']['url'],f'{out}/tex/{k}_{m}.jpg'))
for k in HDR:
    if I[k]: jobs.append((I[k]['hdri']['4k']['hdr']['url'],f'{out}/hdri/{k}.hdr'))
def do(j):
    for _ in range(3):
        try: return save(*j)
        except Exception as e: err=e
    print('FAIL',j,err); return 0
with cf.ThreadPoolExecutor(8) as ex: n=sum(ex.map(do,jobs))
print('files',len(jobs),'MB',n/1e6)
