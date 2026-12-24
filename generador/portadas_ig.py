"""Portadas de las publicaciones de Instagram de cada jornada → public/assets/ig/<código>.jpg + datos/instagram-portadas.json.

Presi, 21/12/2026: «la posicion más armónica de los post de instagram en las cronicas de la jornada como hace mipequeñafabrica,
fijate que las pone redondeadas y sin esos acabados que sobresalen». Sustituye al reproductor incrustado de Instagram.
Solo lectura. Usa la clave de bot-config.json a través de instagram.py del bot y nunca la escribe en pantalla.
Solo descarga las portadas que faltan. Si no hay red o clave, avisa y la web sigue con lo que ya tiene.
Uso: python generador/portadas_ig.py [carpeta liga-pava-posts]
"""
import glob
import io
import json
import os
import sys
import urllib.request

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BOT = 'D:/CLAUDE CEREBRO/bot telegram/liga-pava-posts'
INDICE = os.path.join(RAIZ, 'datos', 'instagram-portadas.json')
SALIDA = os.path.join(RAIZ, 'public', 'assets', 'ig')


def codigo(url):
    return url.rstrip('/').split('/')[-1]


def portadas(bot=BOT):
    ind = json.load(open(INDICE, encoding='utf-8')) if os.path.exists(INDICE) else {}
    pide = {codigo(p['url']) for f in glob.glob(os.path.join(RAIZ, 'datos', 'jornadas', 't*-j??.json'))
            for p in json.load(open(f, encoding='utf-8'))['instagram'] if p.get('url')}
    faltan = {c for c in pide if c not in ind or not os.path.exists(os.path.join(SALIDA, c + '.jpg'))}
    if not faltan:
        return 0
    try:
        from PIL import Image
        sys.path.insert(0, os.path.join(bot, '..', 'skill-liga-pava', 'scripts'))
        import instagram as ig
        token = json.load(open(os.path.join(bot, 'bot-config.json'), encoding='utf-8'))['instagram_token']
        medios = json.load(open(os.path.join(bot, 'datos-instagram', 'medios.json'), encoding='utf-8'))
    except Exception as ex:
        print('AVISO portadas de Instagram:', type(ex).__name__)
        return 0
    os.makedirs(SALIDA, exist_ok=True)
    hechas = 0
    for m in medios.values():
        c = codigo(m.get('permalink') or '')
        if c not in faltan:
            continue
        try:
            d = ig.get(m['id'], token, fields='media_type,media_product_type,media_url,thumbnail_url')
            url = d.get('thumbnail_url') if d.get('media_type') == 'VIDEO' else d.get('media_url')
            im = Image.open(io.BytesIO(urllib.request.urlopen(url, timeout=30).read())).convert('RGB')
            im.thumbnail((720, 1280))
            im.save(os.path.join(SALIDA, c + '.jpg'), 'JPEG', quality=82, optimize=True, progressive=True)
            ind[c] = {'tipo': {'VIDEO': 'video', 'CAROUSEL_ALBUM': 'carrusel'}.get(d.get('media_type'), 'imagen'), 'w': im.width, 'h': im.height}
            hechas += 1
        except Exception as ex:  # sin detalles: el error de la API podría llevar la clave en la dirección
            print('AVISO portada', c, type(ex).__name__)
    json.dump(ind, open(INDICE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    return hechas


if __name__ == '__main__':
    print('portadas nuevas:', portadas(sys.argv[1] if len(sys.argv) > 1 else BOT))
