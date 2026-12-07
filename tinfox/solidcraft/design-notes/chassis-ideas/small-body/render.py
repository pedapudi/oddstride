"""Render SVG sheets to PNG with librsvg/cairo (same method as preview_forms.py) and compose sheets."""
import ctypes as c, io, sys
from pathlib import Path
from xml.etree import ElementTree as et
from PIL import Image
p, i = c.c_void_p, c.c_int
fn = c.CFUNCTYPE(i, p, p, c.c_uint)
libs = {k: c.CDLL(v) for k, v in dict(cairo='libcairo.so.2', svg='librsvg-2.so.2', gobject='libgobject-2.0.so.0').items()}
def bind(lib, name, result, *args):
    f = getattr(libs[lib], name); f.restype, f.argtypes = result, args
    return f
new = bind('svg', 'rsvg_handle_new_from_file', p, c.c_char_p, p)
render = bind('svg', 'rsvg_handle_render_cairo', i, p, p)
surface = bind('cairo', 'cairo_image_surface_create', p, i, i, i)
context = bind('cairo', 'cairo_create', p, p)
scale_ = bind('cairo', 'cairo_scale', None, p, c.c_double, c.c_double)
png = bind('cairo', 'cairo_surface_write_to_png_stream', i, p, fn, p)
clear = bind('cairo', 'cairo_destroy', None, p)
discard = bind('cairo', 'cairo_surface_destroy', None, p)
unref = bind('gobject', 'g_object_unref', None, p)
def render_file(path, k=1.0):
    path = Path(path)
    r = et.parse(path).getroot()
    w, h = (int(float(r.attrib[a])) for a in ('width', 'height'))
    s = surface(0, round(w * k), round(h * k)); ctx = context(s); scale_(ctx, k, k); a = new(bytes(path), None)
    assert a and render(a, ctx), path
    data = io.BytesIO()
    @fn
    def collect(_, buf, n): data.write(c.string_at(buf, n)); return 0
    assert png(s, collect, None) == 0
    clear(ctx); discard(s); unref(a)
    im = Image.open(data).convert('RGBA')
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
    return bg.convert('RGB')
if __name__ == '__main__':
    out = Path(sys.argv[1]); k = float(sys.argv[2])
    for f in sys.argv[3:]:
        render_file(f, k).save(out / (Path(f).stem + '.png'))
