"""Optional rebuild with Pillow, NumPy and curl. Run from IGNIS."""
from PIL import Image
from io import BytesIO
import subprocess,zlib,json,math
from pathlib import Path
import numpy as np
DEM='Copernicus_DSM_COG_30_N11_00_E076_00_DEM'
land='https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N09E075_Map.tif'
def fetch(url,*extra):
    return subprocess.check_output(['curl','--max-time','60','-fsS',*extra,url])
def load():
    im=Image.open(BytesIO(fetch(f'https://copernicus-dem-90m.s3.amazonaws.com/{DEM}/{DEM}.tif')))
    assert im.size==(1200,1200)
    h=np.array(im)
    Image.MAX_IMAGE_PIXELS=None
    tags=Image.open(BytesIO(fetch(land,'-r','0-65535','--max-filesize','100000'))).tag_v2
    assert (tags[256],tags[257],tags[322],tags[259],tags[317])==(36000,36000,1024,8,1)
    blocks={}
    def cover(x,y):
        k=(y//1024)*36+x//1024
        if k not in blocks:
            a=tags[324][k];n=tags[325][k]
            raw=fetch(land,'-r',f'{a}-{a+n-1}','--max-filesize',str(n))
            assert len(raw)==n
            blocks[k]=zlib.decompress(raw)
            assert len(blocks[k])==1024**2
        return blocks[k][y%1024*1024+x%1024]
    lat,lon=11.4007267,76.7358165
    east=111320*math.cos(math.radians(lat))
    north=110620
    cells=[]
    for j in range(64):
        for i in range(64):
            la=lat+(31.5-j)*100/north;lo=lon+(i-31.5)*100/east
            x=(lo-76)*1200;y=(12-la)*1200
            a,b=int(x),int(y);u,v=x-a,y-b
            z=(1-v)*((1-u)*h[b,a]+u*h[b,a+1])+v*((1-u)*h[b+1,a]+u*h[b+1,a+1])
            vals=[cover(int((lo-75+dx/east)*12000),int((12-la+dy/north)*12000)) for dx in range(-45,46,10) for dy in range(-45,46,10)]
            cells.append([round(float(z)),sum(c==10 for c in vals),sum(c in (20,30,40) for c in vals),sum(c==80 for c in vals),sum(c==50 for c in vals)])
    Path('backend/nilgiris.json').write_text(json.dumps(cells,separators=(',',':')))
    print(np.min(cells,0),np.max(cells,0),np.mean(cells,0),cells[2070])
if __name__=='__main__':load()
