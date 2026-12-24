import sys, numpy as np, rasterio
from concurrent.futures import ThreadPoolExecutor
from rasterio.windows import from_bounds
from pystac_client import Client
out=sys.argv[1]
c=Client.open("https://earth-search.aws.element84.com/v1")
ids=["S2A_29SNT_20230322_0_L2A","S2A_29SNT_20230411_0_L2A","S2A_29SNT_20230421_0_L2A","S2B_29SNT_20230426_0_L2A"]
items={i.id:i for i in c.search(collections=["sentinel-2-l2a"],ids=ids).items()}
items.update({i.id:i for i in c.search(collections=["sentinel-2-l2a"],bbox=[-7.6,33.55,-7.55,33.6],datetime="2023-03-22").items()})
print(sorted(items))
B=(590000,3701200,597000,3706400)     # close window, 10 m
O=(548000,3680000,648000,3730000)     # overview, 100 m
env=dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",AWS_NO_SIGN_REQUEST="YES")
def rd(job):
    i,b,bounds,res=job
    with rasterio.Env(**env), rasterio.open(items[i].assets[b].href) as s:
        w=from_bounds(*bounds,s.transform); h=int((bounds[3]-bounds[1])/res); ww=int((bounds[2]-bounds[0])/res)
        return job,s.read(1,window=w,out_shape=(h,ww),boundless=True,fill_value=0).astype("f4")
jobs=[(i,b,B,10) for i in ids for b in ("red","green","blue")]
jobs+=[(i,b,O,100) for i in items if "20230322" in i and ("29SNT" in i or "29SPT" in i) for b in ("red","green","blue")]
with ThreadPoolExecutor(8) as ex: res=list(ex.map(rd,jobs))
np.savez_compressed(out,**{f"{i}|{b}|{r}":a for (i,b,_,r),a in res})
for (i,b,_,r),a in res:
    if b=="red": print(i,r,a.shape,"p2/50/98",np.percentile(a[a>0],[2,50,98]).round(),"boa",items[i].properties.get("earthsearch:boa_offset_applied"),items[i].properties.get("s2:processing_baseline"),"zero",round(float((a==0).mean()),3))
