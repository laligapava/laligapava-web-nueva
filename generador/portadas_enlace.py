# -*- coding: utf-8 -*-
"""Portada (1200x630) que sale al compartir cada página por WhatsApp, Facebook, etc. Solo logo y nombre de la página, sin fotos
(presi, 28/12/2026). Una por página: presi, 29/12/2026, «no se si está optimizado cada pagina con su portada».
Supratítulo: presi, 29/12/2026, «en todas las que no sea la home page, meteria encima del titular la liga pava | futbol 7 en directo».
construir.py la llama en cada página: una jornada nueva tiene la suya sin tocar nada. Para rehacerlas, borra public/assets/og/."""
import os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(RAIZ, 'public')
BASE = 'assets/og-liga-pava-logo.jpg'
LETRA = os.path.join(RAIZ, 'generador', 'herramientas', 'Anton.ttf')
SUPRA = 'LA LIGA PAVA  |  FÚTBOL 7 EN DIRECTO'
OTRO_LOGO = {'gala/': 'assets/og-gala-pava-logo.jpg', 'copas/': 'assets/og-copa-pava-logo.jpg'}
TITULOS = {'gala/': 'Gala Pava', 'copas/': 'Copa Pava', 'ligas/': 'Nuestras ligas', 'ligas/futbol-7/': 'Fútbol 7',
           'ligas/futbol-7-femenino/': 'Fútbol 7 femenino', 'ligas/futbol-5/': 'Fútbol 5', 'precios/': 'Precios', 'sedes/': 'Nuestros campos',
           'sedes/la-pava-stadium/': 'La Pava Stadium', 'sedes/constanti-miranda/': 'Constantí Miranda', 'jornadas/': 'Clasificación y resultados',
           'normativa/': 'Normativa', 'preguntas-frecuentes/': 'Preguntas frecuentes', 'pava-media/': 'Pava Media', 'nosotros/': 'Sobre nosotros',
           'privacidad-cookies/': 'Privacidad y cookies', 'liga-futbol-7-barcelona/': 'Fútbol 7 cerca de Barcelona',
           'liga-futbol-7-viladecans-prat-cornella/': 'Viladecans, El Prat y Cornellà'}
_hechos = {}


def titulo(ruta):
    m = re.fullmatch(r'jornadas/t\d+-jornada-(\d+)/', ruta)
    return f'Jornada {m.group(1)}' if m else TITULOS.get(ruta)


def _lienzo(base):
    """Logo de la base algo más pequeño sobre su mismo degradado, con sitio debajo para dos líneas."""
    if base in _hechos:
        return _hechos[base].copy()
    im = Image.open(os.path.join(PUB, base)).convert('RGB')
    a = np.asarray(im, float)[::6, ::6]
    yy, xx = np.mgrid[0:630:6, 0:1200:6]
    vale = (xx < 330) | (xx > 870) | (yy > 595)          # fuera del logo y del rótulo
    def termino(x, y):
        r = np.hypot((x - 600) / 600, (y - 270) / 420)
        return np.stack([np.ones_like(r)] + [np.exp(-(r / s) ** 2) for s in (.25, .4, .6, .85, 1.2)] + [y / 630.], -1)
    X = termino(xx.astype(float), yy.astype(float))
    XtX = X[vale].T @ X[vale] + np.eye(X.shape[-1]) * .5  # algo de freno: el centro no tiene muestras
    W = np.linalg.solve(XtX, X[vale].T @ a[vale])
    y2, x2 = np.mgrid[0:630, 0:1200].astype(float)
    fondo = Image.fromarray(np.clip(termino(x2, y2) @ W, a[0, 0], 255).astype('uint8'))
    # silueta del logo: lo que se aparta del degradado, sin huecos por dentro
    dif = np.abs(np.asarray(im, float) - np.asarray(fondo, float)).max(-1) > 38
    dif[:, :372] = dif[:, 828:] = False
    dif[468:] = False
    m = Image.fromarray(dif.astype('uint8') * 255).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(5))
    ImageDraw.floodfill(m, (0, 0), 128)
    m = m.point(lambda v: 0 if v == 128 else 255).filter(ImageFilter.MinFilter(5))
    k = .87
    chico = im.resize((int(1200 * k), int(630 * k)), Image.LANCZOS)
    m = m.filter(ImageFilter.GaussianBlur(1)).resize(chico.size, Image.LANCZOS)
    fondo.paste(chico, (600 - chico.width // 2, 6), m)
    _hechos[base] = fondo
    return fondo.copy()


def portada(ruta):
    """ruta de la imagen para esa página; la crea si no existe"""
    t = titulo(ruta)
    if not t:
        return BASE
    rel = 'assets/og/' + ruta.strip('/').replace('/', '-') + '.jpg'
    dest = os.path.join(PUB, rel)
    if not os.path.exists(dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        im, t, tam = _lienzo(OTRO_LOGO.get(ruta, BASE)), t.upper(), 104
        while ImageFont.truetype(LETRA, tam).getlength(t) > 1040:
            tam -= 2
        d = ImageDraw.Draw(im)
        d.text((600, 460), SUPRA, font=ImageFont.truetype(LETRA, 38), fill='#FF8A3D', anchor='ms')
        d.text((600, 594), t, font=ImageFont.truetype(LETRA, tam), fill='#F7F3EC', anchor='ms')
        im.save(dest, quality=92, optimize=True)
    return rel
