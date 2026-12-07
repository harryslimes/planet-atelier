"""Render a painted planet map (elevation + material grids) as a shaded equirectangular PNG."""
import base64,struct,zlib
import numpy as np


def png_bytes(rgb):
 """Minimal RGB PNG encoder (no dependencies)."""
 h,w,_=rgb.shape;raw=b''.join(b'\x00'+rgb[y].astype(np.uint8).tobytes() for y in range(h))
 def chunk(tag,data):return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,6))+chunk(b'IEND',b'')


def render(elevation,material,materials,scale=2,graticule=30):
 """North up, longitude -180 at the left. Land is hillshaded from its elevation; water is shaded slightly by depth."""
 rows,cols=elevation.shape;palette=np.array([m['color'] for m in materials],float)
 rgb=palette[np.clip(material,0,len(materials)-1)]
 ocean=np.array([bool(m.get('ocean')) for m in materials])[np.clip(material,0,len(materials)-1)]
 # Hillshade: light from the north-west, gradient scaled so ~1% of radius per cell reads clearly.
 gy,gx=np.gradient(np.where(ocean,0,elevation));shade=np.clip(1+(-gx*.7+gy*.7)*rows*1.6,.7,1.25)
 depth=np.clip(1+np.minimum(elevation,0)*6,.6,1)
 rgb=np.clip(rgb*np.where(ocean,depth,shade)[...,None],0,255)
 rgb=rgb[::-1]  # row 0 is the south pole in the grid
 rgb=np.repeat(np.repeat(rgb,scale,0),scale,1)
 if graticule:
  H,W=rgb.shape[:2]
  for lat in range(-90+graticule,90,graticule):rgb[int((90-lat)/180*H)-0]=rgb[int((90-lat)/180*H)]*.75+255*.25*(lat==0)
  for lon in range(-180+graticule,180,graticule):
   x=int((lon+180)/360*W);rgb[:,x]=rgb[:,x]*.75+255*.25*(lon==0)
 return rgb.astype(np.uint8)


def data_url(rgb):return 'data:image/png;base64,'+base64.b64encode(png_bytes(rgb)).decode()
