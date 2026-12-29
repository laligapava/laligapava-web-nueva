"""Avisa a Bing (y a los demás buscadores de IndexNow) de las páginas que han cambiado. Google no usa IndexNow: relee solo el sitemap.
Presi, 29/12/2026: «Recuerda actualizar el resto de webs de indexación como sería bing, Google search consolé, sitemap...».
Lo lanza publicar_oficial.py al publicar en main. La clave es pública por diseño (raiz/<clave>.txt); no borrar ese archivo.
Uso a mano: python generador/avisa_buscadores.py [ruta/ …]   (sin rutas: todo el sitemap)"""
import glob, json, os, re, sys, urllib.request
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = 'https://www.laligapava.com/'


def clave():
    f = [x for x in glob.glob(os.path.join(AQUI, 'raiz', '*.txt')) if re.fullmatch(r'[0-9a-f]{32}\.txt', os.path.basename(x))]
    return os.path.basename(f[0])[:-4] if f else None


def avisa(rutas=None):
    k = clave()
    if not k:
        return 'sin clave IndexNow'
    if rutas is None:
        x = open(os.path.join(AQUI, 'public', 'sitemap.xml'), encoding='utf-8').read()
        urls = re.findall(r'<loc>([^<]+)</loc>', x)
    else:
        urls = [WEB + r.lstrip('/') for r in rutas]
    if not urls:
        return 'nada que avisar'
    cuerpo = json.dumps({'host': 'www.laligapava.com', 'key': k, 'keyLocation': f'{WEB}{k}.txt', 'urlList': sorted(set(urls))}).encode()
    try:
        r = urllib.request.urlopen(urllib.request.Request('https://api.indexnow.org/indexnow', data=cuerpo,
                                   headers={'Content-Type': 'application/json; charset=utf-8'}), timeout=20)
        return f'IndexNow {r.status}: {len(set(urls))} direcciones'
    except Exception as ex:  # nunca estropea una publicación
        return f'IndexNow no disponible: {ex}'


if __name__ == '__main__':
    print(avisa(sys.argv[1:] or None))
