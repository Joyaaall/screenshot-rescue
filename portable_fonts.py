"""Fonts for synthetic demo images and smoke checks on Windows/Linux."""
from PIL import ImageFont

def load_font(size,bold=False,mono=False):
    family='DejaVuSansMono' if mono else 'DejaVuSans'
    linux=family+('-Bold' if bold else '')+'.ttf'
    windows='consola.ttf' if mono else 'arialbd.ttf' if bold else 'arial.ttf'
    candidates=[linux,'/usr/share/fonts/truetype/dejavu/'+linux,'C:/Windows/Fonts/'+windows]
    for candidate in candidates:
        try:return ImageFont.truetype(candidate,size)
        except OSError:pass
    return ImageFont.load_default(size=size)
