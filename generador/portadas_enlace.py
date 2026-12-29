# -*- coding: utf-8 -*-
"""Portada (1200x630) que sale al compartir cada página por WhatsApp, Facebook, etc. Solo logo y nombre de la página, sin fotos
(presi, 28/12/2026). Una por página: presi, 29/12/2026, «no se si está optimizado cada pagina con su portada».
construir.py la llama en cada página: una jornada nueva tiene la suya sin tocar nada."""
import os, re
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(RAIZ, 'public')
BASE = 'assets/og-liga-pava-logo.jpg'
LETRA = os.path.join(RAIZ, 'generador', 'herramientas', 'Anton.ttf')
PROPIAS = {'': BASE, 'gala/': 'assets/og-gala-pava-logo.jpg', 'copas/': 'assets/og-copa-pava-logo.jpg'}
TITULOS = {'ligas/': 'Nuestras ligas', 'ligas/futbol-7/': 'Fútbol 7', 'ligas/futbol-7-femenino/': 'Fútbol 7 femenino', 'ligas/futbol-5/': 'Fútbol 5',
           'precios/': 'Precios', 'sedes/': 'Nuestros campos', 'sedes/la-pava-stadium/': 'La Pava Stadium', 'sedes/constanti-miranda/': 'Constantí Miranda',
           'jornadas/': 'Clasificación y resultados', 'normativa/': 'Normativa', 'preguntas-frecuentes/': 'Preguntas frecuentes', 'pava-media/': 'Pava Media',
           'nosotros/': 'Sobre nosotros', 'privacidad-cookies/': 'Privacidad y cookies', 'liga-futbol-7-barcelona/': 'Fútbol 7 cerca de Barcelona'}


def titulo(ruta):
    m = re.fullmatch(r'jornadas/t\d+-jornada-(\d+)/', ruta)
    return f'Jornada {m.group(1)}' if m else TITULOS.get(ruta)


def _fondo():
    """la base sin su texto: las filas 466-590 se rellenan con el degradado de arriba y de abajo"""
    im = Image.open(os.path.join(PUB, BASE)).convert('RGB')
    y0, y1 = 464, 592
    a, b = (im.crop((0, y, 1200, y + 1)).resize((60, 1), Image.BOX).resize((1200, 1), Image.BICUBIC) for y in (y0, y1))
    tira = Image.new('RGB', (1200, 2)); tira.paste(a, (0, 0)); tira.paste(b, (0, 1))
    for y in range(y0, y1 + 1):
        im.paste(Image.blend(a, b, (y - y0) / (y1 - y0)), (0, y))
    return im


def portada(ruta):
    """ruta de la imagen para esa página; la crea si no existe"""
    if ruta in PROPIAS:
        return PROPIAS[ruta]
    t = titulo(ruta)
    if not t:
        return BASE
    rel = 'assets/og/' + ruta.strip('/').replace('/', '-') + '.jpg'
    dest = os.path.join(PUB, rel)
    if not os.path.exists(dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        im, t, tam = _fondo(), t.upper(), 108
        while ImageFont.truetype(LETRA, tam).getlength(t) > 1040:
            tam -= 2
        ImageDraw.Draw(im).text((600, 540 if re.search('[ÁÉÍÓÚ]', t) else 526), t, font=ImageFont.truetype(LETRA, tam), fill='#F7F3EC', anchor='mm')
        im.save(dest, quality=90, optimize=True)
    return rel
