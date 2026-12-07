import ctypes as c
import io
import sys
from pathlib import Path
from xml.etree import ElementTree as et
from PIL import Image
p,i=c.c_void_p,c.c_int
fn=c.CFUNCTYPE(i,p,p,c.c_uint)
libs={k:c.CDLL(v) for k,v in dict(cairo='libcairo.so.2',svg='librsvg-2.so.2',gobject='libgobject-2.0.so.0').items()}
def bind(lib,name,result,*args):
 f=getattr(libs[lib],name);f.restype,f.argtypes=result,args
 return f
new=bind('svg','rsvg_handle_new_from_file',p,c.c_char_p,p)
render=bind('svg','rsvg_handle_render_cairo',i,p,p)
surface=bind('cairo','cairo_image_surface_create',p,i,i,i)
context=bind('cairo','cairo_create',p,p)
png=bind('cairo','cairo_surface_write_to_png_stream',i,p,fn,p)
clear=bind('cairo','cairo_destroy',None,p)
discard=bind('cairo','cairo_surface_destroy',None,p)
unref=bind('gobject','g_object_unref',None,p)
formkeys=('keel','dock','crown','shoulder')
views=('side','plan','iso','front')
def render_file(job):
 path=Path(job)
 r=et.parse(path).getroot()
 w,h=(int(r.attrib[k]) for k in ('width','height'))
 s=surface(0,w,h);ctx=context(s);a=new(bytes(path),None)
 assert a and render(a,ctx),path
 data=io.BytesIO()
 @fn
 def collect(_,buf,n): data.write(c.string_at(buf,n)); return 0
 assert png(s,collect,None)==0
 clear(ctx);discard(s);unref(a)
 return Image.open(data).convert('RGB')
scale=.55
canvas=Image.new('RGB',(1484,1185),'white')
for row,key in enumerate(formkeys):
 for col,view in enumerate(views):
  im=render_file(f'form_{key}_{view}.svg')
  canvas.paste(im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS),
               ((0,455,910,1253)[col],row*296))
canvas.save('forms_preview.png')
canvas=Image.new('RGB',(620,520),'white')
for row,key in enumerate(('center','offset')):
 for col,view in enumerate(('side','plan')):
  im=render_file(f'neck_{key}_{view}.svg')
  canvas.paste(im,(col*310,row*260))
canvas.save('necks_preview.png')
