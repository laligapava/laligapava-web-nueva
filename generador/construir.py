"""Construye la web estática de La Liga Pava en public/ a partir de datos/ (liga.json, temporada.json, jornadas/*.json).

Presi, 19/12/2026: «podrias copiar si quieres como lo tiene estructurado lo de tikitaka con esa manera interactiva que me gusta,
siguiendo nuestro estilo claramente» e «incluso puedes crear un diseño algo diferente para que sea mas intuitivo y facil».
Una página por pregunta (competición, sede, precios, jornada, gala, FAQ), todo el texto en el HTML para buscadores e IAs
(lo interactivo sólo enseña u oculta), datos estructurados schema.org, sitemap con lastmod y llms.txt.

Uso: python generador/construir.py   (después de sincronizar.py). Sin dependencias fuera de la librería estándar.
"""
import datetime as dt
import formulario
import glob
import html
import json
import os
import re
import shutil
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(RAIZ, 'public')
# LIGA_BORRADOR=1 construye en ../borrador-web, fuera de public/, con las páginas que el presi aún no ha aprobado.
BORRADOR = os.environ.get('LIGA_BORRADOR') == '1'
if BORRADOR:
    _bor = os.path.join(os.path.dirname(RAIZ), 'borrador-web')
    shutil.copytree(PUB, _bor, dirs_exist_ok=True)
    PUB = _bor
L = json.load(open(os.path.join(RAIZ, 'datos', 'liga.json'), encoding='utf-8'))
T = json.load(open(os.path.join(RAIZ, 'datos', 'temporada.json'), encoding='utf-8'))
NORMA = json.load(open(os.path.join(RAIZ, 'datos', 'normativa.json'), encoding='utf-8'))
_eq = os.path.join(RAIZ, 'datos', 'equipos.json')
EQ = json.load(open(_eq, encoding='utf-8')) if os.path.exists(_eq) else {'equipos': [], 'fuente': ''}
KL_ID = {x['nombre']: x['klasifica_id'] for x in EQ['equipos'] if x.get('klasifica_id')}
J = sorted((json.load(open(f, encoding='utf-8')) for f in glob.glob(os.path.join(RAIZ, 'datos', 'jornadas', '*.json'))),
           key=lambda j: (j['temporada'], j['jornada']))
URL = L['url']
HOY = dt.date.today().isoformat()
HOY_TXT = f"{dt.date.today().day} de {['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'][dt.date.today().month - 1]} de {dt.date.today().year}"
import hashlib
# Versión de CSS/JS por contenido: si cambia el estilo, cambia la URL y ningún móvil se queda con el antiguo en caché
# (presi, 19/12/2026, capturas del iPhone con la plantilla sin estilo).
VER = hashlib.md5(b''.join(open(os.path.join(RAIZ, 'estilo', f), 'rb').read() for f in ('web.css', 'web.js'))).hexdigest()[:10]
SEDES = {s['id']: s for s in L['sedes']}
BCN = BORRADOR or L['pagina_barcelona']['publicada']
ZONA = BORRADOR or L['pagina_zona']['publicada']
RUTA_ZONA = 'liga-futbol-7-viladecans-prat-cornella/'
e = html.escape
# Reseñas de Google. Presi, 29/12/2026: «cuando tengamos reseñas podriamos dejar el logo de las valoraciones encima del landing (justo donde
# sale vuelve el 10 enero, ahi se cambiaria a cada domingo en directo + las valoraciones de google y que puedan clicar para verlas)».
# Presi, 30/12/2026: «No se puede poner el globo más pequeño solo las estrellas y la cantidad de reviews? Como etiqueta en esquina derecha de la foto». Y: «Más minimalista vaya»: sin caja, abajo a la derecha (arriba tapaba el pelo).
# Después, sobre seis estilos: «Me gusta la de G de Google, no sé si se podría poner arriba derecha sin tapar la cara».
# datos/google.json = {nota, total}; lo rellena sincronizar.py desde el bot. Sale solo a partir de RESENAS_MIN. Sin aggregateRating en los
# datos estructurados: Google no admite que una web marque las estrellas de su propio negocio.
RESENAS_MIN = 5
URL_RESENAS = 'https://search.google.com/local/reviews?placeid=ChIJN17lXv2ssGEREYBQU5csYks'
_G = os.path.join(RAIZ, 'datos', 'google.json')
RESENAS = json.load(open(_G, encoding='utf-8')) if os.path.exists(_G) else {}
G_LOGO = ('<svg viewBox="0 0 48 48" width="14" height="14" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3A12 12 0 1 1 24 12c3 0 5.8 1.1 8 3l5.6-5.700A20 20 0 1 0 44 24c0-1.2-.1-2.4-.4-3.500z"/>'
          '<path fill="#FF3D00" d="m6.3 14.7 6.6 4.800A12 12 0 0 1 24 12c3 0 5.8 1.1 8 3l5.6-5.700A20 20 0 0 0 6.3 14.700z"/>'
          '<path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.200l-6.2-5.200A12 12 0 0 1 12.7 28l-6.5 5A20 20 0 0 0 24 44z"/>'
          '<path fill="#1976D2" d="M43.6 20.500H42V20H24v8h11.300a12 12 0 0 1-4.1 5.600l6.2 5.200C37 39.2 44 34 44 24c0-1.2-.1-2.4-.4-3.500z"/></svg>')


def insignia_google():
    if RESENAS.get('total', 0) < RESENAS_MIN:
        return ''
    n = f"{RESENAS['nota']:.1f}".replace('.', ',')
    return (f'<a class="g-res" href="{URL_RESENAS}" target="_blank" rel="noopener" aria-label="{n} de 5 en Google, {RESENAS["total"]} reseñas. Ver las reseñas">'
            f'{G_LOGO}<b>{n}</b><i aria-hidden="true">★</i></a>')


PAGINAS = []  # (ruta, lastmod, imágenes)
# Imagen al compartir cada página (SEO, 20/12/2026): una foto real de la propia página en vez del logo genérico.
from portadas_enlace import portada as portada_enlace  # imagen al compartir, una por página: solo logos, sin fotos (presi, 28 y 29/12/2026)
WA = f"https://wa.me/{L['contacto']['whatsapp'].lstrip('+')}?text=" + 'Hola%2C%20quiero%20informaci%C3%B3n%20de%20La%20Liga%20Pava'
# Presi, 28/12/2026: «en vez de eventos pon en competiciones ligas (porque definimos las ligas) y en eventos competiciones»; después: «y si en vez de competiciones metemos copas? porque en verdad son 2 copas». Las direcciones pasan a /ligas/ y /copas/ («no se deberia cambiar eso tambien?»); las antiguas redirigen (publicar_oficial.py).
MENU = [('Ligas', 'ligas/'), ('Copas', 'copas/'), ('Precios', 'precios/'), ('Sedes', 'sedes/'), ('Jornadas', 'jornadas/'), ('Equipos', L['redes']['klasifica'].rstrip('/') + '/?tab=teams'),
        ('Gala', 'gala/'), ('Preguntas', 'preguntas-frecuentes/'), ('Normativa', 'normativa/'), ('Nosotros', 'nosotros/')]  # presi, 24/12/2026: normativa en el menú y nosotros lo último


def medida_img(ruta):
    """ancho y alto reales, para que la página no salte al cargar"""
    from PIL import Image
    w, h = Image.open(ruta).size
    return f' width="{w}" height="{h}"'


def eur(n):
    return f'{n:,}'.replace(',', '.') + ' €'


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'


ORG = {'@context': 'https://schema.org', '@type': 'SportsOrganization', '@id': URL + '/#liga', 'name': L['nombre'], 'url': URL + '/',
       'logo': URL + '/assets/logo-halcon.png', 'sport': 'Fútbol 7', 'foundingDate': str(L['fundacion']),
       'founder': {'@type': 'Person', 'name': L['fundador']}, 'slogan': L['lema'],
       'description': f"{L['propuesta']['frase']} Liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat desde {L['fundacion']}, con sedes en Castelldefels y Sant Boi de Llobregat.",
       'knowsAbout': ['Fútbol 7', 'Fútbol 7 femenino', 'Fútbol 5', 'Fútbol amateur', 'Retransmisión deportiva en directo', 'Streaming narrado', 'Multicampo'],
       'sameAs': [v for k, v in L['redes'].items() if isinstance(v, str) and v.startswith('http')],
       'areaServed': ['Castelldefels', 'Sant Boi de Llobregat', 'Gavà', 'Viladecans', 'El Prat de Llobregat', 'Cornellà de Llobregat', "Hospitalet de Llobregat", 'Baix Llobregat', 'Barcelona'],
       'email': L['contacto']['email'], 'telephone': L['contacto']['whatsapp'],
       'contactPoint': {'@type': 'ContactPoint', 'contactType': 'inscripciones', 'telephone': L['contacto']['whatsapp'],
                        'email': L['contacto']['email'], 'availableLanguage': ['es', 'ca']},
       'location': [{'@type': 'SportsActivityLocation', 'name': s['nombre'],
                     'address': {'@type': 'PostalAddress', 'addressLocality': s['ciudad'], 'addressRegion': 'Barcelona', 'addressCountry': 'ES'},
                     **({'geo': {'@type': 'GeoCoordinates', 'latitude': s['lat'], 'longitude': s['lng']}} if s.get('lat') else {}),
                     'hasMap': s['mapa']} for s in L['sedes']],
       'sameAs': [v for v in L['redes'].values()]}


KLASIFICA = 'https://laligapava.klasifica.app/'
# Presi, 29/12/2026: «todo el apartado de equipos se elimine y que todo aquello que redireccionaba a equipos se redireccione bien a
# klasifica». Las fichas de equipo son de Klasifica (patrocinador): no volver a crear páginas de equipo aquí. /teams da 404; el listado es ?tab=teams.
KL_EQUIPOS = KLASIFICA + '?tab=teams'
FUERA = ' target="_blank" rel="noopener"'


def url_eq(nombre):
    return f'{KLASIFICA}team/{KL_ID[nombre]}' if nombre in KL_ID else KL_EQUIPOS


def enlaza_texto(h, palabra, url, externo=True):
    out, dentro = [], 0
    for trozo in re.split(r'(<[^>]+>)', h):
        if trozo.startswith('<'):
            t = trozo.lower()
            if re.match(r'<(a|script|style|button|title|h1|h2|summary)[\s>]', t):
                dentro += 1
            elif re.match(r'</(a|script|style|button|title|h1|h2|summary)>', t):
                dentro = max(0, dentro - 1)
            out.append(trozo)
        else:
            out.append(trozo if dentro else trozo.replace(palabra, f'<a href="{url}"{" rel=noopener" if externo else ""}>{palabra}</a>'))
    return ''.join(out)


def enlaza_klasifica(h):
    """Presi, 19/12/2026: «cuando se referencia a klasifica, enlazalo a la web donde se sacan todos los datos». Solo en el texto
    visible y fuera de enlaces y scripts."""
    out, dentro = [], 0
    for trozo in re.split(r'(<[^>]+>)', h):
        if trozo.startswith('<'):
            t = trozo.lower()
            if re.match(r'<(a|script|style|button|title|summary)[\s>]', t):
                dentro += 1
            elif re.match(r'</(a|script|style|button|title|summary)>', t):
                dentro = max(0, dentro - 1)
            out.append(trozo)
        else:
            out.append(trozo if dentro else trozo.replace('Klasifica', f'<a href="{KLASIFICA}" rel="noopener">Klasifica</a>'))
    return ''.join(out)


TITULO_CORTO = {  # SEO 20/12/2026: títulos de ≤ 65 caracteres con la búsqueda principal delante
    '': 'Liga de fútbol 7 en directo en el Baix Llobregat · La Liga Pava',
    'precios/': 'Precios de la liga de fútbol 7 y fútbol 5 · La Liga Pava',
    'ligas/': 'Ligas de fútbol 7, femenino y fútbol 5 · La Liga Pava',
    'gala/': 'Gala Pava 2027 · 8 de mayo · Castelldefels · La Liga Pava',
    'jornadas/': 'Clasificación y resultados · Temporada 2026/27 · La Liga Pava',
    'normativa/': 'Normativa y reglamento de fútbol 7 · La Liga Pava',
    'preguntas-frecuentes/': 'Preguntas frecuentes sobre la liga de fútbol 7 · La Liga Pava',
    'sedes/': 'Campos de fútbol 7 en Castelldefels y Sant Boi · La Liga Pava',
    'sedes/la-pava-stadium/': 'Liga de fútbol 7 en Castelldefels · La Pava Stadium',
    'sedes/constanti-miranda/': 'Liga de fútbol 7 en Sant Boi · Constantí Miranda',
    'pava-media/': 'Pava Media · productora audiovisual deportiva en Barcelona',
    'nosotros/': 'Sobre nosotros y contacto · La Liga Pava',
}
DESC_PORTADA = ('La única liga de fútbol 7 amateur en directo: partidos narrados en streaming en Castelldefels y Sant Boi. '
                'Superliga y Liga Oro. Plazas para enero de 2027.')

# Lo que se lee en Google (presi, 29/12/2026: «Me gustaría saber si la pava de Castelldefels también está posicionando y como mejorar los clics»)
DESC_SEDE = {
    'la-pava-stadium': 'Juega la liga de fútbol 7 de Castelldefels cada domingo: partidos narrados en directo, fotos y MVP. Vestuarios, parking gratis y bar. Reserva plaza.',
    'constanti-miranda': 'Juega la liga de fútbol 7 de Sant Boi cada domingo: partidos narrados en directo, fotos y MVP. Vestuarios, parking gratis y bar. Reserva plaza.',
}


def corta_desc(d, n=158):
    if len(d) <= n:
        return d
    trozo = d[:n]
    p = trozo.rfind('. ')
    return trozo[:p + 1] if p > 90 else trozo[:trozo.rfind(' ')].rstrip(',;:') + '…'


# Presi, 20/12/2026: «El logo de Olimpo en negro no se ve, mete el blanco mejor» (versión blanca oficial del bot).
ESCUDO_CAMBIO = {'https://klasifica-app-media.s3.eu-west-1.amazonaws.com/laligapava/teams/418a1e32eb7641afb4854205dd592e5b.webp': 'assets/escudos/olimpo-blanco.png'}


def escudos_ligeros():
    """Velocidad en móvil (presi, 29/12/2026: «En la versión web móvil, el pagespeed de la web de Google me sale mal»): los escudos de Klasifica
    pesan 20–85 KB para verse a 44 px. Copia ligera de 132 px. El nombre lleva el código de la imagen de Klasifica: si un equipo cambia
    de escudo, se baja el nuevo solo. Si la descarga falla, se queda el enlace de Klasifica."""
    import io
    import urllib.request
    from PIL import Image
    for x in EQ['equipos']:
        u = x.get('escudo')
        if not u or u in ESCUDO_CAMBIO:
            continue
        rel = f"assets/escudos/{x['slug']}-{os.path.splitext(os.path.basename(u))[0][:8]}.webp"
        dest = os.path.join(PUB, *rel.split('/'))
        if not os.path.exists(dest):
            try:
                im = Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=15).read())).convert('RGBA')
                im.thumbnail((132, 132), Image.LANCZOS)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                im.save(dest, 'WEBP', quality=86, method=6)
            except Exception as e:
                print('AVISO escudo', x['slug'], e)
                continue
        ESCUDO_CAMBIO[u] = rel


FUENTES = open(os.path.join(RAIZ, 'estilo', 'fuentes.css'), encoding='utf-8').read().replace('\n', '')
PRECARGA = ''.join(f'<link rel="preload" as="font" type="font/woff2" href="{u}" crossorigin>' for u in dict.fromkeys(
    re.search(r'url\(([^)]+)\)', b).group(1) for b in FUENTES.split('@font-face')[1:]
    if 'U+0000-00FF' in b and ("'Anton'" in b or "'Archivo'" in b)))


def tipografia(t):
    """Une con espacio duro lo que no debe quedar suelto en móvil (presi, 20/12/2026: «revisa todos esos pequeños detalles
    de formato móvil para que quede visualmente armonizado»): número + palabra siguiente, «FC» con su nombre y precios."""
    t = re.sub(r'(\d) (?=[^\s\d])', '\\1\u00a0', t)
    t = re.sub(r' (FC|F\.C\.|€)(?=$|[\s.,;:)])', '\u00a0\\1', t)
    t = re.sub(r' (de|en|y|a|el|la|e|o|un|al|del) (?=\S+[.,;:]?$)', ' \\1\u00a0', t)
    t = re.sub(r' (de|en|y|a|el|la|con|por|del|al|e|o) $', ' \\1\u00a0', t)
    return t


# Presi, 20/12/2026: «vas dejando bastante el • suelto en una línea … prefiero una frase principal y lo que continúe abajo,
# o el • centrado entre dos frases coherente». Los antetítulos con « · » solo se parten entre frase y frase.
PARTES_RE = re.compile(r'<span class="(eyebrow|k|cr-lab)">([^<]*?\s·\s[^<]*?)</span>')


def partes_html(m):
    trozos = re.split(r'\s·\s', m.group(2))
    dentro = '<span class="ey-sep" aria-hidden="true"> · </span>'.join(f'<span class="ey-p">{t}</span>' for t in trozos)
    return f'<span class="{m.group(1)}"><span class="ey-t">{dentro}</span></span>'


def partes_txt(t):
    """Texto corto con « · »: cada frase se mantiene entera y el punto nunca queda colgando (ver partes_html)."""
    if len(t) > 110 or not re.search(r'\s·\s', t):
        return t
    trozos = re.split(r'\s·\s', t)
    return '<span class="ey-sep" aria-hidden="true"> · </span>'.join(f'<span class="ey-p">{x}</span>' for x in trozos)


def fuera_de_scripts(html_, f):
    partes = re.split(r'(<script\b.*?</script>|<style\b.*?</style>)', html_, flags=re.S)
    return ''.join(p if i % 2 else f(p) for i, p in enumerate(partes))


HORARIO_RE = re.compile(r'(?<![\w:])\d{1,2}(?::\d\d)?\s?[–-]\s?\d{1,2}(?::\d\d)?\s?h\b')


def pagina(ruta, titulo, descripcion, cuerpo, schema=(), activo=None, migas=None):
    """ruta '' = portada; 'precios/' → public/precios/index.html."""
    titulo = TITULO_CORTO.get(ruta, titulo)
    descripcion = corta_desc(DESC_PORTADA if ruta == '' else descripcion)
    cuerpo = enlaza_klasifica(cuerpo)
    cuerpo = fuera_de_scripts(cuerpo, lambda t: PARTES_RE.sub(partes_html, re.sub(r'>([^<]+)<', lambda m: '>' + partes_txt(tipografia(m.group(1))) + '<', t)))
    cuerpo = HORARIO_RE.sub(lambda m: m.group(0).replace(' ', '\u00a0').replace('–', '\u2060–\u2060'), cuerpo)
    if ruta != 'pava-media/':  # presi, 19/12/2026: «cuando se habla de productora pava media…»
        cuerpo = enlaza_texto(cuerpo, 'Pava Media', '../' * ruta.count('/') + 'pava-media/', externo=False)
    prof = ruta.count('/')
    b = '../' * prof
    can = URL + '/' + ruta
    menu = ''.join(f'<li><a href="{u}"{FUERA}>{n}</a></li>' if u.startswith('http') else f'<li><a href="{b}{u}"{" aria-current=page" if activo == u else ""}>{n}</a></li>' for n, u in MENU)
    mig = ''
    if migas:
        items = [('Inicio', '')] + migas
        mig = '<nav class="migas" aria-label="Migas">' + ' / '.join(
            f'<a href="{b}{u}">{e(n)}</a>' if i < len(items) - 1 else e(n) for i, (n, u) in enumerate(items)) + '</nav>'
        schema = list(schema) + [{'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': URL + '/' + u} for i, (n, u) in enumerate(items)]}]
    webpage = {'@context': 'https://schema.org', '@type': 'WebPage', '@id': can + '#pagina', 'url': can, 'name': titulo, 'description': descripcion,
               'inLanguage': 'es-ES', 'dateModified': HOY, 'isPartOf': {'@type': 'WebSite', 'name': 'La Liga Pava', 'url': URL + '/'},
               'about': {'@id': URL + '/#liga'}, 'publisher': {'@id': URL + '/#liga'}}
    doc = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<link rel="canonical" href="{can}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<meta property="og:updated_time" content="{HOY}"><meta name="last-modified" content="{HOY}">
<meta property="og:type" content="website"><meta property="og:site_name" content="La Liga Pava"><meta property="og:locale" content="es_ES">
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(descripcion)}"><meta property="og:url" content="{can}">
<meta property="og:image" content="{URL}/{portada_enlace(ruta)}"><meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{e(titulo)}"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0B0B0E">
<link rel="icon" href="{b}assets/logo-halcon-opt.png">
{PRECARGA.replace("{b}", b)}
<style>{FUENTES.replace("{b}", b)}</style>
<link rel="stylesheet" href="{b}web.css?v={VER}">
<script>document.documentElement.className='js'</script>
{ld(ORG)}{ld(webpage)}{''.join(ld(s) for s in schema)}
</head><body>
<header class="top"><div class="wrap">
<a class="marca" href="{b or './'}"><img src="{b}assets/logo-halcon-108.webp" alt="" width="36" height="36">LA LIGA PAVA</a>
<button class="hamb" aria-expanded="false" aria-controls="menu" aria-label="Menú"><span class="h-t">Menú</span><span class="h-x" aria-hidden="true"></span></button>
<ul class="menu" id="menu">{menu}<li class="menu-cta"><a href="{L['contacto']['prereserva']}">Reservar plaza</a><a class="wa" href="{WA}">WhatsApp</a></li></ul>
<a class="btn" href="{L['contacto']['prereserva']}">Quiero jugar</a>
</div></header>
<main>{('<div class="wrap pagina-cab">' + mig + '</div>') if mig else ''}{cuerpo}</main>
<div class="barra wrap"><a class="btn" href="{L['contacto']['prereserva']}">Quiero jugar</a><a class="btn sec" href="{WA}">WhatsApp</a></div>
<footer class="pie" data-nosnippet><div class="wrap cols">
<div><h3>La Liga Pava</h3><p>Liga de fútbol 7 y fútbol 5 amateur en directo, en Castelldefels y Sant Boi de Llobregat desde {L['fundacion']}.</p>
<p><a href="{WA}">WhatsApp {L['contacto']['whatsapp_texto']}</a><br><a href="mailto:{L['contacto']['email']}">{L['contacto']['email']}</a></p></div>
<div><h3>Únete</h3><ul><li><a href="{L['contacto']['prereserva']}">Reservar plaza</a></li><li><a href="{L['contacto']['patrocinio']}">Patrocinar</a></li><li><a href="{L['contacto']['staff']}">Unirme al staff</a></li></ul></div>
<div><h3>Info útil</h3><ul><li><a href="{b}normativa/">Normativa</a></li>{f'<li><a href="{b}liga-futbol-7-barcelona/">Equipos de Barcelona</a></li>' if BCN else ''}{f'<li><a href="{b}{RUTA_ZONA}">Viladecans, El Prat y Cornellà</a></li>' if ZONA else ''}<li><a href="{L['redes']['klasifica']}">Estadísticas en Klasifica</a></li><li><a href="{b}privacidad-cookies/">Privacidad y cookies</a></li></ul></div>
<div><h3>Pava Media</h3><ul><li><a href="{b}pava-media/">Productora audiovisual</a></li><li><a href="{L['pava_media']['instagram']}">Instagram</a></li><li><a href="{L['pava_media']['linkedin']}">LinkedIn</a></li></ul></div>
<div><h3>Síguenos</h3><ul class="pie-redes"><li><a href="{L['redes']['instagram']}">Instagram</a></li><li><a href="{L['redes']['twitch']}">Twitch</a></li><li><a href="{L['redes']['youtube']}">YouTube</a></li><li><a href="{L['redes']['facebook']}">Facebook</a></li><li><a href="{L['redes']['linkedin']}">LinkedIn</a></li>{f'<li><a href="{L["redes"]["tiktok"]}">TikTok</a></li>' if L['redes'].get('tiktok') else ''}<li><a href="{L['redes']['google']}">Google</a></li></ul></div>
</div><div class="wrap pie-base">© {dt.date.today().year} La Liga Pava · {e(L['lema'])} · <time datetime="{HOY}">Actualizado el {HOY_TXT}</time></div></footer>
<script src="{b}web.js?v={VER}" defer></script>
<script>window.va=window.va||function(){{(window.vaq=window.vaq||[]).push(arguments)}};</script><script defer src="/_vercel/insights/script.js"></script>
</body></html>"""
    for viejo, nuevo in ESCUDO_CAMBIO.items():
        doc = doc.replace(viejo, b + nuevo)
    dest = os.path.join(PUB, ruta, 'index.html')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'w', encoding='utf-8').write(doc)
    imgs = []
    for src in re.findall(r'<img[^>]+src="((?:\.\./)*assets/(?:eventos|premios|pava-media|equipos-t4|fotos|sedes/accion)[^"]+\.jpg)"', doc):
        u = URL + '/' + re.sub(r'^(\.\./)+', '', src)
        if u not in imgs:
            imgs.append(u)
    PAGINAS.append((ruta, HOY, imgs[:30]))


def tabs(ident, pestañas):
    """pestañas: [(etiqueta, html)]. Sin JS se ven todos los paneles (hidden lo pone el script)."""
    bt = ''.join(f'<button role="tab" aria-controls="{ident}-{i}" aria-selected="false">{e(n)}</button>' for i, (n, _) in enumerate(pestañas))
    ps = ''.join(f'<div class="panel" role="tabpanel" id="{ident}-{i}">{h}</div>' for i, (_, h) in enumerate(pestañas))
    return f'<div data-tabs><div class="tabs" role="tablist">{bt}</div>{ps}</div>'


def sede_de(x):
    return x.get('sede_texto') or (SEDES[x['sede']]['nombre'] if x.get('sede') else '')


def tarjeta_comp(c, b, link=True):
    ligas = ''.join(f"<li>{e(x['nombre'])} · {e(x['dia'])} {e(x['horario'])}{(' · ' + e(sede_de(x))) if sede_de(x) else ''}</li>" for x in c['ligas'])
    tag = 'a' if link else 'div'
    href = f' href="{b}ligas/{c["id"]}/"' if link else ''
    extra = f'<span class="chip">{e(c["inicio"])}</span>' if c.get('inicio') else ''
    return (f'<{tag} class="tarjeta"{href}><span class="k">{e(c["formato"])}</span><h3>{e(c["nombre"])}</h3>{extra}'
            f'<div class="precio">{c["precio_desde"]} €<small>desde, por split, IVA incluido</small></div>'
            f'<p style="margin:0;color:var(--soft)">{e(c["texto"])}</p><ul>{ligas}</ul></{tag}>')


def escudo(url, t=26):
    return f'<img src="{e(url)}" alt="" loading="lazy" width="{t}" height="{t}">' if url else ''


def partidos_html(ps):
    out = ''
    for p in ps:
        m = f"{p['gl']} - {p['gv']}" if p['estado'] == 'jugado' else 'Aplazado'
        cls = 'partido' if p['estado'] == 'jugado' else 'partido aplazado'
        mvp = f'<span class="pm">{ico("estrella")}MVP · {e(p["mvp"])}</span>' if p.get('mvp') else ''
        out += (f'<div class="{cls}"><span class="l">{enlace_eq(p["local"], e(p["local"]) + escudo(p.get("escudo_l")))}</span><span class="m">{m}</span>'
                f'<span class="v">{enlace_eq(p["visitante"], escudo(p.get("escudo_v")) + e(p["visitante"]))}</span>{mvp}</div>')
    return out


def enlace_eq(nombre, dentro=None):
    """Nombre (o escudo + nombre) enlazado a la ficha del equipo en Klasifica."""
    t = dentro or e(nombre)
    return f'<a class="eq-k" href="{url_eq(nombre)}"{FUERA} title="{e(nombre)} en Klasifica">{t}</a>' if nombre in KL_ID else t


def tabla_html(t, b='../'):
    # Presi, 20/12/2026: «En la clasificación quita los goles … para que no desborde en móvil».
    # Presi, 20/12/2026: «en la clasificacion de cada liga me gustaria saliera a la derecha de los nombres equipo la secuencia de los ultimos 5 partidos».
    forma = {x['nombre']: x.get('forma') for x in EQ['equipos']}
    filas = ''.join(f'<tr><td>{x["pos"]}</td><td class="izq"><span class="eq">{escudo(x.get("escudo"), 22)}{enlace_eq(x["equipo"])}</span></td>'
                    f'<td class="izq td-forma">{forma_html(forma.get(x["equipo"]))}</td><td>{x["pj"]}</td><td>{x["g"]}</td><td>{x["e"]}</td><td>{x["p"]}</td><td><b>{x["pts"]}</b></td></tr>' for x in t)
    return (f'<div><table class="tabla"><thead><tr><th>#</th><th class="izq">Equipo</th><th class="izq">Últimos 5</th><th>PJ</th><th>G</th><th>E</th><th>P</th>'
            f'<th>Pts</th></tr></thead><tbody>{filas}</tbody></table></div>')


TITULO_COMP = {
    'futbol-7': 'Liga de fútbol 7 en Castelldefels y Sant Boi · La Liga Pava',
    'futbol-7-femenino': 'Liga femenina de fútbol 7 cerca de Barcelona · La Liga Pava',
    'futbol-5': 'Liga de fútbol 5 entre semana en Castelldefels · La Liga Pava',
}


def faq_items():
    P0 = L['precios']
    g = L['gala']
    c = {x['id']: x for x in L['competiciones']}
    return [
        ('¿Qué hace diferente a La Liga Pava?', f"Es la única liga de fútbol 7 en directo: todos los partidos se narran en streaming y se emiten varios campos a la vez (multicampo), en La Pava Stadium y en el Constantí Miranda, por Twitch (twitch.tv/laligapava y twitch.tv/laligapava2), con la repetición en YouTube y las estadísticas al momento en Klasifica."),
        ('¿Qué es La Liga Pava?', f"Una liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat que existe desde {L['fundacion']}. Se juega en La Pava Stadium (Castelldefels) y en el Constantí Miranda (Sant Boi de Llobregat), con árbitros federados, estadísticas en Klasifica y todos los partidos narrados en directo. Esta temporada compiten {len(EQ['equipos']) or T['equipos']} equipos."),
        ('¿Cuánto cuesta inscribir a un equipo?', f"{PRECIO_TXT} {L['precio']['iva']}. {L['precio']['plantilla']}"),
        ('¿Cuántos partidos se juegan?', f"Como mínimo, garantizados: {TURNO['manana']['partidos_temporada']} partidos por temporada en fútbol 7 de mañana y en fútbol 5 ({TURNO['manana']['partidos_split']} por split) y {TURNO['tarde']['partidos_temporada']} en fútbol 7 de tarde ({TURNO['tarde']['partidos_split']} por split)."),
        ('¿La equipación está incluida?', L['precio']['equipacion']),
        ('¿Qué es un split y en qué se diferencia de la temporada?', f"La temporada se divide en {P0['splits_por_temporada']} splits, dos mitades de la liga: el primero arranca en septiembre y el segundo en enero. Puedes pagar split a split ({eur(TURNO['manana']['split'])} de mañana y {eur(TURNO['tarde']['split'])} de tarde en fútbol 7, {eur(TURNO['f5']['split'])} en fútbol 5) o la temporada completa de una vez ({eur(TURNO['manana']['temporada'])}, {eur(TURNO['tarde']['temporada'])} y {eur(TURNO['f5']['temporada'])}), que sale {eur(TURNO['manana']['ahorro_temporada'])} más barata. Entre un split y otro se reajusta el nivel de las ligas."),
        ('¿Cuántos jugadores puede tener un equipo?', 'Hasta 16 fichas en fútbol 7 y hasta 12 en fútbol 5, con 3 fichajes incluidos durante la temporada. El precio es el mismo tengas los jugadores que tengas.'),
        ('¿Cuándo se juega?', f"{L['temporada']} El fútbol 7 se juega los domingos de 12 a 16 h (mañana) y de 16 a 21 h (tarde), y desde septiembre de 2027 también los sábados: cada liga juega siempre el mismo día. Hay dos niveles: Superliga (alto, en La Pava Stadium) y Liga Oro (intermedio, en el Constantí Miranda). El fútbol 5 se juega martes y miércoles de 19 a 23 h en La Pava Stadium. La segunda parte de la {L['temporada_actual']['nombre']} arranca el {L['temporada_actual']['vuelta_texto']}."),
        # Presi, 19/12/2026: «no se anulan partidos, el calendario es anual desde que empieza la liga con las preferencias horarias
        # que se detallan al inicio, se juegan 3 domingos al mes y se descansa 1, evitando festivos locales o fechas comprometidas /
        # solo se anulan por causas mayores como efectos meteorologicos y se recuperaria en jornada de descanso».
        # Presi, 19/12/2026: «AQUI SERIA 3 DOMINGOS AL MES O 3 SABADOS AL MES, IGUAL QUE ENTRE SEMANA DEPENDE EL DIA DE JORNADA».
        ('¿Se anulan o aplazan partidos?', 'No. El calendario es anual y se hace al empezar la liga con las preferencias horarias de cada equipo: se juegan 3 jornadas al mes y se descansa 1 (3 sábados o 3 domingos, según tu liga; en fútbol 5, 3 martes o 3 miércoles), evitando festivos locales y fechas comprometidas. Un partido solo se suspende por causa mayor, como el mal tiempo, y entonces se recupera en una jornada de descanso.'),
        ('¿Dónde se juega?', 'En La Pava Stadium (Castelldefels, 1 campo) y en el Estadi Municipal Constantí Miranda (Sant Boi de Llobregat, 2 campos), los dos de césped artificial. El fútbol 5 se juega en La Pava Stadium.'),
        ('¿Qué incluye el fútbol 5?', 'Lo mismo que el fútbol 7 (árbitros, narración, fotos, estadísticas, pack de bienvenida, material, agua, sorteos y premios) salvo la F7 World Cup, que es solo para fútbol 7. Hasta 12 fichas por equipo.'),
        ('¿Dónde hay una liga de fútbol 7 en el Baix Llobregat o cerca de Barcelona?', "La Liga Pava se juega en La Pava Stadium (Castelldefels) y en el Constantí Miranda (Sant Boi de Llobregat), en el Baix Llobregat, al lado de Barcelona: juegan equipos de Castelldefels, Gavà, Viladecans, Sant Boi, El Prat, Cornellà, Hospitalet y Barcelona. Es fútbol 7 amateur con árbitros federados y todos los partidos narrados en directo."),
        ('¿Hay liga de fútbol 5 o de fútbol sala?', f"Hay liga de fútbol 5 (5 por equipo) en La Pava Stadium (Castelldefels), martes o miércoles de 19 a 23 h, {c['futbol-5']['inicio'].lower()}. Partidos de 2 × 25 min, hasta 12 fichas y {eur(TURNO['f5']['split'])} por split. No es fútbol sala de pabellón: se juega en campo de césped artificial, con árbitros, estadísticas y narración en directo como en el fútbol 7."),
        ('¿Hay liga femenina?', f"Sí: el Fútbol 7 Femenino se juega en un campo propio del Constantí Miranda los sábados y los domingos, de 12 a 16 h y de 16 a 21 h, de {c['futbol-7-femenino']['inicio'].lower()}. Cada día hay {c['futbol-7-femenino']['ligas'][0]['plazas']} plazas de mañana y {c['futbol-7-femenino']['ligas'][1]['plazas']} de tarde."),
        # Preguntas nuevas (presi, 20/12/2026: «optimiza de nuevo seo … priorizando en buscadores de IA»), con datos del 20/12/2026.
        ('¿Qué nivel tiene cada liga?', 'El fútbol 7 tiene dos niveles. La Superliga es el nivel alto y competitivo, en La Pava Stadium (Castelldefels). La Liga Oro es el nivel intermedio, en el Constantí Miranda (Sant Boi de Llobregat). Entre un split y otro se reajusta el nivel para que cada equipo juegue contra rivales como el suyo.'),
        ('¿Qué ligas hay ahora mismo?', 'En la Temporada 5 (2026/27) se juegan la Superliga Domingo Mañana, la Superliga Domingo Tarde y la Liga Oro Domingo Tarde, y en enero de 2027 abre la Liga Oro Domingo Mañana. Desde septiembre de 2027 se suman las ligas de sábado (Superliga y Liga Oro, mañana y tarde), el Fútbol 7 Femenino (sábado o domingo) y el fútbol 5 (martes o miércoles).'),
        ('¿Hay plazas libres para enero de 2027?', f"Sí, en el Constantí Miranda (Sant Boi): la nueva Liga Oro Domingo Mañana, de 12 a 16 h, con precio exclusivo de apertura de {eur(L['precios']['abiertas']['plazas'][0]['precio'])} ({L['precios']['abiertas']['plazas'][0]['estado'].lower().replace(' (', ', ').rstrip(')')}), y la última plaza de la Liga Oro Domingo Tarde, de 16 a 21 h, por {eur(L['precios']['abiertas']['plazas'][1]['precio'])}. La Pava Stadium está completo los domingos. La liga vuelve el 10 de enero de 2027."),
        ('¿Qué reglas tiene el fútbol 7 de La Liga Pava?', 'Es fútbol 7 amateur: no hay fuera de juego, la cesión al portero se penaliza y se juegan 2 partes de 25 minutos a tiempo corrido, sin parar el reloj en los fueras. Hacen falta mínimo 5 jugadores para empezar. El fútbol 5 usa las mismas reglas, adaptadas. El reglamento completo está en la página de normativa.'),
        ('¿Me puede ver un ojeador de la Selección Catalana?', 'Sí. Un ojeador de la Selección Catalana de Fútbol 7 sigue el fútbol 7 masculino y el femenino de La Liga Pava: los mejores jugadores y jugadoras pueden ser convocados para el Mundial de fútbol 7 (F7 World Cup de Barcelona, del 27 al 29 de agosto).'),
        ('¿Qué gana el campeón de la Superliga?', f'La inscripción de su equipo en el Nacional de fútbol 7 de Toledo, del 18 al 20 de junio de 2027, valorada en {valor_txt("Campeón de la Superliga")}. El viaje y la estancia van aparte. Como hay dos Superligas (mañana y tarde), sus campeones se juegan la plaza en un playoff: quien lo pierde es el subcampeón y gana un 50 % de descuento en el primer split de la próxima temporada. Si el ganador no puede ir, la plaza pasa al subcampeón o a los segundos clasificados. El campeón se lleva también una bandera personalizada con su equipo.'),
        ('¿Qué es Pava Media?', 'La productora audiovisual de La Liga Pava: retransmisiones en directo con narración, streaming multicampo, fotografía y vídeo deportivo. Además de la liga, ha producido el Partido de las Estrellas en Can Vinader (2025 y 2026), la F7 International Cup, la CIKUP (Castelldefels International Kup), el FIBA U13-U14, The Golden Boxing Fighters y el Torneig Torro Torro de la EPA.'),
        ('¿Puedo apuntarme solo, sin equipo?', 'Escríbenos por WhatsApp y te contamos qué equipos buscan jugadores en tu horario.'),
        ('¿Se pueden ver los partidos?', 'Sí. Todos los partidos se narran en directo en Twitch (twitch.tv/laligapava y twitch.tv/laligapava2) y quedan guardados en YouTube. Cada jornada tiene su álbum de fotos en Facebook y sus estadísticas en Klasifica.'),
        ('¿Cómo se reserva una plaza?', f"Con el formulario de pre-reserva: no se paga nada al rellenarlo y te escribimos por WhatsApp para confirmarla. También puedes escribir al {L['contacto']['whatsapp_texto']}."),
        ('¿Qué es la Gala Pava?', f"La gala de fin de temporada: el {g['fecha_texto']} a las {g['hora']} h en el {g['lugar']} ({g['ciudad']}). Se entregan todos los premios de la temporada, valorados en más de {eur_txt(valor_premios()[1])}. El precio de la entrada está por definir."),
    ]


# Presi, 24/12/2026: «me gustaria que el diseño de todas las preguntas frecuentes fueran como la normativa, que se vea bonito y con
# separadores si precisas indexados por *». Tarjeta con icono, línea de resumen y respuesta en puntos, una idea por punto.
FAQ_FICHA = {  # pregunta → (icono, resumen)
    '¿Qué hace diferente a La Liga Pava?': ('mic', 'Todos los partidos, narrados en directo.'),
    '¿Qué es La Liga Pava?': ('balon', 'Fútbol 7 y fútbol 5 amateur del Baix Llobregat.'),
    '¿Cuánto cuesta inscribir a un equipo?': ('ticket', 'Precio por equipo, no por jugador.'),
    '¿Cuántos partidos se juegan?': ('calendario', 'El mínimo garantizado de cada liga.'),
    '¿La equipación está incluida?': ('camiseta', 'Proveedor oficial con descuento.'),
    '¿Qué es un split y en qué se diferencia de la temporada?': ('calendario', 'Las dos mitades de la liga y cómo se pagan.'),
    '¿Cuántos jugadores puede tener un equipo?': ('camiseta', 'Fichas y fichajes.'),
    '¿Cuándo se juega?': ('calendario', 'Días, horas y meses.'),
    '¿Se anulan o aplazan partidos?': ('gota', 'Solo por causa mayor.'),
    '¿Dónde se juega?': ('pin', 'Castelldefels y Sant Boi.'),
    '¿Qué incluye el fútbol 5?': ('regalo', 'Casi todo lo del fútbol 7.'),
    '¿Dónde hay una liga de fútbol 7 en el Baix Llobregat o cerca de Barcelona?': ('pin', 'Las sedes y de dónde vienen los equipos.'),
    '¿Hay liga de fútbol 5 o de fútbol sala?': ('balon', 'Entre semana, al aire libre.'),
    '¿Hay liga femenina?': ('estrella', 'Con campo propio en Sant Boi.'),
    '¿Qué nivel tiene cada liga?': ('grafica', 'Superliga y Liga Oro.'),
    '¿Qué ligas hay ahora mismo?': ('trofeo', 'Las de esta temporada y las que vienen.'),
    '¿Hay plazas libres para enero de 2027?': ('ticket', 'Las que quedan y su precio.'),
    '¿Qué reglas tiene el fútbol 7 de La Liga Pava?': ('silbato', 'Lo básico antes de jugar.'),
    '¿Me puede ver un ojeador de la Selección Catalana?': ('mundo', 'El camino al Mundial de fútbol 7.'),
    '¿Qué gana el campeón de la Superliga?': ('trofeo', 'Una plaza en el Nacional F7.'),
    '¿Qué es Pava Media?': ('camara', 'La productora de la liga.'),
    '¿Puedo apuntarme solo, sin equipo?': ('escudo', 'Te ayudamos a encontrar equipo.'),
    '¿Se pueden ver los partidos?': ('play', 'En Twitch, YouTube y Facebook.'),
    '¿Cómo se reserva una plaza?': ('check', 'Sin pagar nada al rellenar el formulario.'),
    '¿Qué es la Gala Pava?': ('trofeo', 'Fecha, lugar y premios.')}


def faq_puntos(a):
    """Respuesta en puntos: uno por frase. «Sí.» y «No.» van en negrita delante del primer punto."""
    m = re.match(r'(Sí|No)[.,:] (.+)', a, re.S)
    ini, resto = (f'<b>{m[1]}.</b> ', m[2][0].upper() + m[2][1:]) if m else ('', a)
    fr = [x.strip() for x in re.split(r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])', resto) if x.strip()]
    return '<ul>' + ''.join(f'<li>{ini if i == 0 else ""}{e(x)}</li>' for i, x in enumerate(fr)) + '</ul>'


def faq_tarjeta(q, a, attr='', enlace=False):
    ic, res = FAQ_FICHA.get(q, ('check', ''))
    n = re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', q.lower()).encode('ascii', 'ignore').decode()).strip('-')
    return (f'<details class="norma reveal{" faq-it" if attr else ""}" id="{n}"{attr}><summary>{ico(ic)}<span><b>{e(q)}</b>' + (f'<small>{e(res)}</small>' if res else '') + '</span></summary>'
            + faq_puntos(a) + (f'<a class="norma-link" href="#{n}">Enlace a esta pregunta</a>' if enlace else '') + '</details>')


def faq_html(items):
    return '<div class="normas">' + ''.join(faq_tarjeta(q, a) for q, a in items) + '</div>'


def faq_schema(items):
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in items]}


def valor_premios():
    """Valor en € de los premios con valor: descuentos sobre la próxima temporada de cada liga actual + Mundial y equipación
    (presi, 19/12/2026: «pon el mundial valorado en 1500€ y la equipación en 500€, sumando el total … premios valorados en xxx»)."""
    # Los descuentos se aplican solo al importe del primer split, aunque se pague la temporada completa (presi, 21/12/2026).
    temp = lambda liga: TURNO['manana' if 'Mañana' in liga else 'tarde']['split']
    ligas = list(T['clasificaciones'])
    santboi = [x for x in ligas if not x.startswith('Superliga')]
    v = {'Campeón de invierno': [round(temp(x) * .10) for x in ligas],  # todas las ligas (presi, 21/12/2026)
         'Subcampeón de la Superliga': [round(temp(x) * .50) for x in ligas if x.startswith('Superliga')],  # solo hay uno: lo decide el playoff (presi, 29/12/2026)
         'Campeón de la Liga Oro': [round(temp(x) * .10) for x in santboi]}  # 10 % + ascenso (presi, 21/12/2026)
    v.update({k: [n] for k, n in L['gala']['valores'].items()})
    v.update({k: [m['uds'] * m['precio']] for k, m in L['gala'].get('material', {}).items()})
    total = sum(min(x) if k.startswith('Subcampeón') else sum(x) for k, x in v.items()) + L['gala'].get('valor_no_listado', 0)  # se suma sin nombrarlo (presi, 20/12/2026)
    return v, total // 1000 * 1000  # «más de» + miles redondos (presi, 29/12/2026: «premios valorados en más de 10.000€ (sin los 400€)»)


def eur_txt(n):
    return f'{n:,}'.replace(',', '.') + ' €'


def valor_txt(premio):
    """Valor publicado de un premio; «más de» en los que lo piden (presi, 29/12/2026: Mundial «valorado más de 2500»)."""
    return ('más de ' if premio in L['gala'].get('valores_mas_de', []) else '') + eur_txt(L['gala']['valores'][premio])


def gala_schema():
    g = L['gala']
    return {'@context': 'https://schema.org', '@type': 'Event', 'name': 'Gala Pava · fin de la Temporada 5', 'image': [URL + '/assets/og-gala-pava-logo.jpg'], 'startDate': f"{g['fecha']}T{g['hora']}:00+02:00",
            'eventStatus': 'https://schema.org/EventScheduled', 'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
            'location': {'@type': 'Place', 'name': g['lugar'], 'address': {'@type': 'PostalAddress', 'addressLocality': g['ciudad'], 'addressCountry': 'ES'}},
            'organizer': {'@id': URL + '/#liga'}, 'description': 'Gala de fin de temporada de La Liga Pava con la entrega de todos los premios: ' + ', '.join(g['premios']) + '.',
            }


# ======================= PIEZAS DEL DISEÑO (rediseño 19/12/2026) =======================
# Presi: «Me gustaría que fuera más interactiva y con menos letra, si hace falta meterla en el HTML como descripciones para indexar,
# mantenlo … ten en cuenta tiki taka para imitar estructura visual». Poca letra a la vista; las respuestas largas viven en las
# preguntas desplegables (FAQPage), en los datos estructurados y en llms.txt.
ICON = {
    'video': '<path d="M8 5.5v13l11-6.5z" fill="currentColor"/>',
    'carrusel': '<rect x="8" y="3" width="13" height="13" rx="2.5"/><path d="M16 20.5H6A2.5 2.5 0 0 1 3.5 18V8"/>',
    'expandir': '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    'silbato': '<circle cx="8" cy="14" r="5"/><path d="M11.5 10.5H21V14h-6"/><path d="M5 5l2 2"/>',
    'mic': '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
    'camara': '<rect x="3" y="7" width="18" height="13" rx="2"/><circle cx="12" cy="13.5" r="3.5"/><path d="M8 7l1.5-3h5L16 7"/>',
    'grafica': '<path d="M4 20V11M10 20V5M16 20v-6M2 20h20"/>',
    'regalo': '<rect x="3" y="8" width="18" height="4" rx="1"/><path d="M5 12v9h14v-9M12 8v13M12 8C10 4 6 4 6 6.5S12 8 12 8zm0 0c2-4 6-4 6-1.5S12 8 12 8z"/>',
    'balon': '<circle cx="12" cy="12" r="9"/><path d="M12 7.5l4 2.9-1.5 4.6h-5L8 10.4z"/><path d="M12 3v4.5M16 10.4l4.3-1.4M14.5 15l2.6 3.6M9.5 15l-2.6 3.6M8 10.4L3.7 9"/>',
    'gota': '<path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/>',
    'trofeo': '<path d="M8 4h8v5a4 4 0 0 1-8 0zM8 6H4a3 3 0 0 0 4 4M16 6h4a3 3 0 0 1-4 4M12 13v4M8 21h8M9 17h6"/>',
    'bandera': '<path d="M5 21V4M5 4h13l-3 4 3 4H5"/>',
    'canillera': '<path d="M7 3h10l1 8c0 5-2.5 8.5-6 10-3.5-1.5-6-5-6-10z"/><path d="M10 7v8M14 7v8"/>',
    'ticket': '<path d="M3 7h18v3a2 2 0 0 0 0 4v3H3v-3a2 2 0 0 0 0-4z"/><path d="M14 7v10" stroke-dasharray="2 2"/>',
    'escudo': '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M12 9v6M9 12h6"/>',
    'mundo': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    'multicampo': '<rect x="2" y="4" width="9" height="7" rx="1"/><rect x="13" y="4" width="9" height="7" rx="1"/><rect x="7.5" y="13" width="9" height="7" rx="1"/><path d="M6.5 4v7M17.5 4v7M12 13v7"/>',
    'estrella': '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
    'camiseta': '<path d="M8 3l-5 3 2 5 3-1v11h8V10l3 1 2-5-5-3a4 4 0 0 1-8 0z"/>',
    'play': '<circle cx="12" cy="12" r="9"/><path d="M10 8.5v7l6-3.5z"/>',
    'periodico': '<path d="M4 5h13v14a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2z"/><path d="M17 9h3v10a2 2 0 0 1-2 2"/><path d="M7 9h7M7 12.5h7M7 16h4"/>',
    'calendario': '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4M8 14h2M14 14h2M8 17.5h2"/>',
    'copa': '<path d="M7 4h10v4a5 5 0 0 1-10 0z"/><path d="M12 13v4M8 21h8M9.5 17h5"/><path d="M12 6.5l.8 1.6 1.7.2-1.2 1.2.3 1.7-1.6-.8-1.6.8.3-1.7-1.2-1.2 1.7-.2z"/>',
    'pin': '<path d="M12 21s7-6.2 7-12a7 7 0 0 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="9" r="2.6"/>',
}
ICONO_INCLUYE = {'Árbitros federados': 'silbato', 'Narración en directo': 'mic', 'Streaming multicampo': 'multicampo', 'Fotografía profesional': 'camara', 'Estadísticas en vivo': 'grafica',
                 'Pack de bienvenida': 'regalo', 'Material deportivo': 'balon', 'Hidratación': 'gota', 'Premios exclusivos': 'trofeo',
                 'Sorteos': 'ticket', 'Seguro médico': 'escudo', 'F7 World Cup': 'mundo'}


def ico(n, cls='ic'):
    return (f'<svg class="{cls}" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{ICON[n]}</svg>')


ICO_INCLUYE = {'Parking incluido': 'pin', 'Detalle de bienvenida': 'regalo', 'Agua': 'gota', 'Photocall': 'camara', 'Filmmaker': 'play',
               'Vestuarios con duchas': 'camiseta', 'Parking de fácil acceso': 'pin', 'Restauración': 'copa', 'Parking propio gratuito': 'pin', 'Bar en todas las jornadas': 'copa'}


def nuevo(t):
    """Distintivo «Nuevo» (presi, 20/12/2026): premios que no son de campeón/subcampeón y el ojeador de la Selección Catalana."""
    return ' <em class="nuevo">Nuevo</em>' if t in L.get('nuevos', []) else ''


def iconos(items):
    """items: [(icono, título, línea)] o con un 4.º valor, el enlace de toda la caja (presi, 21/12/2026: «haria que el box vaya entero a su enlace»)."""
    items = [tuple(x) + (None,) * (4 - len(x)) for x in items]
    fila = all(not x[2] for x in items)  # solo títulos (premios): icono y nombre en una fila
    n = len(items)
    par = f' par" style="--c:{n // 2 if n >= 6 else n}' if n % 2 == 0 and 4 <= n <= 10 else ''
    return f'<div class="iconos{" fila" if fila else ""}{par}">' + ''.join(
        (f'<a class="icono reveal enlace" href="{u}" rel="noopener">' if u else '<div class="icono reveal">') + f'{nuevo(t).replace("class=\"nuevo\"", "class=\"nuevo esq\"")}{ico(i)}<b>{e(t)}</b>' + (f'<span>{e(s) if not u else e(s)}</span>' if s else '') + ('</a>' if u else '</div>') for i, t, s, u in items) + '</div>'


def incluye(world_cup=True, comp=None):
    """Cuatro bloques (competición, producción, en el campo, premios) con icono, nombre y una línea. Con `comp`, las líneas de
    partidos y plantilla son las de esa competición (presi, 21/12/2026: «dentro de futbol 5 … mete directamente las de fut5»)."""
    propio = {}
    if comp == 'futbol-5':
        propio = {'Partidos garantizados': f"Mínimo {TURNO['f5']['partidos_temporada']} por temporada.",
                  'Plantilla amplia': f"Hasta {TURNO['f5']['fichas']} fichas, con 3 fichajes."}
    elif comp:
        propio = {'Partidos garantizados': f"Mínimo {TURNO['manana']['partidos_temporada']} por temporada de mañana y {TURNO['tarde']['partidos_temporada']} de tarde.",
                  'Plantilla amplia': f"Hasta {TURNO['manana']['fichas']} fichas, con 3 fichajes."}
    if comp in ('futbol-5', 'futbol-7-femenino'):  # el Nacional es solo del campeón de la Superliga (presi, 29/12/2026)
        propio['Gala Pava'] = 'Medallas, trofeos y 10 % de descuento para el campeón de invierno.'
    out = ''
    for g in L['incluye_grupos']:
        lis = ''.join(f'<li>{ico(i)}<div><b>{e(t)}{nuevo(t)}</b><span>{e(propio.get(t, x))}</span></div></li>' for i, t, x in g['items'] if world_cup or (t != 'F7 World Cup' and not t.startswith('Ojeador')))
        out += f'<div class="grupo reveal"><span class="k">{e(g["titulo"])}</span><ul>{lis}</ul></div>'
    return f'<div class="incluye">{out}</div>'


# ---------- Partidos garantizados (presi, 19/12/2026, ver datos/liga.json precios._cita_partidos) ----------
TURNO = {t['id']: t for t in L['precios']['turnos']}
# Split suelto +100 € y temporada en un único pago 200 € más barata (presi, 19/12/2026, liga.json precios._cita_split_suelto)
_m, _t, _f = TURNO['manana'], TURNO['tarde'], TURNO['f5']
PRECIO_TXT = (f"Fútbol 7 (masculino o femenino): temporada completa en un único pago {eur(_m['temporada'])} de mañana (12–16 h) y {eur(_t['temporada'])} de tarde (16–21 h), "
              f"o por split, {eur(_m['split'])} y {eur(_t['split'])}. Fútbol 5: {eur(_f['temporada'])} la temporada en un pago o {eur(_f['split'])} por split. "
              f"Pagando la temporada de una vez se ahorran {eur(_m['ahorro_temporada'])}.")


def garantizados(c):
    """Línea de partidos garantizados de una competición."""
    if c['id'] == 'futbol-5':
        return f"Mín. {TURNO['f5']['partidos_temporada']} partidos por temporada"
    return f"Mín. {TURNO['manana']['partidos_temporada']}–{TURNO['tarde']['partidos_temporada']} partidos por temporada"


# ---------- Mapa de sedes (MapLibre + estilo oscuro de CARTO, gratis; se carga solo al llegar al mapa) ----------
def mapa_sedes(b, ids=None, foco=None):
    """Mapa oscuro con tinte naranja (presi, 19/12/2026: «este es el mapa que usan los de tiki taka, nosotros podriamos jugar
    con un negro difuminado con dark orange que es nuestra esencia de fondo de pagina»). MapLibre + CARTO dark matter, pines con nombre,
    zoom y pantalla completa; la lista de la derecha centra cada sede. Sin JS queda la lista con «Cómo llegar»."""
    ss = [s for s in L['sedes'] if s.get('lat') and (ids is None or s['id'] in ids)]
    if not ss:
        return ''
    datos = json.dumps([{'n': s['nombre'], 'c': s['ciudad'], 'la': s['lat'], 'ln': s['lng'], 'u': f'{b}sedes/{s["id"]}/', 'f': s['id'] == foco, 'id': s['id']} for s in ss],
                       ensure_ascii=False)
    botones = ''.join(f'<div class="sede-b s-{s["id"]}"><button type="button" data-i="{i}"{" aria-pressed=true" if (s["id"] == foco or (foco is None and i == 0)) else ""}>{ico("pin")}<span><b>{e(s["nombre"])}</b>'
                      f'<small>{e(s["ciudad"])} · {s["campos"]} {"campo" if s["campos"] == 1 else "campos"}</small></span></button>'
                      f'<span class="sede-acc"><a href="{s["mapa"]}" rel="noopener">Cómo llegar</a><a href="{b}sedes/{s["id"]}/">Ver la sede</a></span></div>' for i, s in enumerate(ss))
    return (f'<div class="mapa-caja"><div class="mapa" data-mapa="{e(datos)}" role="region" aria-label="Mapa de las sedes de La Liga Pava">'
            f'</div>'
            f'<div class="mapa-lista">{botones}</div></div>')


def mapa_punto(nombre, sub, la, ln, como_llegar, aria):
    """El mismo mapa oscuro con un solo punto (la gala)."""
    datos = json.dumps([{'n': nombre, 'c': sub, 'la': la, 'ln': ln, 'u': como_llegar, 'f': True}], ensure_ascii=False)
    return (f'<div class="mapa-caja uno"><div class="mapa" data-mapa="{e(datos)}" role="region" aria-label="{e(aria)}"></div>'
            f'<div class="mapa-lista"><div class="sede-b"><button type="button" data-i="0" aria-pressed=true>{ico("pin")}<span><b>{e(nombre)}</b><small>{e(sub)}</small></span></button>'
            f'<span class="sede-acc"><a href="{como_llegar}" rel="noopener">Cómo llegar</a></span></div></div></div>')


# ---------- 7 ideal en el campo y carreras a los premios de la gala ----------
FILAS = [('forward', 'Delantero'), ('midfielder', 'Medios'), ('defender', 'Defensas'), ('goalkeeper', 'Portero')]


def ideal_html(ide, titulo, nota_txt='Nota Pava'):
    if not ide or not ide.get('jugadores'):
        return ''
    por = {k: [] for k, _ in FILAS}
    for x in ide['jugadores']:
        por.get(x.get('pos') or 'midfielder', por['midfielder']).append(x)
    filas = ''
    for k, _ in FILAS:
        filas += '<div class="linea">' + ''.join(
            f'<div class="jug{" estrella" if x.get("mvp") else ""}"><em>{str(x["nota"]).replace(".", ",") if x.get("nota") is not None else ""}</em><b>{e(x["nombre"])}</b><small>{e(x["equipo"])}</small></div>'
            for x in por[k]) + '</div>'
    return (f'<div class="ideal"><div class="ideal-cab"><span class="k">{e(titulo)}</span><span class="nota" style="margin:0">{e(ide.get("formacion") or "1-3-2-1")} · {e(nota_txt)}</span></div>'
            f'<div class="campo">{filas}</div></div>')


def ranking(titulo, filas, unidad, icono):
    if not filas:
        return ''
    # Una fila puede llevar un 4.º valor: enlace del subtítulo (presi, 20/12/2026: «donde pone jornada que redirija a jornada»).
    sub = lambda c, h: (f'<small><a class="rank-j" href="{h}">{e(c)}</a></small>' if h else f'<small>{e(c)}</small>') if c else ''
    lis = ''.join(f'<li><span class="pos">{i + 1}</span><span class="q"><b>{e(f[0])}</b>' + sub(f[1], f[3] if len(f) > 3 else '') + f'</span><em>{f[2]}</em></li>'
                  for i, f in enumerate(filas))
    return f'<div class="rank reveal"><div class="rank-cab">{ico(icono)}<span class="k">{e(titulo)}</span><small>{e(unidad)}</small></div><ol>{lis}</ol></div>'


def estado_jornada(n):
    """Presi, 21/12/2026: «que en algun lado añada la jornada que es y cuantas faltan porque claro, no se sabe si está finalizado o no».
    Jornadas de liga = ida y vuelta entre los equipos de la liga, 2 × (equipos − 1). Presi, 21/12/2026: «las ligas de mañanas al
    ser 8 equipos, son de 14 jornadas, de tarde son 18» (8 → 14, 10 → 18). La copa no cuenta."""
    cl = T['clasificaciones'].get(n, [])
    if not cl:
        return ''
    total = 2 * (len(cl) - 1)
    hecha = max((x.get('pj') or 0 for x in cl), default=0)
    falta = max(total - hecha, 0)
    pct = round(100 * hecha / total) if total else 0
    if hecha >= total:
        txt = 'Liga terminada: estos son los ganadores.'
    elif HOY < L['temporada_actual']['vuelta']:
        txt = f"1.er split terminado · el 2.º empieza el {L['temporada_actual']['vuelta_texto']}"
    else:
        txt = 'En juego · los rankings cambian cada jornada'
    return (f'<div class="car-estado"><div class="ce-num"><b>Jornada {hecha}</b> de {total}<span>Faltan {falta}</span></div>'
            f'<div class="ce-barra" role="progressbar" aria-valuemin="0" aria-valuemax="{total}" aria-valuenow="{hecha}" aria-label="Jornadas jugadas"><i style="width:{pct}%"></i></div>'
            f'<small>{e(txt)}</small></div>')


def carrera(b, completo=True):
    """Cómo van los premios de la gala que se deciden por los números (presi, 19/12/2026: «Me gusta que se actualice todo el
    tema de cómo van de ranking cada premio que sea nominal y no dependa de una votación»): campeón (clasificación),
    pichichi, MVP, zamora, fair play y 7 ideal, por liga. Los votados (Balón de Oro, Puskas, entrenador…) no tienen ranking."""
    pr = T.get('premios') or {}
    if not pr.get('ligas'):
        return ''
    n_top = 5 if completo else 3
    pest = []
    for n, v in pr['ligas'].items():
        h = estado_jornada(n) + '<div class="ranks">'
        inv = (pr.get('invierno') or {}).get(n)
        if inv and completo:  # portada: sin campeón de invierno, así caben 3 en línea (presi, 21/12/2026)
            url_j = f"{b}jornadas/t{J[-1]['temporada']}-jornada-{inv['jornada']}/" if J else ''
            h += ranking('Campeón de invierno', [(inv['equipo'], f"Tras la jornada {inv['jornada']}" if inv['cerrado'] else f"Líder provisional · jornada {inv['jornada']}", inv['pts'], url_j)], 'puntos', 'trofeo')
        if completo:
            h += ranking('Campeón de liga', [(x['equipo'], f"{x['pj']} partidos", x['pts']) for x in T['clasificaciones'].get(n, [])[:3]], 'puntos', 'trofeo')
        h += ranking('Pichichi', [(x['jugador'], x['equipo'], x['n']) for x in v['pichichi'][:n_top]], 'goles', 'balon')
        h += ranking('MVP', [(x['jugador'], x['equipo'], x['n']) for x in v['mvp'][:n_top]], 'veces MVP', 'estrella')
        h += ranking('Zamora', [(x['equipo'], f"{x['pj']} partidos", x['n']) for x in v['zamora']], 'goles encajados', 'escudo')
        if completo:
            h += ranking('Fair Play', [(x['equipo'], '', x['n']) for x in (pr.get('fairplay') or {}).get(n, [])], 'puntos: amarilla 1, azul 3, roja 5', 'check')
        h += '</div>'
        if completo:
            h += ideal_html(v.get('ideal'), '7 ideal de la temporada', 'nota de Klasifica')
        pest.append((n, h))
    out = tabs('car' + ('c' if completo else 'p'), pest)
    if completo:
        out += '<p class="nota">Solo los premios que deciden los números, por liga. El Balón de Oro se vota en la gala entre los nominados de la pestaña Balón de Oro; el resto de votados (Gol Puskas, mejor entrenador, afición…) se conocen allí.</p>'
    return out


PUESTO_ICO = {'Porteros': 'escudo', 'Defensas': 'check', 'Medios': 'estrella', 'Delanteros': 'balon'}


# Aviso visible: presi, 28/12/2026: «meteria un aviso que hasta que no acabe la liga no se podrá saber los nominados definitivos».
def balon_html():
    """Nominados provisionales al Balón de Oro, repartidos por puestos (cálculo en sincronizar.balon_oro). Presi, 19/12/2026:
    «deberia repartirse no solo en goleadores sino tambien porteros o cualquier posicion del campo y lo pondria aparte en el
    apartado de jornadas»."""
    # Presi, 20/12/2026: «pondria solo en balon de oro los nominados de momento hasta la ultima jornada y en todos los 20 que van
    # como en cola, pero no meteria toda la lista … o pondria un buscador para que se vean posicion donde estan».
    g = (T.get('premios') or {}).get('balon_oro') or []
    todos = (T.get('premios') or {}).get('balon_oro_todos') or []
    if not todos:
        return ''
    PUESTO = {'goalkeeper': 'Portero', 'defender': 'Defensa', 'midfielder': 'Medio', 'forward': 'Delantero'}
    nominados = {(x['jugador'], x['equipo']) for p in g for x in p['jugadores']}
    coma = lambda v: f"{v:.2f}".replace('.', ',')
    # Presi, 20/12/2026: «haría un apartado de nominados exclusiva y luego por posición, quitaría el todos y dejaría el buscador».
    filtro = ('<div class="tabs filtro bo-filtro" role="group" aria-label="Ver nominados o por puesto"><button type="button" aria-pressed="true" data-bo="nom">Nominados</button>'
              + ''.join(f'<button type="button" aria-pressed="false" data-bo="{k}">{v}s</button>' for k, v in PUESTO.items()) + '</div>')
    busca = '<label class="bo-busca"><span class="sr">Buscar jugador</span><input type="search" placeholder="Busca tu nombre o tu equipo…" data-bo-q autocomplete="off"></label>'
    rk, filas = {}, ''
    for x in todos:
        rk[x['pos']] = rk.get(x['pos'], 0) + 1
        nom = (x['jugador'], x['equipo']) in nominados
        filas += (f'<li data-pos="{x["pos"]}" data-rk="{rk[x["pos"]]}" data-nom="{1 if nom else 0}" data-q="{e((x["jugador"] + " " + x["equipo"]).lower())}" hidden>'
                  f'<span class="pos">{rk[x["pos"]]}</span><span class="q"><b>{e(x["jugador"])}{" <em class=\"chip oro\">Nominado</em>" if nom else ""}</b>'
                  f'<small>{e(x["equipo"])} · {e(x["liga"])}</small><span class="bo-datos"><span class="bo-pm">{PUESTO.get(x["pos"], "").lower()}s · </span>{x["mvp"]} MVP · {x["ideal"]}× 7 ideal · nota {coma(x["nota"])}</span></span>'
                  f'<strong>{coma(x["indice"])}</strong></li>')
    return (f'<div class="bo-lista" data-balon><div class="bo-barra">{filtro}{busca}</div><p class="bo-aviso"><b>Nominados provisionales.</b> Cambian cada jornada: los definitivos se sabrán cuando acabe la liga.</p><ol class="bo-ol">{filas}</ol><p class="bo-vacio" hidden>No hay ningún jugador con ese nombre entre los que cumplen el 60 % de asistencia.</p></div>'
            '<p class="nota">Nominados: 1 portero, 3 defensas, 3 medios y 3 delanteros con mejor índice. En cada puesto se ven los 10 primeros; '
            'con el buscador encuentras tu posición. Índice = nota media de la temporada (con porterías a cero y ausencias) + 0,5 por cada MVP + 0,25 por cada 7 ideal: ganar MVP suma, pero no asegura la nominación. '
            'Solo entra quien ha jugado al menos el 60 % de los partidos de su equipo; si hay empate, gana quien tiene menos tarjetas. Datos de Klasifica. El ganador se vota en la gala.</p>')


MES_LARGO = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']


def mvp_html(b):
    """Histórico de MVP del mes y del split, con foto. Presi, 31/12/2026: «que cuando acabe el mes salga el MVP del mes (vaya
    saliendo un histórico por mes en forma lista o lo que consideres más moderno) y de cada split (invierno y verano)»."""
    h = (T.get('premios') or {}).get('mvp_historico') or {}
    if not h.get('meses'):
        return ''
    escs = {x['equipo']: x.get('escudo') for t in T['clasificaciones'].values() for x in t}
    coma = lambda v: f'{v:.2f}'.replace('.', ',')
    corta = lambda n: n.replace(' Domingo', '')
    def tarjeta(x, clase=''):
        f = x.get('foto')
        img = (f'<img class="mv-foto" src="{b}{e(f["src"])}" alt="{e(x["jugador"])}, {e(x["equipo"])}" loading="lazy" width="{f["w"]}" height="{f["h"]}" style="object-position:{f.get("pos", "50% 20%")}">'
               if f else f'<span class="mv-sin">{escudo(escs.get(x["equipo"]), 120)}</span>')
        return (f'<article class="mv {clase}">{img}<div class="mv-pie"><span class="k">{e(corta(x["liga"]))}</span><h4>{e(x["jugador"])}</h4>'
                f'<p>{escudo(escs.get(x["equipo"]), 22)}{e(x["equipo"])}</p></div><strong class="mv-nota" title="Nota Pava">{coma(x["nota"])}</strong></article>')
    # presi, 31/12/2026: «mvp de invierno pondria 1r split y el de verano de 2o split»; «que ponga mejor primer y segundo»
    def temporada_de(p):
        a = int(p[-4:]) - (p.startswith('verano'))
        return f'{a}/{(a + 1) % 100:02d}'
    out = ''
    for s in ('verano', 'invierno'):
        g = [x for x in h.get('splits', []) if x['split'] == s]
        if g:
            out += (f'<div class="mv-bloque mv-{s}"><h3>MVP {dict(invierno="primer split", verano="segundo split")[s]} <span class="g">{temporada_de(g[0]["periodo"])}</span></h3>'
                    f'<div class="mv-fila">{"".join(tarjeta(x, "split") for x in g)}</div></div>')
    for m in h['meses']:
        a, n = m['mes'].split('-')
        out += (f'<div class="mv-bloque"><h3>{MES_LARGO[int(n) - 1]} <span class="g">{a}</span></h3>'
                f'<div class="mv-fila">{"".join(tarjeta(x) for x in m["ganadores"])}</div></div>')
    return (f'<div class="mvs">{out}</div><p class="nota">El MVP del mes es quien tiene la mejor Nota Pava media: goles, MVP de partido, resultado, portería y tarjetas. '
            'Hay que jugar los partidos de tu equipo ese mes; si son más de dos, se puede faltar a uno. El de cada split sale igual, con el 60 % de las jornadas jugadas. Con menos de una décima de diferencia, gana quien tenga más MVP de partido.</p>')


def medida_foto(f):
    from PIL import Image
    with Image.open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'public', 'assets', f)) as im:
        return f' width="{im.width}" height="{im.height}"'


EY_LIGA = {'futbol-7': 'Liga de fútbol 7 · Castelldefels y Sant Boi', 'futbol-7-femenino': 'Liga femenina de fútbol 7 · Sant Boi',
           'futbol-5': 'Liga de fútbol 5 · Castelldefels'}


def cabeza(eyebrow, t1, t2='', lead='', h='h2', junto=False):
    ey = f'<span class="eyebrow">{e(eyebrow)}</span>' if eyebrow else ''
    t2 = f' <span class="g">{e(t2)}</span>' if t2 else ''
    ld_ = f'<p class="lead">{lead}</p>' if lead else ''
    if junto:  # el supratítulo dentro del h1: se ve igual y Google lee la búsqueda completa
        return f'<div class="cabeza"><div><{h} class="h1-ey">{ey} {e(t1)}{t2}</{h}></div>{ld_}</div>'
    return f'<div class="cabeza"><div>{ey}<{h}>{e(t1)}{t2}</{h}></div>{ld_}</div>'


def hechos(items):
    return '<div class="hechos">' + ''.join(f'<div><small>{e(a)}</small><b>{e(str(b))}</b></div>' for a, b in items) + '</div>'


def unicos(xs):
    out = []
    for x in xs:
        if x and x not in out:
            out.append(x)
    return out


# Presi, 19/12/2026: «aqui confunde los dias sabado y domingo... es que hay liga de sabado mañana, tarde y lo mismo de domingo
# … debe quedar super claro esto … igual que jugaria con colores, futbol 5 de un color, mañanas de otro y tardes de otro, igual que la sede».
TURNO_TXT = {'man': 'Mañana', 'tar': 'Tarde', 'f5': 'Entre semana'}


def turno_de(x):
    if x['dia'] not in ('Sábado', 'Domingo'):
        return 'f5'
    return 'man' if x['horario'].startswith('12') else 'tar'


def dias_o(ligas):
    """«Sábado o domingo»: cada liga juega un solo día, el equipo elige una."""
    ds = sorted(unicos(x['dia'] for x in ligas), key=DIAS.index)
    return ds[0] if len(ds) == 1 else ', '.join(ds[:-1]) + ' o ' + ds[-1].lower()


def sede_tag(x):
    t = sede_de(x)
    return f'<span class="nb sede-tag s-{x["sede"]}">{e(t)}</span>' if x.get('sede') else f'<span class="nb">{e(t)}</span>'


def leyenda(turnos=('man', 'tar', 'f5'), sedes=True):
    # Presi, 19/12/2026: «los botones de colores estaria bien que fueran interactivos y filtraran, de mañanas, de tarde, por estadio...»
    if len(turnos) < 2 and not sedes:
        return ''
    out = ''.join(f'<button type="button" class="ley t-{t}" data-ft="{t}" aria-pressed="false"><i></i>{TURNO_TXT[t] if t != "f5" else "Fútbol 5 · entre semana"}</button>' for t in turnos) if len(turnos) > 1 else ''
    if sedes:
        out += ''.join(f'<button type="button" class="ley s-{s["id"]}" data-fs="{s["id"]}" aria-pressed="false"><i></i>{e(s["nombre"])}</button>' for s in L['sedes'])
    return f'<div class="leyenda" role="group" aria-label="Filtrar por franja y sede">{out}</div>'


def liga_html(x, extra=''):
    est = x.get('estado') or ''
    if x.get('plazas') and 'plaza' not in est:
        est = (est + ' · ' if est else '') + f"{x['plazas']} plazas" + (f" en {x['campos']} campos" if x.get('campos', 1) > 1 else '')
    cls = 'chip lleno' if est == 'Completo' else 'chip'
    chip = f'<em class="{cls}" style="font-style:normal">{e(est)}</em>' if est else ''
    etiqueta = x['nueva'] if isinstance(x.get('nueva'), str) else 'Nueva'
    nueva = f' <em class="chip oro" style="font-style:normal">{e(etiqueta)}</em>' if x.get('nueva') else ''
    pre = e(extra) + ' · ' if extra else ''
    t = turno_de(x)
    return (f'<div class="liga t-{t}" data-t="{t}" data-s="{x.get("sede", "")}"><b>{e(x["nombre"])}{nueva}</b>{chip}'
            f'<span>{pre}<span class="nb turno-tag">{e(x["dia"])} · {TURNO_TXT[t] if t != "f5" else "noche"}</span> <span class="nb">{e(x["horario"])}</span> {sede_tag(x)}</span></div>')


def comp_panel(c, b, enlace=True):
    dias = dias_o(c['ligas'])
    horas = ' · '.join(unicos(x['horario'].replace(':00', '').replace(' ', '\u00a0').replace('–', '\u2060–\u2060').replace('-', '\u2060-\u2060') for x in c['ligas']))
    boton = (f'<a class="btn" href="{b}ligas/{c["id"]}/">Ver {e(c["nombre"])}</a>' if enlace
             else f'<a class="btn" href="{L["contacto"]["prereserva"]}">Reservar plaza</a>')
    caja = (f'<div class="caja"><span class="k">{e(c["formato"])}</span>'
            f'<div class="precio">{c["precio_desde"]} €<small>desde, por split, IVA incluido</small></div>'
            f'<p class="pt-garant garant-comp" title="Partidos mínimos garantizados por temporada">{ico("calendario")}<span><b>{e(garantizados(c).split(" partidos")[0])} partidos</b> por temporada</span></p>'
            f'<p class="lead" style="font-size:16px">{e(c["corto"])}</p>'
            + hechos([('Día', dias), ('Horario', horas), ('Plantilla', f'{c["fichas"]} fichas'), ('Empieza', re.sub(r'^(Desde )?[Ss]eptiembre de (\d{4}).*$', r'Sept. \2', c.get('inicio') or 'Vuelve el 10/01/2027'))])
            + f'<div style="display:flex;gap:8px;flex-wrap:wrap">{boton}<a class="btn sec" href="{b}precios/">Ver precios</a></div></div>')
    ligas = sorted(c['ligas'], key=lambda x: (DIAS.index(x['dia']), x['horario']))
    return (f'<div class="comp">{caja}<div class="ligas"><p class="nota-dia">Cada liga juega siempre el mismo día y franja: eliges una.</p>'
            f'{leyenda(tuple(unicos(turno_de(x) for x in ligas)), sedes=len(unicos(x.get("sede") for x in ligas)) > 1)}{"".join(liga_html(x) for x in ligas)}</div></div>')


def goles(j):
    return sum(p['gl'] + p['gv'] for l in j['ligas'].values() for p in l['partidos'] if p['estado'] == 'jugado')


def n_partidos(j):
    return sum(1 for l in j['ligas'].values() for p in l['partidos'] if p['estado'] == 'jugado')


def revelacion_liga(j, liga):
    """Partido revelación de cada liga dentro de la crónica (presi, 20/12/2026: «añadirá el partido revelación de la jornada en cada
    crónica de cada liga (el resumen que aparece en el landing debe ser de toda la liga, pero en la crónica de cada liga)»)."""
    c = partido_clave(j, liga)
    if not c:
        return ''
    _, p, txt, _ = c
    txt = txt or 'El partido con más goles de la liga'
    return (f'<div class="rev reveal"><span class="k">{ico("estrella")} Partido revelación</span><div class="rev-m">'
            f'<span class="rev-eq">{escudo(p.get("escudo_l"), 38)}<b>{enlace_eq(p["local"])}</b></span><em>{p["gl"]}<i>-</i>{p["gv"]}</em>'
            f'<span class="rev-eq">{escudo(p.get("escudo_v"), 38)}<b>{enlace_eq(p["visitante"])}</b></span></div><p>{e(txt)}</p></div>')


def num_liga(j, l):
    """Jornada propia de una liga: las que empiezan más tarde (p. ej. Liga Oro mañanas en enero) llevan su número, no el de la página."""
    return l.get('jornada') or j['jornada']


def mixta(j):
    """Página de una fecha con ligas en jornadas distintas (presi, 21/12/2026: «lo de las fechas me parece bien hacerlo asi»)."""
    return any(num_liga(j, l) != j['jornada'] for l in j['ligas'].values())


def otras_jornadas(j):
    return ' · '.join(f"{n}, jornada {num_liga(j, l)}" for n, l in j['ligas'].items() if num_liga(j, l) != j['jornada'])


def resultados_tabs(j, ident, ideal=False):
    return tabs(ident, [(n + (f' · J{num_liga(j, l)}' if num_liga(j, l) != j['jornada'] else ''), (revelacion_liga(j, n) if ideal else '') + f'<div class="caja">{partidos_html(l["partidos"])}<p class="cronica">{e(l["cronica"])}</p></div>'
                         + (ideal_html(l.get('ideal'), f"7 ideal · jornada {num_liga(j, l)}") if ideal else ''))
                        for n, l in j['ligas'].items()])


def faq_bloque(items, b='', boton=True):
    mas = f'<p style="margin-top:24px"><a class="btn sec" href="{b}preguntas-frecuentes/">Todas las preguntas</a></p>' if boton else ''
    return f'<section class="claro"><div class="wrap">{cabeza("Dudas frecuentes", "Lo que más", "nos preguntan.")}{faq_html(items)}{mas}</div></section>'


def faq_de(*preguntas):
    return [q for q in faq_items() if q[0] in preguntas]


def dias_sede(s):
    """L M X J V S D con los días que hay liga en la sede (como TikiTaka)."""
    hay = {x['dia'] for c in L['competiciones'] for x in c['ligas'] if en_sede(x, s)}
    letras = dict(zip(DIAS, 'LMXJVSD'))
    return '<span class="dias-sem" aria-label="Días con liga">' + ''.join(f'<span class="{"on" if d in hay else ""}" title="{d}">{letras[d]}</span>' for d in DIAS) + '</span>'


def tarjeta_sede(s, href, img, flecha):
    return (f'<a class="tarjeta reveal s-{s["id"]}" href="{href}"><img class="foto" src="{img}" alt="{e(s["nombre"])}, {e(s["ciudad"])}" loading="lazy" width="1100" height="619">'
            f'<span class="k sede-tag s-{s["id"]}">{s["campos"]} {"campo" if s["campos"] == 1 else "campos"} · {e(s["ciudad"])}</span><h3>{e(s["nombre"])}</h3>{dias_sede(s)}<span class="flecha">{flecha}</span></a>')


def caja_tabla(t):
    return f'<div class="caja desliza" style="padding-top:8px;padding-bottom:8px">{t}</div>'


def partido_clave(ult, liga_sola=None):
    """Partido más revelador de la jornada (presi, 20/12/2026: «el que sea más revelador que ha causado más movimientos en tabla
    o definitivo en un campeonato»). Solo se usan puntos, que no admiten dudas de desempate."""
    prev = [j for j in J if j['temporada'] == ult['temporada'] and j['jornada'] < ult['jornada']]
    def pts(js, liga):
        s = {}
        for j in js:
            for p in j['ligas'].get(liga, {}).get('partidos', []):
                if p.get('gl') is None or p.get('gv') is None:
                    continue
                for eq, a, b in ((p['local'], p['gl'], p['gv']), (p['visitante'], p['gv'], p['gl'])):
                    s[eq] = s.get(eq, 0) + (3 if a > b else 1 if a == b else 0)
        return s
    mejor = None
    for liga, l in ult['ligas'].items():
        if liga_sola and liga != liga_sola:
            continue
        antes, despues = pts(prev, liga), pts(prev + [ult], liga)
        if not despues:
            continue
        top_a, top_d = max(antes.values(), default=0), max(despues.values())
        lideres = [e for e, v in despues.items() if v == top_d]
        rk = lambda d, e: 1 + sum(1 for v in d.values() if v > d.get(e, 0))
        for p in l.get('partidos', []):
            if p.get('gl') is None or p.get('gv') is None:
                continue
            eqs = (p['local'], p['visitante'])
            mov = sum(abs(rk(antes, e) - rk(despues, e)) for e in eqs)
            txt, peso = '', mov
            gana = p['local'] if p['gl'] > p['gv'] else p['visitante'] if p['gv'] > p['gl'] else None
            pierde = (p['visitante'] if gana == p['local'] else p['local']) if gana else None
            if pierde and antes.get(pierde) == top_a and gana in lideres and len(lideres) > 2:
                txt, peso = f'{"Triple" if len(lideres) == 3 else str(len(lideres))} empate a {top_d} puntos en cabeza', 100
            elif pierde and antes.get(pierde) == top_a and pierde not in lideres:
                txt, peso = f'{pierde} pierde el liderato', 90
            elif gana and gana in lideres and antes.get(gana, 0) < top_a:
                txt, peso = (f'{gana} es nuevo líder' if len(lideres) == 1 else f'{gana} comparte el liderato'), 80
            elif gana and rk(antes, gana) - rk(despues, gana) >= 2:
                txt = f'{gana} sube al {rk(despues, gana)}.º puesto'
            if mejor is None or (peso, p['gl'] + p['gv']) > (mejor[0], mejor[1]['gl'] + mejor[1]['gv']):
                mejor = (peso, p, txt, liga)
    return mejor


# ======================= PÁGINAS =======================
def escudos_portada():
    eqs = [x for x in EQ['equipos'] if x.get('escudo')]
    if not eqs:
        return ''
    # Presi, 20/12/2026: «una tira de escudos y + ver resto de equipos activos, no todos amontonados».
    # Presi, 20/12/2026: «un loop de los escudos de los equipos horizontal … para que se vean todos»: la tira se repite dos veces y se desplaza sin fin.
    uno = ''.join(f'<a href="{url_eq(x["nombre"])}"{FUERA} title="{e(x["nombre"])} en Klasifica">{escudo(x["escudo"], 44)}</a>' for x in eqs)
    dos = ''.join(f'<a href="{url_eq(x["nombre"])}"{FUERA} title="{e(x["nombre"])} en Klasifica" tabindex="-1">{escudo(x["escudo"], 44)}</a>' for x in eqs)
    return (f'<div class="escudos tira loop" style="--dur:{max(20, len(eqs) * 2)}s"><div class="tira-pista">{uno}<span class="tira-copia" aria-hidden="true">{dos}</span></div>'
            + f'</div><a class="mas-eq" href="{KL_EQUIPOS}"{FUERA}>+ Ver los {len(EQ["equipos"])} equipos en Klasifica</a>')


def portada():
    """Portada = resumen de cada sección; el detalle vive en su página (presi, 19/12/2026: «la pantalla de inicio no metería
    tantísima información de plazas disponibles porque se hace eterno. Optimiza la landing, como resumen de cada sección»)."""
    ult = J[-1] if J else None
    jor = ''
    if ult:
        nf = sum(v['n'] for v in ult['fotos'].values())
        # Presi, 20/12/2026: «algun simbolo de newsletter o asi para entender que hay más info de la ultima jornada como del blog».
        url_j = f'jornadas/t{ult["temporada"]}-jornada-{ult["jornada"]}/'
        lid = next(iter(ult['ligas'].values()))['cronica']
        mvps = [x for l in ult['ligas'].values() for x in (l.get('ideal') or {}).get('jugadores', []) if x.get('mvp')]
        # Presi, 20/12/2026: «la info que sea más minimalista incluso poniendo mvp el logo del equipo o el partido más goleado … no tanta letra».
        pts = [p for l in ult['ligas'].values() for p in l.get('partidos', []) if p.get('gl') is not None and p.get('gv') is not None]
        escs = {}
        for p in pts:
            escs.setdefault(p['local'], p.get('escudo_l')); escs.setdefault(p['visitante'], p.get('escudo_v'))
        clave = partido_clave(ult)
        marcador = ''
        if clave:
            _, top, txt, liga_c = clave
            marcador = (f'<div class="cr-top"><span class="cr-lab">Partido clave · {e(liga_c)}</span><div class="cr-marc">'
                        f'<span class="cr-eq">{escudo(top.get("escudo_l"), 40)}<b>{e(top["local"])}</b></span>'
                        f'<span class="cr-res">{top["gl"]}<i>–</i>{top["gv"]}</span>'
                        f'<span class="cr-eq">{escudo(top.get("escudo_v"), 40)}<b>{e(top["visitante"])}</b></span></div>'
                        + (f'<p class="cr-dato">{e(txt)}</p>' if txt else '') + '</div>')
        # Presi, 20/12/2026: «Metería mejor los 3 mvps (de cada liga activa)»: el MVP con mejor nota de cada liga.
        filas = []
        for nl, l in ult['ligas'].items():
            ms = [x for x in (l.get('ideal') or {}).get('jugadores', []) if x.get('mvp')]
            if not ms:
                continue
            m = max(ms, key=lambda x: (x.get('nota') or 0))
            det = (m.get('detalle') or '').replace(' · MVP', '').replace('MVP', '').strip(' ·')
            filas.append(f'<div class="cr-mvp-uno">{escudo(escs.get(m["equipo"]), 40)}<span><i>{e(nl)}</i><b>{e(m["nombre"])}</b>'
                         f'<small>{e(m["equipo"])}{(" · " + e(det)) if det else ""}</small></span>'
                         + (f'<em>{str(m["nota"]).replace(".", ",")}</em>' if m.get('nota') else '') + '</div>')
        mvp_html = (f'<div class="cr-mvps"><span class="cr-lab">MVP de cada liga</span><div class="cr-mvp-col">{"".join(filas)}</div></div>' if filas else '')
        jor = (f'<section><div class="wrap">' + cabeza('Crónica · ' + fecha_es(ult['fecha']), 'Lo último', 'de la liga.')
               + f'<a class="cronica-card reveal" href="{url_j}"><span class="cr-ico">{ico("periodico")}<em>Nuevo</em></span>'
               f'<div class="cr-txt"><span class="k"><b class="cr-num" data-cuenta="{goles(ult)}">{goles(ult)}</b> goles</span>'
               f'<h3>Crónica de la jornada {ult["jornada"]}</h3>{marcador}{mvp_html}'
               f'<span class="cr-leer">Leer la crónica · {nf} fotos</span></div></a>'
               f'<div class="medios"><a class="btn sec" href="jornadas/">Todas las jornadas y la clasificación</a></div></div></section>')
    comps = ''.join(tarjeta_ctj(c, '', f'ligas/{c["id"]}/') for c in L['competiciones'])
    destacados = {'Partidos garantizados', 'Árbitros federados', 'Narración en directo', 'Streaming multicampo', 'Fotografía profesional',
                  'Estadísticas en vivo', 'Premios exclusivos', 'Gala Pava'}
    inc = iconos([(i, t, '') for g in L['incluye_grupos'] for i, t, _ in g['items'] if t in destacados])
    g = L['gala']
    dia, resto = g['fecha_texto'].split(' de ', 1)
    items = faq_items()[:4]
    cuerpo = f"""
<section class="hero"><div class="wrap"><div class="hero-g">
<div><div class="hero-ey" data-desde="{L['temporada_actual']['vuelta']}" data-luego="Cada domingo en directo"><span class="eyebrow">{e(L['temporada_actual']['nombre'].split(' · ')[0])} · {'vuelve el 10 de enero' if HOY < L['temporada_actual']['vuelta'] else 'cada domingo en directo'}</span></div>
<h1><span class="nb-pc">La liga de <span class="nb">fútbol 7</span></span><br class="solo-pc"> <span class="envivo">en directo</span> <span class="g">en el<br class="solo-pc"> Baix Llobregat</span></h1>
<!-- Presi, 21/12/2026: «el titular es la liga de futbol 7 / en directo en el / baix llobregat» -->
<p class="lead">{e(L['propuesta']['frase'])}</p>
<div class="acciones"><a class="btn" href="{L['contacto']['prereserva']}">Reservar plaza</a><a class="btn wa" href="{WA}" rel="noopener">WhatsApp</a><a class="btn sec" href="precios/">Ver precios</a></div></div>
<div class="hero-foto"><div class="hero-marco"><img src="assets/champ-mami.jpg" srcset="assets/champ-mami-480.webp 480w, assets/champ-mami-800.webp 800w, assets/champ-mami-1200.webp 1200w" sizes="(max-width:900px) 92vw, 560px" alt="Jugador de Mamitongas FC en La Liga Pava" width="1200" height="1593" fetchpriority="high">{insignia_google()}</div></div>
</div></div></section>

<section class="directo"><div class="wrap">{cabeza('Lo que nos hace diferentes', 'La única liga en directo.', 'Todos los campos a la vez.', 'Cada partido narrado en streaming, en las dos sedes y los tres campos al mismo tiempo.')}
{iconos([tuple(x) for x in L['propuesta']['puntos']])}
<div class="medios"><a class="btn" href="{L['redes']['twitch']}" rel="noopener">{ico('play')} Ver en Twitch</a><a class="btn sec" href="{L['redes']['youtube']}" rel="noopener">YouTube</a></div></div></section>

<section class="claro"><div class="wrap">{cabeza('Ligas', 'Elige tu liga.', 'Tres formas de jugar.', 'Precio por equipo, no por jugador. IVA incluido.')}
<div class="ctjs">{comps}</div>{escudos_portada()}</div></section>

<section><div class="wrap">{cabeza('Qué incluye', 'Tú juegas.', 'Nosotros, todo lo demás.')}{inc}
<div class="medios"><a class="btn sec" href="ligas/">Todo lo que incluye</a></div></div></section>
{jor}
<section class="claro"><div class="wrap">{cabeza('Camino a la gala', 'Así van', 'los premios.', 'Al día con cada jornada.')}{carrera('', completo=False)}
<div class="medios"><a class="btn" href="gala/">Todos los premios</a></div></div></section>

<section><div class="wrap">{cabeza('Castelldefels y Sant Boi', 'Dónde se juega.', '2 sedes, 3 campos.')}{fotos_portada(FOTOS_GOOGLE)}{mapa_sedes('')}
<div class="medios"><a class="btn sec" href="sedes/">Ver las sedes</a>{'<a class="btn sec" href="liga-futbol-7-barcelona/">¿Venís de Barcelona?</a>' if BCN else ''}{f'<a class="btn sec" href="{RUTA_ZONA}">¿De Viladecans, El Prat o Cornellà?</a>' if ZONA else ''}</div></div></section>

<section class="claro"><div class="wrap"><div class="banda banda-gala"><div><span class="gala-marca" aria-hidden="true">{ico("trofeo")}</span><span class="eyebrow">Fin de temporada · jugadores e invitados</span><h2>Gala <span class="oro">Pava</span></h2>
{hechos([('Fecha', dia.capitalize() + ' de ' + resto.replace(' de 2027', '')), ('Hora', g['hora'] + ' h'), ('Lugar', g['lugar'] + ', ' + g['ciudad']), ('Dress code', 'Formal')])}
<a class="btn" href="gala/" style="margin-top:22px">Ver la gala</a></div>
<figure class="gala-lugar"><img src="{g.get('foto_interior', g['foto'])}" alt="{e(g['lugar_largo'])}, {e(g['ciudad'])}, donde se celebra la Gala Pava" width="1400" height="933" loading="lazy"><span class="chip oro">Premios valorados en más de {eur_txt(valor_premios()[1])}</span><figcaption>{ico('pin')} {e(g['lugar_largo'])}</figcaption></figure></div></div></section>
{formulario.seccion(L, '', WA, cabeza, eur_txt(valor_premios()[1]))}
{faq_bloque(items)}"""
    pagina('', 'La Liga Pava · Liga de fútbol 7 amateur en directo · Castelldefels, Sant Boi y Barcelona',
           f"La única liga de fútbol 7 en directo: todos los partidos narrados en streaming y varios campos a la vez. Baix Llobregat desde {L['fundacion']}, desde {eur(TURNO['manana']['temporada'])} la temporada por equipo.",
           cuerpo, [{'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'La Liga Pava', 'url': URL + '/', 'inLanguage': 'es-ES'},
                    {'@context': 'https://schema.org', '@type': 'WebPage', '@id': URL + '/#pagina', 'url': URL + '/', 'name': 'La Liga Pava', 'inLanguage': 'es-ES', 'about': {'@id': URL + '/#liga'},
                     'primaryImageOfPage': {'@type': 'ImageObject', 'url': f'{URL}/{FOTOS_GOOGLE[0][0]}', 'width': FOTOS_GOOGLE[0][5], 'height': FOTOS_GOOGLE[0][6], 'caption': FOTOS_GOOGLE[0][1]},
                     'image': [f'{URL}/{x[0]}' for x in FOTOS_GOOGLE]}, faq_schema(items)])


def niveles_html(b):
    """Superliga (nivel alto, La Pava Stadium) y Liga Oro (intermedio, Constantí Miranda), estilo TikiTaka (presi, 20/12/2026)."""
    c = next(x for x in L['competiciones'] if x['id'] == 'futbol-7')
    if not c.get('niveles'):
        return ''
    out = ''
    for n in c['niveles']:
        ligas = sorted([x for x in c['ligas'] if x['nombre'].startswith(n['nombre'])], key=lambda x: (DIAS.index(x['dia']), x['horario']))
        filas = ''.join(f'<div><dt><span class="nb turno-tag t-{turno_de(x)}">{e(x["dia"])} · {TURNO_TXT[turno_de(x)]}</span></dt><dd>{e(x["horario"].replace(":00", ""))}</dd></div>' for x in ligas)
        puntos = ''.join(f'<i class="{"on" if k < n["puntos"] else ""}"></i>' for k in range(3))
        out += (f'<div class="nivel reveal n{n["puntos"]} lv-{"super" if n["nombre"].startswith("Superliga") else "oro"}"><div class="nivel-cab"><h3>{e(n["nombre"])}</h3><span class="nivel-pt" aria-hidden="true">{puntos}</span></div>'
                f'<p class="nivel-txt">{e(n["nivel"])}</p><a class="sede-tag s-{n["sede"]}" href="{b}sedes/{n["sede"]}/">{e(SEDES[n["sede"]]["nombre"])}</a>'
                f'<dl class="pt-filas">{filas}</dl></div>')
    return f'<div class="niveles">{out}</div><p class="nota">{e(c["reajustes"])}</p>'


def basico_html(c):
    sel = (f'<div class="seleccion reveal">{ico("escudo")}<div><b>{e(L["seleccion"]["titulo"])}{nuevo(L["seleccion"]["titulo"])}</b><span>{e(L["seleccion"]["texto"])}</span></div></div>' if c.get('seleccion') else '')
    chips = ''.join(f'<span class="chip basico">{e(x)}</span>' for x in c.get('basico', []))
    return (f'<div class="basico"><span class="k">Lo básico</span><div class="chips">{chips}</div></div>{sel}') if chips or sel else ''


def compara(b):
    """Presi, 19/12/2026: «aqui tambien estaria bien comparar fut7/femenino son mismas condiciones, cambia el fut5 asi que podrias hacer 2 tablas»."""
    cs = {c['id']: c for c in L['competiciones']}
    m, t, f = TURNO['manana'], TURNO['tarde'], TURNO['f5']
    h = lambda x: x['horario'].replace(':00', '')
    def sedes(ids):
        ss = sorted({x['sede'] for i in ids for x in cs[i]['ligas'] if x.get('sede')})
        return '<br>'.join(f'<a class="sede-tag s-{s_}" href="{b}sedes/{s_}/">{e(SEDES[s_]["nombre"])}</a>' for s_ in ss)
    def tabla(cls, k, titulo, filas, botones):
        fs = ''.join(f'<div><dt>{e(a)}{nuevo(a)}</dt><dd>{v}</dd></div>' for a, v in filas)
        return (f'<div class="formato reveal {cls}"><span class="k">{e(k)}</span><h3>{e(titulo)}</h3><dl class="pt-filas">{fs}</dl>'
                f'<div class="formato-bt">{botones}</div></div>')
    f7 = tabla('t-tar', 'Mismas condiciones', 'Fútbol 7 · masculino y femenino', [
        ('Jugadores', '7 por equipo'),
        ('Duración', '2 × 25 min'),
        ('Cuándo', f'Sábado o domingo<br><span class="t-man tc">Mañana {e(h(m))}</span> · <span class="t-tar tc">Tarde {e(h(t))}</span>'),
        ('Mínimo garantizado', f'<span class="t-man tc">Mañana {m["partidos_temporada"]}</span> · <span class="t-tar tc">Tarde {t["partidos_temporada"]}</span> partidos por temporada'),
        ('Precio por split', f'<span class="nb"><b>{eur(m["split"])}</b> mañana</span> · <span class="nb"><b>{eur(t["split"])}</b> tarde</span>'),
        ('Temporada completa', f'<span class="nb">{eur(m["temporada"])}</span> · <span class="nb">{eur(t["temporada"])}</span>'),
        ('Fichas incluidas', f'Hasta {m["fichas"]}'),
        ('Fichajes', f'{cs["futbol-7"].get("fichajes", 3)} incluidos'),
        ('Formato', e(cs['futbol-7']['formato'])),
        ('F7 World Cup', 'Sí'),
        ('Selección Catalana', 'Ojeador en la liga'),
        ('Reglas', 'Sin fuera de juego · cesión penalizada'),
        ('Sedes', sedes(['futbol-7', 'futbol-7-femenino'])),
    ], f'<a class="btn sec" href="{b}ligas/futbol-7/">Ver Fútbol 7</a><a class="btn sec" href="{b}ligas/futbol-7-femenino/">Ver Femenino</a>')
    c5 = cs['futbol-5']
    f5 = tabla('t-f5', 'Entre semana', 'Fútbol 5', [
        ('Jugadores', '5 por equipo'),
        ('Duración', e(c5.get('duracion') or 'Por confirmar')),
        ('Cuándo', f'Martes o miércoles<br><span class="t-f5 tc">Noche {e(h(f))}</span>'),
        ('Mínimo garantizado', f"{f['partidos_temporada']} partidos por temporada"),
        ('Precio por split', f'<b>{eur(f["split"])}</b>'),
        ('Temporada completa', eur(f['temporada'])),
        ('Fichas incluidas', f'Hasta {f["fichas"]}'),
        ('Fichajes', f'{c5.get("fichajes", 3)} incluidos'),
        ('Formato', e(c5['formato'])),
        ('F7 World Cup', 'No'),
        ('Selección Catalana', 'No'),
        ('Reglas', 'Las del F7, adaptadas · tiempo corrido'),
        ('Sedes', sedes(['futbol-5'])),
    ], f'<a class="btn sec" href="{b}ligas/futbol-5/">Ver Fútbol 5</a>')
    return f'<div class="formatos">{f7}{f5}</div>'


def ficha_comp():
    # Presi, 19/12/2026: «quiero una distribucion del bloque de precios como esta» (TikiTaka: logo a la izquierda, datos y precio a la derecha).
    m, t, f = TURNO['manana'], TURNO['tarde'], TURNO['f5']
    return {
        'futbol-7': ('Elige día, franja y nivel', [('Partidos garantizados', f"{m['partidos_temporada']}–{t['partidos_temporada']} por temporada"), ('Franja', 'Mañana o tarde'), ('Niveles', 'Superliga · Liga Oro')], m['split']),
        'futbol-7-femenino': ('La nueva liga femenina', [('Partidos garantizados', f"{m['partidos_temporada']}–{t['partidos_temporada']} por temporada"), ('Franja', 'Mañana o tarde'), ('Empieza', 'Sept. 2027')], m['split']),
        'futbol-5': ('Entre semana, por la noche', [('Partidos garantizados', f"{f['partidos_temporada']} por temporada"), ('Franja', 'Noche, 19–23 h'), ('Días', 'Martes o miércoles')], f['split']),
    }


def tarjeta_ctj(c, b, href):
    """Foto/logo a la izquierda y texto a la derecha: la misma tarjeta en portada y competiciones (presi, 20/12/2026)."""
    lema, filas, desde = ficha_comp()[c['id']]
    fs = ''.join(f'<div><dt>{e(a)}</dt><dd>{e(v)}</dd></div>' for a, v in filas)
    return (f'<article class="ctj reveal"><picture><source media="(max-width:600px)" srcset="{b}{LOGO_COMP.get(c["id"], "").replace("logos/", "logos/ancho/")}" width="1200" height="600">{logo_comp(c, b, 220, "ctj-logo")}</picture><div class="ctj-cuerpo"><h3>{e(c["nombre"])}</h3><p class="ctj-lema">{e(lema)}</p>'
            f'<p class="ctj-txt">{e(c["corto"])}</p><dl class="pt-filas">{fs}</dl>'
            f'<div class="ctj-pie"><span class="ctj-precio"><small>desde</small> <b>{eur(desde)}</b> <small>por split</small></span>'
            f'<a class="ctj-ver" href="{href}">Ver {e(c["nombre"].replace("Fútbol 7 Femenino", "Femenino"))}</a></div></div></article>')


def competiciones():
    tarjeta_comp = lambda c: tarjeta_ctj(c, '../', f'{c["id"]}/')
    tarj = ''.join(tarjeta_comp(c) for c in L['competiciones'])
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">'
              + cabeza('Fútbol 7 y fútbol 5 · Baix Llobregat', 'Ligas.', '', 'Fútbol 7, femenino y fútbol 5. Todas con árbitros, estadísticas y producción audiovisual.', h='h1', junto=True)
              + f'<div class="ctjs">{tarj}</div><h2 class="mini" style="margin:44px 0 18px">Niveles del fútbol 7</h2>{niveles_html("../")}<h2 class="mini" style="margin:44px 0 18px">Horarios por sede</h2>{horario_sedes("../")}<h2 class="mini" style="margin:44px 0 18px">Ligas y horarios</h2>'
              + tabs('comp', [(c['nombre'], comp_panel(c, '../')) for c in L['competiciones']]) + '</div></section>'
              + f'<section><div class="wrap">{cabeza("Compara", "Dos formatos.", "", "Fútbol 7 masculino y femenino juegan con las mismas condiciones; el fútbol 5 cambia.")}{compara("../")}</div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("En todas las ligas", "Qué incluye.", "", e(L["precio"]["equipacion"]))}{incluye()}</div></section>')
    pagina('ligas/', 'Ligas de fútbol 7, femenino y fútbol 5 amateur en el Baix Llobregat · La Liga Pava', 'Fútbol 7 masculino, Fútbol 7 Femenino y Fútbol 5 en Castelldefels y Sant Boi: ligas, horarios, sedes y precios.',
           cuerpo, activo='ligas/', migas=[('Ligas', 'ligas/')])
    for c in L['competiciones']:
        ruta = f'ligas/{c["id"]}/'
        b = '../../'
        cuarta = '¿Hay liga de fútbol 5 o de fútbol sala?' if c['id'] == 'futbol-5' else ('¿Hay liga femenina?' if 'femenino' in c['id'] else '¿Cuándo se juega?')
        items = faq_de('¿Cuánto cuesta inscribir a un equipo?', '¿Cuántos partidos se juegan?', '¿Cuántos jugadores puede tener un equipo?', '¿La equipación está incluida?', cuarta, '¿Cómo se reserva una plaza?')
        cuerpo = (f'<section style="padding-top:10px"><div class="wrap">' + f'<div class="comp-hero">' + cabeza(EY_LIGA.get(c['id'], c['formato']), c['nombre'] + '.', '', c['corto'], h='h1', junto=True) + '</div>' + comp_panel(c, b, enlace=False) + basico_html(c)
                  + f'<details style="margin-top:22px"><summary>Más sobre el {e(c["nombre"])}</summary><p>{e(c["texto"])} {e(L["precio"]["plantilla"])}</p></details></div></section>'
                  + (f'<section><div class="wrap">{cabeza("Los equipos", "Gente", "que juega cada domingo.", "Fotos de equipo de la temporada pasada en La Pava Stadium.")}{galeria("equipos", b, "fotos-mosaico", 6)}</div></section>' if c['id'] == 'futbol-7' else '')
                  + (f'<section><div class="wrap">{cabeza("A tu medida", "Elige tu nivel.", "Juega contra equipos como el tuyo.", "Superliga en La Pava Stadium, Liga Oro en el Constantí Miranda.")}{niveles_html(b)}</div></section>' if c['id'] == 'futbol-7' else '')
                  + f'<section class="claro"><div class="wrap">{cabeza("Todo en el precio", "Qué incluye.", "", e(L["precio"]["equipacion"]))}{incluye(c["world_cup"], c["id"])}</div></section>'
                  + faq_bloque(items, b))
        pagina(ruta, TITULO_COMP.get(c['id'], f"{c['nombre']} en el Baix Llobregat · La Liga Pava"),
               f"{c['titular']}: ligas, horarios y sedes {'en La Pava Stadium (Castelldefels)' if c['id'] == 'futbol-5' else ('en el Constantí Miranda (Sant Boi)' if 'femenino' in c['id'] else 'en Castelldefels y Sant Boi')}. Desde {c['precio_desde']} € por equipo y split, hasta {c['fichas']} fichas.",
               cuerpo, [faq_schema(items), {'@context': 'https://schema.org', '@type': 'Service', 'name': f"{c['nombre']} · La Liga Pava", 'serviceType': f"Liga de {c['nombre']}",
                         'description': c['texto'], 'provider': {'@id': URL + '/#liga'}, 'offers': {'@type': 'Offer', 'price': c['precio_desde'], 'priceCurrency': 'EUR',
                         'description': 'Precio por equipo y split, desde'}, 'areaServed': [{'@type': 'Place', 'name': SEDES[s]['nombre'],
                         'address': {'@type': 'PostalAddress', 'addressLocality': SEDES[s]['ciudad'], 'addressCountry': 'ES'}}
                         for s in sorted({x['sede'] for x in c['ligas'] if x.get('sede')})]}],
               activo='ligas/', migas=[('Ligas', 'ligas/'), (c['nombre'], ruta)])


LOGO_COMP = {'futbol-7': 'assets/logos/futbol-7.jpg', 'futbol-7-femenino': 'assets/logos/futbol-7-femenino.jpg', 'futbol-5': 'assets/logos/futbol-5.jpg'}


def logo_comp(c, b, t=120, cls='logo-comp'):
    """Logos de modalidad hechos para el Fillout (presi, 19/12/2026: «en competiciones podrias meter los logos que hicimos para fillout»)."""
    src = LOGO_COMP.get(c['id'])
    return f'<img class="{cls}" src="{b}{src}" alt="Logo {e(c["nombre"])} de La Liga Pava" width="{t}" height="{t}" loading="lazy">' if src else ''


def plazas_abiertas():
    P = L['precios']
    return ''.join(f'<div class="tarjeta reveal abierta t-{x.get("turno", "man")} s-{x["sede"]}">'
                       + (f'<em class="chip et-ab">{e(x["etiqueta"])}</em>' if x.get('etiqueta') else '')
                       + f'<h3>{e(x["liga"])}</h3><p class="ab-info"><span class="turno-tag">{e(x["dia"])} · {TURNO_TXT[x.get("turno", "man")]}</span><span class="ab-h">{e(x["horario"])}</span>{sede_tag(x)}</p>'
                       f'<div class="precio" style="font-size:44px">{eur(x["precio"])}</div><p>{e(x["detalle"])}</p><span class="k">{e(x["estado"])}</span></div>' for x in P['abiertas']['plazas'])


def precios():
    """Comparativa por tarjetas con interruptor split / temporada (presi, 19/12/2026: «me gusta como tienen la comparativa de
    precios montada» en TikiTaka). Sin precio por partido ni por jugador (presi, 19/12/2026)."""
    P = L['precios']
    comp_de = {'manana': 'futbol-7', 'tarde': 'futbol-7', 'f5': 'futbol-5'}
    cs = {c['id']: c for c in L['competiciones']}
    # Presi, 21/12/2026: «descuentos de hasta 60% para la siguiente temporada, medallas y trofeos en la gala pava … (donde son los ticks de incluye:)».
    inc_f7 = ['Árbitros federados', 'Narración en directo', 'Streaming multicampo', 'Fotografía profesional', 'Estadísticas en vivo', 'Nacional F7 en Toledo para el campeón de la Superliga', '50 % de descuento para el subcampeón de la Superliga', 'Medallas y trofeos en la Gala Pava', 'F7 World Cup']
    tarjetas = ''
    for t in P['turnos']:
        c = cs[comp_de[t['id']]]
        dias = dias_o(c['ligas'])
        tt = {'manana': 'man', 'tarde': 'tar', 'f5': 'f5'}[t['id']]
        inc = [x for x in inc_f7 if t['id'] != 'f5' or not x.startswith(('F7 World Cup', 'Nacional F7', '50 %'))]
        tarjetas += (f'<div class="pt reveal t-{tt}{" dest" if t["id"] == "tarde" else ""}" data-t="{tt}">'
                     + f'<div class="pt-cab"><h3><span class="pt-comp">{e(c["nombre"])}</span><span class="pt-sep">·</span><span class="pt-franja">{e(t["nombre"].split(" · ")[1].capitalize())}</span></h3>' + {'tarde': '<em class="pt-badge">Más demandado</em>', 'f5': '<em class="pt-badge nove">Novedad</em>'}.get(t['id'], '') + '</div>'
                     f'<div class="pt-precio"><b data-p-split="{eur(t["split"])}" data-p-temp="{eur(t["temporada"])}">{eur(t["split"])}</b>'
                     f'<span class="pt-lado"><s class="pt-tachado" data-p-split="" data-p-temp="{eur(t["split"] * P["splits_por_temporada"])}"></s>'
                     f'<small data-p-split="por split, IVA incluido" data-p-temp="la temporada, IVA incluido">por split, IVA incluido</small></span></div>'
                     f'<span class="pt-ahorro" data-p-split="" data-p-temp="−{eur(t["ahorro_temporada"])} frente a 2 splits"></span>'
                     f'<p class="pt-garant">{ico("calendario")}<span title="Mínimo {t["partidos_temporada"]} partidos garantizados por temporada"><b>Mín. {t["partidos_temporada"]} partidos</b> por temporada</span></p>'
                     f'<dl class="pt-filas">'
                     f'<div><dt>Día</dt><dd>{e(dias)}</dd></div><div><dt>Horario</dt><dd class="nb">{e(t["horario"].replace(":00", ""))}</dd></div>'
                     + ('<div><dt>Modalidad</dt><dd>Masculino, femenino o mixto</dd></div>' if t['id'] != 'f5' else '') +
                     f'<div><dt>Fichas incluidas</dt><dd>Hasta {t["fichas"]}</dd></div>'
                     f'<div><dt>Fichajes</dt><dd>{c.get("fichajes", 3)} incluidos</dd></div>'
                     # Presi, 21/12/2026: «queria una fila mas como la que selecciono de los equipos dentro de la liga» (8 mañana, 10 tarde, 8 fútbol 5).
                     f'<div><dt>Equipos por liga</dt><dd>{t["equipos_liga"]}</dd></div>'
                     f'<div><dt>Pago</dt><dd data-p-split="Por split" data-p-temp="Único · −{eur(t["ahorro_temporada"])}">Por split</dd></div></dl>'
                     f'<p class="pt-nota">Tu liga juega siempre el mismo día: {e(dias.lower())}, tú eliges.</p>'
                     f'<span class="k" style="margin-top:4px">Incluye</span><ul class="pt-inc">' + ''.join(f'<li>{ico("check")}{e(x)}</li>' for x in inc) + '</ul>'
                     f'<a class="btn pt-reserva" href="{L["contacto"]["prereserva"]}">Reservar plaza</a></div>')
    interruptor = ('<div class="periodo" role="group" aria-label="Periodo"><button type="button" aria-pressed="true" data-periodo="split">Un split</button>'
                   '<button type="button" aria-pressed="false" data-periodo="temp">Toda la temporada</button></div>')
    t1 = TURNO['tarde']
    ejemplo = (f'<div class="ejemplo reveal"><span class="k">Ejemplo</span><p>Un equipo de fútbol 7 de tarde que juega la temporada completa paga '
               f'<b>{eur(t1["temporada"])}</b> por los dos splits y tiene <b>{t1["partidos_temporada"]} partidos garantizados</b>, '
               f'con hasta {t1["fichas"]} fichas sin que suba el precio. Pagando los dos splits por separado serían {eur(2 * t1["split"])}: '
               f'en un único pago se ahorra <b>{eur(t1["ahorro_temporada"])}</b>. IVA incluido.</p></div>')
    pq = ''.join(f'<div class="pq reveal"><span class="k">{e(t["corto"])}</span><b>{t["partidos_temporada"]}</b><span>partidos mínimos por temporada</span><i>{eur(t["split"])} el split</i></div>' for t in P['turnos'])
    pq = f'<div class="porque"><p class="lead">{e(P["por_que"])}</p><div class="pqs">{pq}</div></div>'
    # Presi, 20/12/2026: colores y etiqueta (precio exclusivo de apertura / última plaza).
    abiertas = plazas_abiertas()
    C = L['comparativa']
    # Presi, 20/12/2026: «debe ser mucho mas llamativa la nuestra … te dejo un ejemplo de klasifica que podrias adaptarlo a nuestros datos».
    LIMITADO = {'Directo', 'Estadísticas', 'Fotos'}
    # Presi, 20/12/2026: «Inspírate en la de klasifica versión móvil»: icono arriba y dato debajo, centrados.
    def otra(a, o):
        ic = '<span class="vs-mid" aria-label="limitado">–</span>' if a in LIMITADO else '<span class="vs-x" aria-label="peor">✕</span>'
        return f'<span class="vs-c">{ic}<span class="vs-otra">{e(o)}</span></span>'
    nv = C.get('visibles', len(C['filas']))
    comp = ''.join(f'<tr{" class=vs-mas" if i >= nv else ""}><th scope="row">{e(a)}{nuevo(a)}</th><td class="vs-pava"><span class="vs-c"><span class="vs-ok">{ico("check")}</span><b>{e(n)}</b></span></td><td>{otra(a, o)}</td></tr>' for i, (a, n, o) in enumerate(C['filas']))
    comp = (f'<div class="vs-caja reveal" data-vs><table class="vs"><thead><tr><th></th><th class="vs-pava vs-cab"><img src="../assets/logo-halcon-opt.png" alt="" width="56" height="56"><span class="vs-marca">LIGA PAVA</span></th>'
            f'<th>Otras ligas</th></tr></thead><tbody>{comp}</tbody><tfoot><tr><th scope="row">Mejor en</th><td class="vs-pava"><b class="vs-tot">{len(C["filas"])}<small>/{len(C["filas"])}</small></b></td>'
            f'<td><b class="vs-tot gris">0<small>/{len(C["filas"])}</small></b></td></tr></tfoot></table>' + (f'<button type="button" class="btn sec vs-ver" aria-expanded="false" data-mas="Ver las {len(C["filas"])} mejoras" data-menos="Ver menos">Ver las {len(C["filas"])} mejoras</button>' if nv < len(C['filas']) else '') + '</div>')
    items = faq_de('¿Cuánto cuesta inscribir a un equipo?', '¿Qué es un split y en qué se diferencia de la temporada?', '¿Cuántos partidos se juegan?', '¿La equipación está incluida?', '¿Cuántos jugadores puede tener un equipo?', '¿Cómo se reserva una plaza?')
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">'
              + cabeza('Liga de fútbol 7 y fútbol 5 · 2026/27', 'Precios.', '', f'Por equipo, no por jugador. IVA incluido. Dos splits por temporada: paga la temporada completa de una vez y ahórrate {eur(TURNO["manana"]["ahorro_temporada"])}.', h='h1', junto=True)
              + f'<div data-precios>{interruptor}{leyenda(sedes=False)}<div class="pts">{tarjetas}</div></div>'
              + f'<p class="nota">Fútbol 7 femenino: mismo precio que el fútbol 7. {e(L["precio"]["equipacion"])}</p>{ejemplo}</div></section>'
              + f'<section><div class="wrap">{cabeza("F7 o F5", "Dos formatos.", "", "Fútbol 7 masculino y femenino juegan con las mismas condiciones; el fútbol 5 cambia.")}{compara("../")}</div></section>'
              + f'<section><div class="wrap">{cabeza("Ahora mismo", "Plazas", "para enero.", e(P["abiertas"]["completo"]))}<div class="tarjetas">{abiertas}</div></div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("Compara", "Más liga", "por menos.", "Frente a otras ligas de fútbol 7 de Barcelona.")}{comp}'
              + '<p class="nota">Precios públicos por equipo, IVA incluido, temporada 2026-27.</p></div></section>'
              + f'<section><div class="wrap">{cabeza("Incluido", "Qué pagas.", "", e(L["precio"]["equipacion"]))}{incluye()}</div></section>'
              + faq_bloque(items, '../'))
    pagina('precios/', 'Precio de una liga de fútbol 7 y fútbol 5 en Barcelona · por equipo · La Liga Pava',
           f"Fútbol 7: {eur(_m['temporada'])} la temporada de mañana y {eur(_t['temporada'])} de tarde en un único pago (−{eur(_m['ahorro_temporada'])}), o {eur(_m['split'])} y {eur(_t['split'])} por split. Fútbol 5: {eur(_f['temporada'])} o {eur(_f['split'])} por split. Por equipo, IVA incluido.",
           cuerpo, [faq_schema(items)] + [{'@context': 'https://schema.org', '@type': 'Offer', 'name': t['nombre'], 'price': t['split'], 'priceCurrency': 'EUR',
                                           'description': f"Precio por equipo y split ({t['horario']}, {t['partidos_split']} partidos garantizados); temporada completa en un único pago {t['temporada']} € ({t['partidos_temporada']} partidos, {t['ahorro_temporada']} € menos que dos splits), IVA incluido.",
                                           'offeredBy': {'@id': URL + '/#liga'}} for t in P['turnos']], activo='precios/', migas=[('Precios', 'precios/')])


# ---------- Eventos: liga, Copa Pava y F7 World Cup (presi, 19/12/2026: «los eventos tambien son interesantes que podria ser,
# liga, copa pava y f7cup world internacional (puedes coger fotos reales como hace tiki taka de premios y demas y del mundial,
# esta todo en nuestro facebook)»). Fotos de los álbumes de la página de Facebook (solo lectura), sin recortar caras.
EV_FOTOS = {
    # Sin la marca de agua de la liga (rellenada, sin recortar) y sin la foto del presi con la bengala (presi, 19/12/2026:
    # «de las fotos intenta que no salga la marca de agua de la liga pava, quita tambien la mia del presi levantando la vengala»)
    'copa': [('final-copa-t4-018.jpg', 1600, 1066, 'Un equipo levanta la Copa Pava en la final de la T4, 17/05/2026'),
             ('final-recopa-t4-052.jpg', 1600, 1066, 'Mamitongas FC con sus medallas y su bandera en la final de la Recopa Pava T4'),
             ('final-copa-t4-151.jpg', 1600, 1066, 'Equipo campeón con el trofeo en la final de la Copa Pava T4'),
             ('final-recopa-t4-113.jpg', 1280, 1600, 'Jugador con el trofeo de la Recopa Pava T4, 12/07/2026'),
             ('final-copa-t4-058.jpg', 1600, 1066, 'Equipo con sus medallas en la final de la Copa Pava T4'),
             ('final-recopa-t4-116.jpg', 1600, 1066, 'Campeones de la Recopa Pava T4 con sus medallas')],
    # Presi, 20/12/2026: «te dejo más imágenes por si podemos evitar que se repitan algunas». La gala ya no repite las fotos
    # de la galería de la Copa de Eventos: se quedan las 2 propias y entran 4 de campeones de liga 2025-2026.
    'premios': [('final-copa-t4-020.jpg', 1600, 1066, 'Equipo campeón con la Copa Pava T4'),
                ('liga-medallas-staff.jpg', 1066, 1600, 'El staff de La Liga Pava prepara las medallas de Campeón Liga Pava 2025-2026'),
                ('liga-manteo.jpg', 1600, 1066, 'Los campeones mantean a un compañero tras recibir las medallas'),
                ('final-recopa-t4-114.jpg', 1600, 1066, 'Entrega del trofeo de la Recopa Pava T4'),
                ('liga-campeones-medallas.jpg', 1600, 1066, 'Cuatro jugadores con la medalla de Campeón Liga Pava 2025-2026')],
    'equipos': [(f't4-dom-29marzo-{n:03d}.jpg', 1600, 1066, 'Foto de equipo en La Pava Stadium, Temporada 4') for n in (21, 23, 25, 22, 24, 26, 27, 28, 20)],
    'mundial': [('mundial-016.jpg', 1200, 1600, 'Dos medallas de la F7 World Cup Barcelona 2026 sobre el césped'),
                ('mundial-013.jpg', 1200, 1600, 'Trofeo de campeones de la F7 World Cup Barcelona, Mundial de Selecciones 2026'),
                ('mundial-032.jpg', 1200, 1600, 'Jugador con el trofeo de la F7 World Cup Barcelona 2026'),
                # Presi, 20/12/2026: fuera las 2 de Argentina; fotos de la Selección Catalana (equipación amarilla y roja, salida al campo).
                ('mundial-catalunya-equipo.jpg', 1600, 1066, 'La Selección Catalana de Fútbol 7 con la senyera en la F7 World Cup Barcelona 2026'),
                ('mundial-catalunya-salida.jpg', 1600, 1066, 'La Selección Catalana sale al campo bajo el arco de la F7 World Cup Barcelona 2026'),
                ('mundial-565.jpg', 1600, 1066, 'Jugadores en la F7 World Cup 2026')],
}


# Pies de foto cortos, en píldora (presi, 20/12/2026: «pequeño pie de foto minimalista y que las fotos encajen … no que quede
# descolgada alguna foto», con TikiTaka móvil de referencia).
PIE_FOTO = {'final-copa-t4-018.jpg': 'Levantando la Copa', 'final-recopa-t4-052.jpg': 'Mamitongas FC', 'final-copa-t4-151.jpg': 'Con el trofeo',
            'final-recopa-t4-113.jpg': 'El trofeo de la Recopa', 'final-copa-t4-058.jpg': 'Medallas al cuello', 'final-recopa-t4-116.jpg': 'Campeones de la Recopa',
            'final-copa-t4-020.jpg': 'Campeones de la Copa', 'final-recopa-t4-114.jpg': 'La entrega', 'liga-campeones-equipo.jpg': 'Campeones de liga', 'liga-medallas-staff.jpg': 'Las medallas', 'liga-manteo.jpg': 'El manteo', 'liga-campeones-medallas.jpg': 'Campeones 2025-2026', 'mundial-016.jpg': 'Las medallas',
            'mundial-013.jpg': 'El trofeo', 'mundial-032.jpg': 'Campeón', 'mundial-catalunya-equipo.jpg': 'La Selección Catalana',
            'mundial-catalunya-salida.jpg': 'Salida al campo', 'mundial-565.jpg': 'En juego'}


def mosaico(items, movil=1.4, pc=3.2, cls=''):
    """Filas justificadas: en cada fila las fotos tienen la misma altura y llenan el ancho, sin recortar (no se corta ninguna
    cara) y sin huecos. items: (src, ancho, alto, alt, pie). movil/pc: suma de proporciones a partir de la que se cierra una fila."""
    def filas(obj):
        rs, cur, sm = [], [], 0
        for it in items:
            cur.append(it); sm += it[1] / it[2]
            if sm >= obj:
                rs.append(cur); cur, sm = [], 0
        if cur:
            if rs and sm < obj * 0.6:
                rs[-1] += cur
            else:
                rs.append(cur)
        return rs

    def html(obj, v):
        return f'<div class="mos {v} {cls}">' + ''.join('<div class="mos-f">' + ''.join(
            f'<figure style="flex:{w / h:.4f} 1 0"><img src="{src}" alt="{e(a)}" width="{w}" height="{h}" loading="lazy">'
            + (f'<figcaption>{e(p)}</figcaption>' if p else '') + '</figure>' for src, w, h, a, p in r) + '</div>' for r in filas(obj)) + '</div>'
    return html(movil, 'm-movil') + html(pc, 'm-pc')


def galeria(clave, b, cls='ev-galeria', n=None, pc=3.2):
    car = 'equipos-t4' if clave == 'equipos' else 'eventos'
    return mosaico([(f'{b}assets/{car}/{f}', w, h, a, PIE_FOTO.get(f, '')) for f, w, h, a in EV_FOTOS[clave][:n]], pc=pc, cls=cls)


EV_ICO = {'Qué es': 'balon', 'Quién juega': 'escudo', 'Formato': 'copa', 'Premio': 'trofeo', 'Inscripción': 'ticket'}  # presi, 21/12/2026: «algo mas de iconos minimalistas»


# Google exige fecha de inicio en cada evento. Presi, 28/12/2026: «la copa empieza 11 abril hasta 2 mayo 2027 // mundial 27 agosto a 29 agosto».
EV_FECHAS = {'liga': {'startDate': '2026-09-13'}, 'copa': {'startDate': '2027-04-11', 'endDate': '2027-05-02'}, 'mundial': {'startDate': '2027-08-27', 'endDate': '2027-08-29'}}


def eventos():
    b = '../'
    g = L['gala']
    pv = {x[0]: x for x in g['premios_valor']}
    val = g['valores']
    f7 = next(c for c in L['competiciones'] if c['id'] == 'futbol-7')
    # Presi, 21/12/2026: «Tanto en la liga como en la f7 mundial metería la misma línea de premios como en la copa: Liga: invierno 10% dto
    # (hasta 98€) y campeón liga hasta 60% (dependiendo si es superliga, oro y si acumula o no). F7 world Cup: inscripción próximo año
    # mundial + viaje/estancia incluido en la siguiente sede anual».
    premio_linea = lambda items: '<div class="hechos copa-premios">' + ''.join(f'<div><small>{ico("trofeo")} {k}</small><b>{e(v)}</b></div>' for k, v in items) + '</div>'
    filas = [('Qué es', 'La liga regular: un partido a la semana', 'El torneo del KO, en dos categorías: Oro y Plata', 'El mundial de fútbol 7 en Barcelona, con clubes y selecciones'),
             ('Cuándo', 'De septiembre a marzo, en 2 splits', L['eventos']['copa_cuando'], L['eventos']['mundial_cuando'] + ', en Barcelona'),
             ('Quién juega', f'Los {len(EQ["equipos"]) or T["equipos"]} equipos en competición', 'Los equipos de fútbol 7 de la liga', 'El campeón de la Copa Oro y la Selección Catalana Amateur F7'),
             ('Formato', 'Todos contra todos · 3 puntos por victoria', 'Eliminatorias con faltas acumuladas y shootout', 'Torneo internacional, retransmitido por La Pava Media'),
             ('Premio', f'Superliga: el Nacional F7 ({valor_txt("Campeón de la Superliga")}) y 50 % al subcampeón · Liga Oro: 10 % y ascenso', f'Copa Oro: el Mundial ({valor_txt("Campeón de la Copa Oro")}) · Copa Plata: equipación ({valor_txt("Campeón de la Copa Plata")})', 'Trofeo, medallas y el próximo mundial: inscripción, viaje y estancia'),
             ('Inscripción', f'Por equipo, desde {eur(TURNO["f5"]["split"])} el split', 'Incluida en la liga', 'Por invitación, en representación de La Liga Pava')]
    # Presi, 20/12/2026: tabla de eventos con colores como las de F7/F5 y deslizante en móvil.
    cols = [('Liga Pava', 'Septiembre – marzo', 'ev-liga', '#liga'), ('Copa Pava', '11 abril – 2 mayo', 'ev-copa', '#copa-pava'), ('F7 World Cup', '27 – 29 agosto', 'ev-mundial', '#f7-world-cup')]
    tabla = '<div class="formatos ev-cols desliza">' + ''.join(
        f'<div class="formato reveal {cls}"><span class="k">{e(cuando)}</span><h3>{e(nom)}</h3><dl class="pt-filas">'
        + ''.join(f'<div><dt>{ico(EV_ICO.get(f[0], "check"))}{e(f[0])}</dt><dd>{e(f[i + 1])}</dd></div>' for f in filas if f[0] != 'Cuándo')
        + f'</dl><div class="formato-bt"><a class="btn sec" href="{ancla}">Ver {e(nom)}</a></div></div>' for i, (nom, cuando, cls, ancla) in [(k, cols[k]) for k in (1, 2, 0)]) + '</div>'   # en Copas, primero las dos copas
    logos = ''.join(f'<a href="{b}ligas/{c["id"]}/">{logo_comp(c, b, 150)}</a>' for c in L['competiciones'])
    liga = (f'<article class="ev reveal" id="liga"><div class="ev-txt"><span class="k">Temporada · septiembre a marzo</span><h2>Liga <span class="nar">Pava</span></h2>'
            f'<p class="lead">{e(L["propuesta"]["frase"])}</p>'
            + hechos([('Cuándo', 'Sept. – marzo'), ('Equipos', len(EQ['equipos']) or T['equipos']), ('Sedes', '2 sedes, 3 campos'), ('Mínimo por temporada', f'{TURNO["manana"]["partidos_temporada"]}–{TURNO["tarde"]["partidos_temporada"]} partidos')])
            # Presi, 29/12/2026: «Mejórame las zonas de premios de la liga comparado con el mundial... está más saturado la liga»:
            # un premio grande, tres filas cortas y la letra pequeña plegada.
            + f'<div class="pr-liga"><div class="pr-top">{ico("trofeo")}<div><small>Campeón Superliga</small><b>Nacional F7 en Toledo</b><span>Valorado en {valor_txt("Campeón de la Superliga")}</span></div></div>'
            + ''.join(f'<div class="pr-fila"><span>{k}</span><b>{v}</b></div>' for k, v in (('Subcampeón Superliga', '50 % dto.'), ('Campeón Liga Oro', '10 % dto. y ascenso'), ('Campeón de invierno', '10 % dto.')))
            + '</div><details class="pr-mas"><summary>Condiciones de los premios</summary><ul><li>Nacional F7: del 18 al 20 de junio de 2027. Incluye la inscripción del equipo; el viaje y la estancia van aparte.</li>'
            '<li>Los campeones de las dos Superligas se juegan la plaza en un playoff. El subcampeón es quien lo pierde.</li>'
            '<li>Si el ganador no puede ir, la plaza pasa al subcampeón o a los segundos clasificados.</li>'
            '<li>Los descuentos se aplican sobre el primer split de la próxima temporada.</li></ul></details>'
            + f'<div class="medios"><a class="btn" href="{b}ligas/">Ver las ligas</a><a class="btn sec" href="{b}jornadas/">Clasificación</a></div></div>'
            f'<div class="ev-logos">{logos}</div></article>')
    copa = (f'<article class="ev reveal" id="copa-pava"><div class="ev-txt"><span class="k">11 abril – 2 mayo 2027 · al cierre de la liga</span><h2>Copa <span class="nar">Pava</span></h2>'
            f'<p class="lead">El torneo de copa de La Liga Pava, con reglas propias: faltas acumuladas por parte y, desde la sexta, shootout desde el centro del campo.</p>'
            + hechos([('Cuándo', '11 abril – 2 mayo'), ('Categorías', 'Oro y Plata')])
            + '<div class="hechos copa-premios">' + ''.join(f'<div><small>{ico("trofeo")} Campeón {k}</small><b>{e(pv["Campeón de la " + k][1])}</b><small class="pr-val">Valor: {valor_txt("Campeón de la " + k)}</small></div>' for k in ('Copa Oro', 'Copa Plata')) + '</div>'
            + f'<p class="nota">Última edición: final de la Copa Pava T4 el 17/05/2026 y final de la Recopa Pava T4 el 12/07/2026.</p>'
            f'<div class="medios"><a class="btn" href="{b}normativa/#copa">Normas de la Copa</a><a class="btn sec" href="{b}gala/">Premios</a></div></div>'
            f'{galeria("copa", b, pc=2.4)}</article>')
    mundial = (f'<article class="ev reveal" id="f7-world-cup"><div class="ev-txt"><div class="ev-cab"><img class="ev-escudo" src="{b}assets/logos/f7-cup.jpg" alt="Logo F7 Cup Internacional" width="100" height="100" loading="lazy">'
               f'<div><span class="k">27 – 29 agosto 2027</span><h2>F7 World <span class="nar">Cup</span></h2></div></div>'
               f'<p class="lead">El mundial de fútbol 7 de Barcelona: clubes y selecciones de todo el mundo. La Liga Pava lleva a su campeón de la Copa Oro y a la Selección Catalana Amateur F7, con jugadores observados en la propia liga.</p>'
               + hechos([('Cuándo', '27 – 29 agosto'), ('Dónde', 'Barcelona'), ('Quién va', 'Campeón Copa Oro'), ('Valor', valor_txt('Campeón de la Copa Oro').capitalize())])
               + premio_linea([('Campeón del mundial', 'Inscripción gratis'), ('Todo incluido', 'Viaje y estancia')])
               + f'<p class="nota">{e(pv["Campeón de la Copa Oro"][2])} Solo para fútbol 7.</p>'
               f'<div class="medios"><a class="btn" href="https://www.instagram.com/p/DZvREtjDqKN/" rel="noopener">Ver en Instagram</a><a class="btn sec" href="{L["redes"]["youtube"]}" rel="noopener">Vídeos en YouTube</a></div></div>'
               f'{galeria("mundial", b, pc=2.4)}</article>')
    items = faq_de('¿Qué es la Gala Pava?', '¿Cuántos partidos se juegan?', '¿Cómo se reserva una plaza?')
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">'
              + cabeza('Copa Pava y Mundial F7 · 2026/27', 'Copas.', '', 'Dos copas para acabar la temporada: la Copa Pava, del 11 de abril al 2 de mayo, y la F7 World Cup, del 27 al 29 de agosto, como premio final.', h='h1')
              + f'<div class="ev-salto"><a href="#copa-pava">Copa Pava</a><a href="#f7-world-cup">F7 World Cup</a><a href="#liga">Liga Pava</a></div>'
              + tabla + '</div></section>'
              + f'<section class="claro"><div class="wrap">{copa}</div></section><section><div class="wrap">{mundial}</div></section>'
              + f'<section class="claro"><div class="wrap">{liga}</div></section>' + faq_bloque(items, b))
    pagina('copas/', 'Copa Pava y F7 World Cup: copas de fútbol 7 · La Liga Pava',
           'Las copas de La Liga Pava: Copa Pava (Oro y Plata), del 11 de abril al 2 de mayo, y F7 World Cup de Barcelona, del 27 al 29 de agosto de 2027.',
           cuerpo, [faq_schema(items)] + [{'@context': 'https://schema.org', '@type': 'SportsEvent', 'name': n, 'sport': 'Fútbol 7', 'description': d, 'organizer': {'@id': URL + '/#liga'},
                                            'image': [URL + '/assets/eventos/' + x[0] for x in EV_FOTOS.get(k, [])][:3] or [URL + '/assets/og-liga-pava-logo.jpg'],
                                            'location': {'@type': 'Place', 'name': lugar, 'address': {'@type': 'PostalAddress', 'addressRegion': 'Barcelona', 'addressCountry': 'ES'}},
                                            'eventStatus': 'https://schema.org/EventScheduled', **EV_FECHAS[k]}
                                           for k, n, d, lugar in [('liga', 'Liga Pava · Temporada 5', 'Liga de fútbol 7 y fútbol 5 de septiembre a marzo, en dos splits.', 'Castelldefels y Sant Boi de Llobregat'),
                                                               ('copa', 'Copa Pava', 'Torneo de copa de La Liga Pava en categorías Oro y Plata.', 'Castelldefels y Sant Boi de Llobregat'),
                                                               ('mundial', 'F7 World Cup Barcelona', 'Mundial de fútbol 7 en Barcelona, del 27 al 29 de agosto; el campeón de la Copa Oro de La Liga Pava está invitado.', 'Barcelona')] if k in EV_FECHAS],
           activo='copas/', migas=[('Copas', 'copas/')])


DIAS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']


def en_sede(x, s):
    txt = x.get('sede_texto') or ''
    return x.get('sede') == s['id'] or s['nombre'] in txt or s['ciudad'].split(' de ')[0] in txt


def fotos_recientes(s, b):
    """4 fotos de la última jornada con fotos de esta sede (presi, 19/12/2026: «de cada campo tambien podrias poner 4 fotos de las
    jornadas de esta temporada, las ultimas que asi queda más reciente todo»). Se renueva sola con cada sincronización."""
    for j in reversed(J):
        f = (j.get('fotos') or {}).get(s['id'])
        if f and f.get('fotos'):
            fecha = '/'.join(reversed(j['fecha'].split('-')))
            return (cabeza(f'Temporada {j["temporada"]} · jornada {j["jornada"]}', 'Lo último', 'en este campo.', f'Fotos del {fecha}.')
                    + mosaico([(b + x, 1280, 853, f'Jornada {j["jornada"]} en {s["nombre"]}', '') for x in f['fotos'][:4]], movil=2.9, pc=4.4)
                    + f'<div class="medios"><a class="btn sec" href="{b}jornadas/t{j["temporada"]}-jornada-{j["jornada"]}/">Ver la jornada</a>'
                    f'<a class="btn sec" href="{f["album"]}" rel="noopener">Álbum completo ({f["n"]} fotos)</a></div>')
    return ''


# Colores de nivel en toda la web (presi, 20/12/2026: «superliga sea naranja intenso y el oro de color dorado, porque que el oro
# sea plata en niveles.. no tiene sentido. Piénsalo en general de la web»).
NIVEL_TXT = {'super': 'Superliga', 'oro': 'Oro', 'fem': 'Femenina', 'f5': 'Fútbol 5'}
NIVEL_PT = {'super': 3, 'oro': 2}


def nivel_de(c, x):
    if c['id'] == 'futbol-5':
        return 'f5'
    if 'femenino' in c['id']:
        return 'fem'
    return 'super' if x['nombre'].startswith('Superliga') else 'oro'


def puntos_nivel(n):
    return ('<span class="lv-pt" aria-hidden="true">' + ''.join(f'<i class="{"on" if k < NIVEL_PT[n] else ""}"></i>' for k in range(3)) + '</span>') if n in NIVEL_PT else ''


def campo_de(sd, c, x):
    """Campo de la sede donde juega la liga; None si la sede tiene un solo campo (presi, 21/12/2026: «en el 2 es el femenino»)."""
    if sd.get('campos', 1) < 2:
        return None
    return sd.get('campo_de_nivel', {}).get(nivel_de(c, x), 1)


def horario_semanal(s):
    """Horario semanal por días y nivel, como TikiTaka (presi, 20/12/2026: «Los horarios de la sede podrías ponerlo así y dividir
    por nivel»). Cada franja lleva a la reserva."""
    por_dia = {d: [] for d in DIAS}
    for c in L['competiciones']:
        for x in c['ligas']:
            if en_sede(x, s):
                por_dia[x['dia']].append((c, x))
    todas = [cx for d in DIAS for cx in por_dia[d]]
    niveles = sorted(unicos(nivel_de(c, x) for c, x in todas), key=['super', 'oro', 'fem', 'f5'].index)
    n_eq = {}
    for x in EQ['equipos']:
        n_eq[x.get('liga')] = n_eq.get(x.get('liga'), 0) + 1
    filtro = ('<div class="hw-filtro"><div class="hw-pills" role="group" aria-label="Filtrar por nivel"><button type="button" aria-pressed="true" data-fn="">Todos</button>'
              + ''.join(f'<button type="button" aria-pressed="false" data-fn="{n}" class="lv-{n}"><i></i>{NIVEL_TXT[n]}</button>' for n in niveles)
              + f'</div><span class="hw-n" data-hw-n>{len(todas)} ligas</span></div>') if len(niveles) > 1 else ''
    dias = ''
    for d in DIAS:
        xs = sorted(por_dia[d], key=lambda cx: (campo_de(s, *cx) or 0, cx[1]['horario'], ['super', 'oro', 'fem', 'f5'].index(nivel_de(*cx))))
        if not xs:
            continue
        tarj = ''
        for c, x in xs:
            n = nivel_de(c, x)
            fmt = 'Fútbol 5' if n == 'f5' else 'Fútbol 7 femenino' if n == 'fem' else 'Fútbol 7'
            eq = n_eq.get(x['nombre'])
            pie = f'{eq} equipos' if eq and not x.get('nueva') else (x.get('estado') or (f'{x["plazas"]} plazas' if x.get('plazas') else ''))
            cp = campo_de(s, c, x)
            pie = ' · '.join(p for p in (f'Campo {cp}' if cp else '', pie) if p)
            tarj += (f'<a class="hw-c lv-{n}" data-n="{n}" href="{L["contacto"]["prereserva"]}" rel="noopener"><span class="hw-lv">{NIVEL_TXT[n]}{puntos_nivel(n)}</span>'
                     f'<b class="hw-h">{e(x["horario"].replace(" h", "").replace("–", "-"))}</b><span class="hw-f"><i></i><span>{fmt}{"" if n == "f5" else " · " + TURNO_TXT[turno_de(x)]}</span></span>'
                     + (f'<small>{e(pie)}</small>' if pie else '') + '</a>')
        dias += f'<div class="hw-dia"><div class="hw-dcab"><h3>{e(d)}</h3><span data-hw-dn>{len(xs)} {"liga" if len(xs) == 1 else "ligas"}</span></div><div class="hw-grid">{tarj}</div></div>'
    return f'<div class="hw" data-hw>{filtro}{dias}</div>'


def equipos_sede(s, b):
    ligas = {}
    for x in EQ['equipos']:
        if x.get('sede') == s['id']:
            ligas.setdefault(x['liga'], []).append(x)
    if not ligas:
        return ''
    return ''.join(f'<div class="eq-sede"><span class="k">{e(n)} · {len(xs)} equipos</span><div class="escudos">'
                   + ''.join(f'<a href="{url_eq(x["nombre"])}"{FUERA} title="{e(x["nombre"])} en Klasifica">{escudo(x["escudo"], 40)}</a>' for x in xs if x.get('escudo')) + '</div></div>'
                   for n, xs in ligas.items())


def horario_sedes(b):
    """Horario de cada sede con su foto y los días que se juega, una al lado de la otra (presi, 21/12/2026: «que aparezca una foto
    del estadio con los dias disponibles y comparado con la otra sede, sin la necesidad de filtro»)."""
    out = ''
    for sd in L['sedes']:
        # Sólo los días que se juega en esta sede (presi, 21/12/2026: «del campo de constanti podrias quitar mart-mierc»).
        dias = [d for d in DIAS if any(x['dia'] == d and en_sede(x, sd) for c in L['competiciones'] for x in c['ligas'])]
        cols = ''
        for d in dias:
            ls = sorted([(c, x) for c in L['competiciones'] for x in c['ligas'] if x['dia'] == d and en_sede(x, sd)], key=lambda cx: cx[1]['horario'])
            ls.sort(key=lambda cx: campo_de(sd, *cx) or 0)
            vistos, items, cp_ant = set(), '', None
            for c, x in ls:
                k = (turno_de(x), x['horario'], c['id'], nivel_de(c, x))
                if k in vistos:
                    continue
                vistos.add(k)
                cp = campo_de(sd, c, x)
                if cp and cp != cp_ant:
                    items += f'<span class="hs-campo">Campo {cp}</span>'
                    cp_ant = cp
                fmt = 'F5' if c['id'] == 'futbol-5' else ('F7 fem.' if 'femenino' in c['id'] else 'F7')
                fmt = NIVEL_TXT[nivel_de(c, x)] if nivel_de(c, x) in ('super', 'oro') else fmt
                if x.get('campos', 1) > 1:  # presi, 21/12/2026: «los miercoles hay 2 campos» (fútbol 5)
                    fmt += f" · {x['campos']} campos"
                items += f'<span class="hs lv-{nivel_de(c, x)}"><b>{e(x["horario"].replace(":00", "").replace(" h", "h"))}</b>{fmt}</span>'
            cols += f'<div class="hsd-d{"" if items else " vacio"}"><span class="k">{e(d[:3])}</span>{items or "<span class=\"hs-no\">—</span>"}</div>'
        campos = f"{sd['campos']} {'campo' if sd['campos'] == 1 else 'campos'}"
        out += (f'<a class="hsd-c reveal s-{sd["id"]}" href="{b}sedes/{sd["id"]}/"><img class="hsd-fondo" src="{b}{sd.get("foto_horario") or sd["foto"]}" alt="" width="2048" height="1365" loading="lazy"><div class="hsd-foto">'
                f'<div><b>{e(sd["nombre"])}</b><small>{e(sd["ciudad"])} · {campos}</small></div></div><div class="hsd-dias" style="--n:{len(dias)}">{cols}</div></a>')
    return f'<div class="hsd">{out}</div>'


def sedes():
    tarj = ''.join(tarjeta_sede(s, f'{s["id"]}/', '../' + s['foto'], 'Ligas y cómo llegar') for s in L['sedes'])
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">' + cabeza('Campos de fútbol 7 · Castelldefels y Sant Boi', 'Sedes.', '', '2 sedes y 3 campos, siempre en césped artificial.', h='h1', junto=True)
              + mapa_sedes('../') + f'<div class="tarjetas" style="margin-top:14px">{tarj}</div>'
              + f'<h2 class="mini" style="margin:44px 0 18px">Horarios por sede</h2>{horario_sedes("../")}'
              + ('<div class="medios"><a class="btn sec" href="../liga-futbol-7-barcelona/">¿Venís de Barcelona?</a>' + (f'<a class="btn sec" href="../{RUTA_ZONA}">¿De Viladecans, El Prat o Cornellà?</a>' if ZONA else '') + '</div>' if BCN else '') + '</div></section>')
    pagina('sedes/', 'Campos de fútbol 7 en Castelldefels y Sant Boi · Sedes de La Liga Pava', 'Dónde se juega La Liga Pava: La Pava Stadium en Castelldefels (1 campo) y el Constantí Miranda en Sant Boi de Llobregat (2 campos).',
           cuerpo, activo='sedes/', migas=[('Sedes', 'sedes/')])
    norma_formato = '2 × 25 min'
    for s in L['sedes']:
        b = '../../'
        ruta = f'sedes/{s["id"]}/'
        campos = f"{s['campos']} {'campo' if s['campos'] == 1 else 'campos'}"
        comps = [c['nombre'] for c in L['competiciones'] if any(en_sede(x, s) for x in c['ligas'])]
        otras = ''.join(tarjeta_sede(o, f'{b}sedes/{o["id"]}/', b + o['foto'], 'Ver la sede') for o in L['sedes'] if o['id'] != s['id'])
        eqs = equipos_sede(s, b)
        cuerpo = (f'<section style="padding-top:10px"><div class="wrap"><div class="sede-hero">'
                  f'<div><h1 class="h1-ey"><span class="eyebrow">Liga de fútbol 7 en {e(s["ciudad"].replace(" de Llobregat", ""))} · {campos}</span> {e(s["nombre"])}<span class="g">.</span></h1>'
                  f'<p class="lead">{e(s["texto"])}</p><div class="acciones"><a class="btn" href="{L["contacto"]["prereserva"]}">Reservar plaza aquí</a>'
                  f'<a class="btn sec" href="{s["mapa"]}" rel="noopener">Cómo llegar</a></div></div>'
                  f'<img src="{b}{s["foto"]}" alt="{e(s["nombre"])}, {e(s["ciudad"])}" width="1100" height="619"></div>'
                  + '<dl class="datos-sede">' + ''.join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in [('Instalación', s.get('nombre_largo', s['nombre'])), ('Superficie', s['superficie'].capitalize()),
                            ('Campos', campos), ('Partido', norma_formato), ('Ligas', ' · '.join(comps))]) + '</dl>'
                  + (iconos([(ICO_INCLUYE.get(x, 'check'), x, '') for x in s['servicios']]) if s.get('servicios') else '')
                  + '</div></section>'
                  + f'<section class="claro"><div class="wrap">{cabeza("Horario semanal", "Elige tu día", "y tu nivel.", "Cada liga juega siempre el mismo día y en su nivel. Pulsa una franja para reservar plaza.")}{horario_semanal(s)}</div></section>'
                  + (f'<section><div class="wrap">{cabeza("Temporada 5", "Equipos", "que juegan aquí.", "Datos de Klasifica.")}{eqs}'
                     f'<div class="medios"><a class="btn sec" href="{b}jornadas/">Clasificación y resultados</a></div></div></section>' if eqs else '')
                  + (f'<section class="claro"><div class="wrap">{fotos_recientes(s, b)}</div></section>' if fotos_recientes(s, b) else '')
                  + (f'<section><div class="wrap">{cabeza("En el campo", "Así se juega", "aquí.", "Equipos de la temporada pasada en La Pava Stadium.")}{galeria("equipos", b, "fotos-mosaico", 6)}</div></section>' if s['id'] == 'la-pava-stadium' else '')
                  + f'<section{" class=claro" if s["id"] == "la-pava-stadium" else ""}><div class="wrap">{cabeza("Mapa", "Dónde está.", "", "Las dos sedes en el mapa.")}{mapa_sedes(b, foco=s["id"])}</div></section>'
                  + f'<section{"" if s["id"] == "la-pava-stadium" else " class=claro"}><div class="wrap">{cabeza("Otras sedes", "También", "jugamos en…")}<div class="tarjetas">{otras}</div></div></section>')
        pagina(ruta, f"Liga de fútbol 7 en {s['ciudad']} · {s['nombre']} · La Liga Pava", DESC_SEDE[s['id']],
               cuerpo, [{'@context': 'https://schema.org', '@type': 'SportsActivityLocation', 'name': s.get('nombre_largo', s['nombre']), 'hasMap': s['mapa'], 'description': s['texto'],
                         'address': {'@type': 'PostalAddress', 'addressLocality': s['ciudad'], 'addressRegion': 'Barcelona', 'addressCountry': 'ES'},
                         **({'geo': {'@type': 'GeoCoordinates', 'latitude': s['lat'], 'longitude': s['lng']}} if s.get('lat') else {})}],
               activo='sedes/', migas=[('Sedes', 'sedes/'), (s['nombre'], ruta)])


def barcelona():
    """Página para equipos de Barcelona (presi, 25/12/2026: «Prepárala y así luego veo si la publicamos»). No dice que se juegue en
    Barcelona ciudad. Se publica poniendo pagina_barcelona.publicada a true en datos/liga.json."""
    D = L['pagina_barcelona']
    b = '../'
    llegar = equipo = ''
    X = D.get('propuesta')
    if X and (BORRADOR or X['publicada']):
        D = {**D, 'lead': X['lead'], 'descripcion': X['descripcion']}
        q = X['equipo']
        equipo = (f'<section><div class="wrap"><div class="vk reveal"><img class="vk-f" src="{b}{q["foto"]}" alt="{e(q["alt"])}" loading="lazy" width="1000" height="879"><div>'
                  f'<span class="eyebrow">Ya juegan aquí</span><h2>De Barcelona y Terrassa, <span class="g">cada domingo.</span></h2>'
                  f'<div class="vk-e"><img src="{b}{q["escudo"]}" alt="" width="44" height="44" loading="lazy"><b>{e(q["nombre"])}</b></div>'
                  + ''.join(f'<p>{e(t)}</p>' for t in q['texto']) + f'<p class="vk-t">{e(q["motivos_t"])}</p><ul class="vk-m">'
                  + ''.join(f'<li>{ico(i)}{e(t)}</li>' for i, t in q['motivos']) + '</ul></div></div></div></section>')
    for s in L['sedes']:
        v = D['llegar'][s['id']]
        llegar += (f'<div class="tarjeta reveal s-{s["id"]}"><img class="foto" src="{b}{s["foto"]}" alt="{e(s["nombre"])}, {e(s["ciudad"])}" loading="lazy" width="1100" height="619">'
                   f'<span class="k sede-tag s-{s["id"]}">{e(s["ciudad"])}</span><h3>{e(s["nombre"])}</h3>'
                   f'<ul class="bcn-ll"><li>{ico("pin")}<span><b>En coche</b>{e(v["coche"])}</span></li><li>{ico("multicampo")}<span><b>En transporte público</b>{e(v["publico"])}</span></li>' + ''.join(f'<li>{ico(i)}<span><b>{e(t)}</b>{e(x)}</span></li>' for i, t, x in D["servicios"]) + '</ul>'
                   f'<div class="medios"><a class="btn sec" href="{s["mapa"]}" rel="noopener">Cómo llegar</a></div></div>')
    items = [(q, a) for q, a in D['faq']] + faq_de('¿Cuánto cuesta inscribir a un equipo?', '¿Qué nivel tiene cada liga?', '¿Puedo apuntarme solo, sin equipo?', '¿Cómo se reserva una plaza?')
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap"><div class="sede-hero bcn-hero"><div><span class="eyebrow">Para equipos de Barcelona</span>'
              f'<h1><span class="nb">Liga de fútbol 7</span><br> <span class="g nb">cerca de Barcelona</span></h1><p class="lead">{e(D["lead"])}</p>'
              f'<div class="acciones"><a class="btn" href="{L["contacto"]["prereserva"]}">Reservar plaza</a><a class="btn sec" href="{b}precios/">Ver precios</a></div></div>'
              f'<img src="{b}{D["foto"]}" alt="{e(D["foto_alt"])}" width="1000" height="1381" fetchpriority="high"></div></div></section>'
              f'<section class="claro"><div class="wrap">{cabeza("Por qué venir", "Vale la pena", "salir de la ciudad.", "Árbitros federados, fotos de cada jornada y todos los partidos narrados en directo.")}{iconos([tuple(x) for x in L["propuesta"]["puntos"]])}</div></section>'
              + equipo +
              f'<section><div class="wrap">{cabeza("Desde la ciudad", "Cómo llegar.", "", "Tiempos aproximados desde la plaça d’Espanya, sin tráfico.")}<div class="tarjetas">{llegar}</div></div></section>'
              f'<section class="claro"><div class="wrap">{cabeza("Ahora mismo", "Plazas", "para enero.", e(L["precios"]["abiertas"]["completo"]))}<div class="tarjetas">{plazas_abiertas()}</div>'
              f'<div class="medios"><a class="btn sec" href="{b}precios/">Todos los precios</a></div></div></section>'
              f'<section><div class="wrap">{cabeza("Días y horas", "Cuándo", "se juega.", "Ahora, los domingos. Los sábados, el fútbol femenino y el fútbol 5 empiezan en septiembre de 2027.")}{horario_sedes(b)}</div></section>'
              + faq_bloque(items, b))
    ruta = 'liga-futbol-7-barcelona/'
    pagina(ruta, 'Liga de fútbol 7 Barcelona: campos a 20 minutos · La Liga Pava', D['descripcion'], cuerpo,
           [faq_schema(items), {'@context': 'https://schema.org', '@type': 'Service', 'name': 'Liga de fútbol 7 amateur para equipos de Barcelona', 'serviceType': 'Liga de fútbol 7',
                                'provider': {'@id': URL + '/#liga'}, 'url': URL + '/' + ruta, 'areaServed': [{'@type': 'City', 'name': 'Barcelona'}, {'@type': 'AdministrativeArea', 'name': 'Baix Llobregat'}]}],
           activo='sedes/', migas=[('Sedes', 'sedes/'), ('Desde Barcelona', ruta)])


def zona():
    """Una sola página para los equipos de los municipios de alrededor (presi, 30/12/2026), con la distancia real desde cada uno.
    Se publica poniendo pagina_zona.publicada a true en datos/liga.json."""
    D = L['pagina_zona']
    b = '../'
    mun = ''
    for n, c, p, t in D['municipios']:
        filas = sorted([('Constantí Miranda', 'Sant Boi', c), ('La Pava Stadium', 'Castelldefels', p)], key=lambda x: x[2][1] * 100 + x[2][0])
        mun += (f'<article class="zn reveal"><h3>{e(n)}</h3>' + ''.join(f'<div class="zn-f"><span><b>{e(x)}</b>{e(y)}</span><span class="zn-m"><b>{z[1]} min</b>{z[0]} km</span></div>' for x, y, z in filas)
                + f'<p>{e(t)}</p></article>')
    items = [(q, a) for q, a in D['faq']] + faq_de('¿Cuánto cuesta inscribir a un equipo?', '¿Qué nivel tiene cada liga?', '¿Puedo apuntarme solo, sin equipo?')
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap"><div class="sede-hero zn-hero"><div><span class="eyebrow">Para equipos del Baix Llobregat y Hospitalet</span>'
              f'<h1>Liga de fútbol 7 <span class="g">cerca de Viladecans, El Prat y Cornellà</span></h1><p class="lead">{e(D["lead"])}</p>'
              f'<div class="acciones"><a class="btn" href="{L["contacto"]["prereserva"]}">Reservar plaza</a><a class="btn sec" href="{b}precios/">Ver precios</a></div></div>'
              f'<img src="{b}{D["foto"]}" alt="{e(D["foto_alt"])}" width="900" height="675" fetchpriority="high"></div></div></section>'
              f'<section class="claro"><div class="wrap">{cabeza("Desde tu municipio", "Lo tenéis", "al lado.", "En coche desde el centro de cada municipio, sin tráfico.")}<div class="zns">{mun}</div><p class="nota">{e(D["otros"])}</p>'
              f'<div class="medios"><a class="btn sec" href="{b}sedes/">Ver los campos</a><a class="btn sec" href="{b}liga-futbol-7-barcelona/">¿Venís de Barcelona?</a></div></div></section>'
              f'<section><div class="wrap">{cabeza("Ahora mismo", "Plazas", "para enero.", e(L["precios"]["abiertas"]["completo"]))}<div class="tarjetas">{plazas_abiertas()}</div></div></section>'
              + faq_bloque(items, b))
    pagina(RUTA_ZONA, 'Liga de fútbol 7: Viladecans, El Prat, Cornellà y Hospitalet', D['descripcion'], cuerpo,
           [faq_schema(items), {'@context': 'https://schema.org', '@type': 'Service', 'name': 'Liga de fútbol 7 amateur para equipos del Baix Llobregat', 'serviceType': 'Liga de fútbol 7',
                                'provider': {'@id': URL + '/#liga'}, 'url': URL + '/' + RUTA_ZONA, 'areaServed': [{'@type': 'City', 'name': m[0]} for m in D['municipios']]}],
           activo='sedes/', migas=[('Sedes', 'sedes/'), ('Viladecans, El Prat y Cornellà', RUTA_ZONA)])


MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()


def fecha_es(iso):
    d = dt.date.fromisoformat(iso)
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


TWITCH_SEDE = {'La Pava Stadium': 'twitch', 'Constantí Miranda': 'twitch2'}


def portada_video(v, base):
    """Portada propia del directo si la hay (datos/youtube.json → "portada"); si no, la miniatura de YouTube.
    Presi, 28/12/2026: «cambiar el post de la web donde salen las jornadas resúmenes, porque así quedará más bonito»."""
    return base + v['portada'] if v.get('portada') else f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg"


def videos_html(j):
    """Directos de YouTube integrados (sin cookies, el reproductor se carga al pulsar) y el canal de Twitch de cada sede."""
    vs = [v for v in j['youtube'] if v.get('id')]
    if not vs:
        return ''
    caj = ''.join(f'<div class="yt-c reveal"><button type="button" class="yt" data-yt="{v["id"]}" aria-label="Ver {e(v["titulo"])}">'
                  f'<img src="{portada_video(v, "../../")}" alt="" loading="lazy" width="480" height="360"><span class="yt-play">{ico("play")}</span></button>'
                  f'<p class="yt-t"><b>{e(v["titulo"])}</b><small>YouTube · jornada {j["jornada"]}</small></p></div>' for v in vs)
    tw = ''.join(f'<a class="btn sec" href="{L["redes"][k]}" rel="noopener">{ico("play")} Twitch · {e(sede)}</a>' for sede, k in TWITCH_SEDE.items())
    return (f'<section><div class="wrap">{cabeza("Directos", "Revive", "la jornada.", "Todos los partidos narrados en directo. Cada domingo, en Twitch; después, en YouTube.")}'
            f'<div class="yts">{caj}</div><div class="medios">{tw}<a class="btn sec" href="{L["redes"]["youtube"]}" rel="noopener">Canal de YouTube</a></div></div></section>')


def instagram_html(j):
    """Publicaciones de Instagram de la jornada como portadas propias, iguales y redondeadas (presi, 21/12/2026: «la posicion más
    armónica de los post de instagram en las cronicas de la jornada como hace mipequeñafabrica, fijate que las pone redondeadas y sin
    esos acabados que sobresalen»). Las portadas las baja generador/portadas_ig.py; al tocar se abre la publicación."""
    f = os.path.join(RAIZ, 'datos', 'instagram-portadas.json')
    ind = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    caj, n = '', 0
    for p in j['instagram']:
        c = (p.get('url') or '').rstrip('/').split('/')[-1]
        if c not in ind or not os.path.exists(os.path.join(PUB, 'assets', 'ig', c + '.jpg')):
            continue
        x, n = ind[c], n + 1
        que = {'video': 'Vídeo', 'carrusel': 'Carrusel'}.get(x['tipo'], 'Publicación')
        # `pos`: encuadre vertical a mano cuando el recorte 4:5 de un reel cortaría una cara
        caj += (f'<a class="ig reveal" href="{p["url"]}" target="_blank" rel="noopener" aria-label="{que} de Instagram: {e(p["titulo"][:90])}">'
                f'<img src="../../assets/ig/{c}.jpg" alt="{e(p["titulo"][:90])}" width="{x["w"]}" height="{x["h"]}" loading="lazy" style="object-position:50% {x.get("pos", 45)}%">'
                + (f'<span class="ig-t">{ico(x["tipo"])}</span>' if x['tipo'] != 'imagen' else '') + '</a>')
    if not n:
        return ''
    return (f'<section class="claro"><div class="wrap">{cabeza("Instagram", "Lo mejor", "de la jornada.", "Goles, resultados y los mejores momentos en @laligapava.")}'
            f'<div class="igs n{n}">{caj}</div></div></section>')


# ---------- Cabecera de cada jornada (presi, 20/12/2026: «el resumen superior … más artístico … goles totales y el recuento fotos … los 3 mvps de esa jornada de cada liga») ----------
def nota_txt(n):
    return f'{n:.1f}'.replace('.', ',')


def resumen_jornada(j, nf):
    jug = [p for l in j['ligas'].values() for p in l['partidos'] if p['estado'] == 'jugado']
    g, np_ = goles(j), len(jug)
    esc = {}
    for p in jug:
        esc.setdefault(p['local'], p.get('escudo_l')); esc.setdefault(p['visitante'], p.get('escudo_v'))
    media = (nota_txt(g / np_) if np_ else '0') + ' por partido'
    tiles = [('balon', 'Goles', g, media, ' jr-gol'), ('camara', 'Fotos', nf or '—', f'en {len(j["fotos"])} sede{"s" if len(j["fotos"]) != 1 else ""}' if nf else 'en camino', ''),
             ('silbato', 'Partidos', np_, f'en {len(j["ligas"])} ligas', '')]
    cifras = ''.join(f'<div class="jr-t{c} reveal">{ico(i)}<b{f' data-cuenta="{n}"' if isinstance(n, int) else ""}>{n}</b><span class="jr-l">{e(t)}</span><small>{e(sub)}</small></div>' for i, t, n, sub, c in tiles)
    top = max(jug, key=lambda p: (p['gl'] + p['gv'], abs(p['gl'] - p['gv'])), default=None)
    pico = ''
    if top:
        pico = (f'<div class="jr-pico reveal"><span class="k">{ico("estrella")} Partido con más goles</span><div>{escudo(top.get("escudo_l"), 30)}<b>{enlace_eq(top["local"])}</b>'
                f'<em>{top["gl"]}<i>-</i>{top["gv"]}</em><b>{enlace_eq(top["visitante"])}</b>{escudo(top.get("escudo_v"), 30)}</div></div>')
    figs = ''
    for liga, l in j['ligas'].items():
        js = (l.get('ideal') or {}).get('jugadores') or []
        if not js:
            continue
        x = max(js, key=lambda y: (y.get('nota', 0), bool(y.get('mvp'))))
        figs += (f'<div class="jr-fig reveal"><span class="k">{e(liga)}</span><div class="jr-fc">{escudo(esc.get(x["equipo"]), 52)}'
                 f'<div><b>{e(x["nombre"])}</b><small>{e(x["equipo"])}</small></div><span class="jr-nota" title="Nota Pava">{nota_txt(x.get("nota", 0))}</span></div>'
                 f'<p>{ico("estrella")}{e(x.get("detalle", ""))}</p></div>')
    if figs:
        figs = f'<div class="jr-figs-cab"><span class="eyebrow">Figuras de la jornada</span><small>La mejor Nota Pava de cada liga</small></div><div class="jr-figs">{figs}</div>'
    return f'<div class="jr"><div class="jr-cifras">{cifras}</div>{pico}{figs}</div>'


def jornadas():
    lista = ''.join(f'<a class="tarjeta reveal" href="t{j["temporada"]}-jornada-{j["jornada"]}/">'
                    + (f'<span class="k">Jornada {j["jornada"]} · {e(otras_jornadas(j))}</span><h3>{fecha_es(j["fecha"]).rsplit(" de ", 1)[0].capitalize()}</h3>' if mixta(j)
                       else f'<span class="k">{fecha_es(j["fecha"])}</span><h3>Jornada {j["jornada"]}</h3>') +
                    f'<p>{n_partidos(j)} partidos · {goles(j)} goles · {sum(v["n"] for v in j["fotos"].values())} fotos</p><span class="flecha">Ver jornada</span></a>' for j in reversed(J))
    clas = tabs('clas', [(n, caja_tabla(tabla_html(t))) for n, t in T['clasificaciones'].items()])
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">'
              + cabeza('Resultados y clasificación · ' + L['temporada_actual']['nombre'], 'Jornadas.', '', 'Resultados, fotos y vídeos. Datos de Klasifica, actualizados después de cada jornada.', h='h1')
              + tabs('jor', [('Jornadas', '<div class="tarjetas">' + lista + '</div>'), ('Clasificación', clas), ('Premios', carrera('../')), ('MVP', mvp_html('../')), ('Balón de Oro', balon_html())]) + '</div></section>')
    pagina('jornadas/', f"Jornadas, resultados y clasificación · {L['temporada_actual']['nombre']} · La Liga Pava",
           'Resultados de cada jornada, clasificación de la Superliga y la Liga Oro, goleadores, fotos y vídeos de La Liga Pava.',
           cuerpo, activo='jornadas/', migas=[('Jornadas', 'jornadas/')])
    for i, j in enumerate(J):
        ruta = f'jornadas/t{j["temporada"]}-jornada-{j["jornada"]}/'
        b = '../../'
        paneles = []
        for sede, f in j['fotos'].items():
            imgs = mosaico([(b + r, 1280, 853, f'Jornada {j["jornada"]} en {SEDES[sede]["nombre"]}', '') for r in f['fotos']], movil=2.9, pc=4.4)
            paneles.append((SEDES[sede]['nombre'], f'{imgs}<div class="medios"><a class="btn sec" href="{f["album"]}" rel="noopener">{ico("camara")} Las {f["n"]} fotos en Facebook</a></div>'))
        fotos = tabs(f'fot{j["jornada"]}', paneles) if paneles else ''
        med = videos_html(j) + instagram_html(j)
        mvp = ''  # el MVP va en cada partido y el 7 ideal en cada liga (presi, 19/12/2026: «la jornada no se actualiza el mvp, sale siempre el mismo»)
        ant = f'<a class="btn sec" href="../t{J[i - 1]["temporada"]}-jornada-{J[i - 1]["jornada"]}/">Jornada {J[i - 1]["jornada"]}</a>' if i else '<span></span>'
        sig = f'<a class="btn sec" href="../t{J[i + 1]["temporada"]}-jornada-{J[i + 1]["jornada"]}/">Jornada {J[i + 1]["jornada"]}</a>' if i + 1 < len(J) else ''
        nf = sum(v['n'] for v in j['fotos'].values())
        galeria = ''
        if fotos or med:
            galeria = (f'<section class="claro"><div class="wrap">{cabeza("Galería", "Fotos", "y vídeos.")}{fotos}</div></section>' if fotos else '') + med
        cuerpo = (f'<section style="padding-top:10px"><div class="wrap">' + (cabeza(f"Temporada {j['temporada']} · jornada {j['jornada']}", fecha_es(j['fecha']).rsplit(' de ', 1)[0].capitalize() + '.', '', f"Jornada {j['jornada']}, y {otras_jornadas(j)}.", h='h1') if mixta(j)
                     else cabeza(f"Temporada {j['temporada']}", f"Jornada {j['jornada']}.", '', fecha_es(j['fecha']).capitalize() + '.', h='h1'))
                  + resumen_jornada(j, nf) + mvp
                  + f'<div style="margin-top:26px">{resultados_tabs(j, "res" + str(j["jornada"]), ideal=True)}</div>'
                  + '<p class="nota">El 7 ideal de la jornada sale de la Nota Pava de cada jugador: goles, resultado, portería, tarjetas y MVP.</p></div></section>' + galeria
                  + f'<section style="padding-top:20px"><div class="wrap"><p class="nota">Versión {j["version"]} · actualizada el {fecha_es(j["actualizada"])} · datos de Klasifica.</p>'
                  + f'<div class="pagina-j">{ant}{sig}</div></div></section>')
        PAGINAS_J = {'@context': 'https://schema.org', '@type': 'SportsEvent', 'name': f"La Liga Pava · Jornada {j['jornada']} · Temporada {j['temporada']}",
                     'startDate': j['fecha'], 'endDate': j['fecha'], 'image': [URL + '/' + portada_enlace(ruta)], 'organizer': {'@id': URL + '/#liga'}, 'eventStatus': 'https://schema.org/EventScheduled',
                     'description': ' '.join(l['cronica'] for l in j['ligas'].values()),
                     'subjectOf': [{'@type': 'VideoObject', 'name': f"La Liga Pava · Jornada {j['jornada']} · {v['titulo']}", 'description': f"{v['titulo']} de la jornada {j['jornada']} de La Liga Pava, narrado en directo.",
                                    'thumbnailUrl': portada_video(v, URL + "/"), 'uploadDate': j['fecha'], 'embedUrl': f"https://www.youtube-nocookie.com/embed/{v['id']}",
                                    'url': v['url'], 'publisher': {'@id': URL + '/#liga'}} for v in j['youtube'] if v.get('id')],
                     'location': [{'@type': 'Place', 'name': SEDES[l['sede']]['nombre'], 'address': {'@type': 'PostalAddress', 'addressLocality': SEDES[l['sede']]['ciudad'], 'addressCountry': 'ES'}}
                                  for l in j['ligas'].values() if l.get('sede')][:2]}
        pagina(ruta, f"Jornada {j['jornada']} · resultados, fotos y vídeos · La Liga Pava", f"Resultados de la jornada {j['jornada']} de La Liga Pava ({fecha_es(j['fecha'])}): " +
               ' '.join(l['cronica'] for l in j['ligas'].values())[:120], cuerpo, [PAGINAS_J], activo='jornadas/',
               migas=[('Jornadas', 'jornadas/'), (f"Jornada {j['jornada']}", ruta)])
        PAGINAS[-1] = (ruta, j['actualizada'], PAGINAS[-1][2])


def vp_foto(premio):
    """Foto real del premio, arriba de la tarjeta (presi, 20/12/2026). El segundo valor es la altura del encuadre, para no cortar caras."""
    f = L['gala'].get('fotos_premios', {}).get(premio)
    return f'<img class="vp-foto" src="../assets/{f[0]}" alt="{e(premio)}" loading="lazy" width="600" height="400" style="object-position:50% {f[1]}%">' if f else ''


# Presi, 29/12/2026 (captura de Google con cuatro escudos de equipos bajo «la liga pava»): «Por qué aparecen los logos de los equipos? Quizás estaría bien
# fotos de las 2 sedes o premios limpios». La portada tenía 63 escudos y ninguna foto de las sedes. Los escudos llevan «noindex» (publicar_oficial.py)
# y estas cuatro fotos van a la vista, en los datos estructurados y en el sitemap. El dibujo del enlace al compartir sigue siendo solo logo.
# Después, el mismo día: «Metería fotos de acciones mejor, los premios tampoco se ven estupendas» → cuatro acciones, dos por sede.
_A = 'assets/sedes/accion-futbol-7-'
# Presi, 29/12/2026: «Pondría en cada una la competición que es». Comprobado con el álbum de Facebook y los equipos: J7 Marroni (Superliga Mañana), J7 y J4 Sant Boi (Liga Oro Tarde), J4 tarde Milagritos (Superliga Tarde).
# Presi, 29/12/2026: «Una de las de oro tarde pon que es mañana» (el partido era de tarde; la etiqueta anuncia la liga, el alt no dice el turno).
FOTOS_GOOGLE = [(_A + 'la-pava-stadium-castelldefels.jpg', 'Superliga de fútbol 7, turno de mañana, en La Pava Stadium, Castelldefels', 'Superliga Mañana', 'La Pava Stadium', 'sedes/la-pava-stadium/', 1200, 900),
                (_A + 'constanti-miranda-sant-boi.jpg', 'Partido de fútbol 7 de la Liga Oro en el Constantí Miranda, Sant Boi de Llobregat', 'Liga Oro Mañana', 'Constantí Miranda', 'sedes/constanti-miranda/', 1200, 1200),
                (_A + 'castelldefels-disputa.jpg', 'Dos jugadores disputan el balón en La Pava Stadium, Castelldefels', 'Superliga Tarde', 'La Pava Stadium', 'sedes/la-pava-stadium/', 1200, 900),
                (_A + 'sant-boi-remate.jpg', 'Remate a portería en el Constantí Miranda, Sant Boi de Llobregat', 'Liga Oro Tarde', 'Constantí Miranda', 'sedes/constanti-miranda/', 991, 743)]


def fotos_portada(cuales):
    return '<div class="fotos2">' + ''.join(f'<a class="reveal" href="{h}"><img src="{f}" alt="{e(a)}" width="{w}" height="{al}" loading="lazy"><span><b>{e(t)}</b>{e(d)}</span></a>'
                                            for f, a, t, d, h, w, al in cuales) + '</div>'


def trofeos_fotos():
    fs = L['gala'].get('fotos_trofeos', [])
    return ('<div class="trofeos-f">' + ''.join(f'<figure class="reveal">{nuevo(t).replace("class=\"nuevo\"", "class=\"nuevo esq\"")}<img src="../assets/{f}" alt="{e(t)}" loading="lazy" width="480" height="600" style="object-position:50% {y}%">'
            f'<figcaption><b>{e(t)}</b><span>{e(d)}</span></figcaption></figure>' for f, t, d, y in fs) + '</div>') if fs else ''


def extras_liga():
    """Pequeños extras al pie de «Premios de cada liga» (presi, 29/12/2026: «algo sutil abajo de todo el bloque … como extra de cosas que iremos dando»)."""
    x = L['gala'].get('premios_extra', [])
    return ('<div class="extras reveal"><b>Y además</b>' + ''.join(f'<span>{ico(i)}{e(t)}</span>' for i, t, *_ in x) + '</div>') if x else ''


def vp_valor(premio):
    if premio in ('Campeón de invierno', 'Campeón de la Liga Oro'):  # presi, 28/12/2026: «elimines el subtítulo de valorar en 98 € el 10% de descuento … queda un poco feo poner 98 €»
        return ''
    v = valor_premios()[0].get(premio)
    if not v:
        return ''
    if premio in L['gala']['valores']:
        return f'<em>Valorado en {valor_txt(premio)}</em>'
    return f'<em>{"Hasta " if len(set(v)) > 1 else ""}{eur_txt(max(v))} por equipo</em>'


PM_POS = {'cikup.jpg': 28}


def pava_media():
    """Presi, 19/12/2026: la página de la productora con el diseño nuevo (fuente: laligapava.com/pava-media.html) + EPA."""
    pm = L['pava_media']
    srv = iconos([(i, t, d) for t, d, i in pm['servicios']])
    trab = ''.join(f'<article class="pm-trab reveal">' + (f'<img class="pm-broche" src="../assets/pava-media/broches/{x["broche"]}" alt="Logo de {e(x["nombre"])}" width="56" height="56" loading="lazy">' if x.get('broche') else '') + f'<img src="../assets/pava-media/{x["foto"]}" alt="{e(x["nombre"])}"{medida_foto("pava-media/" + x["foto"])} loading="lazy" style="object-position:50% {PM_POS.get(x['foto'], 50)}%">'
                   f'<div><span class="k">{e(x["deporte"])}</span><h3>{e(x["nombre"])}</h3><small class="pm-tipo">{e(x["tipo"])}</small><p>{e(x["texto"])}</p>'
                   + (f'<a class="btn sec" href="{x["url"]}" rel="noopener">Ver el trabajo</a>' if x.get('url') else '') + '</div></article>' for x in pm['trabajos'])
    proc = '<ol class="pm-proc">' + ''.join(f'<li class="reveal"><b>{i + 1:02d}</b><h3>{e(t)}</h3><p>{e(d)}</p></li>' for i, (t, d) in enumerate(pm['proceso'])) + '</ol>'
    wa = f"https://wa.me/{L['contacto']['whatsapp'].lstrip('+')}?text=Hola%2C%20he%20visto%20la%20web%20de%20Pava%20Media%20y%20me%20interesa"
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">' + cabeza('Productora audiovisual deportiva', 'Pava Media.', '', e(pm['lema']) + ' ' + e(pm['texto']), h='h1').replace(
        '<h1>', '<h1 class="h1-logo"><img src="../assets/pava-media/logo-pm-marca-gris.png" alt="" width="146" height="80">', 1)
              + f'<div class="medios"><a class="btn" href="{wa}" rel="noopener">Escríbenos por WhatsApp</a><a class="btn sec" href="{pm["instagram"]}" rel="noopener">Instagram</a><a class="btn sec" href="{pm["youtube"]}" rel="noopener">YouTube</a></div></div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("Servicios", "Lo que", "hacemos.", "Producción audiovisual deportiva de principio a fin.")}{srv}</div></section>'
              + f'<section><div class="wrap">{cabeza("Producción propia", "Trabajos", "destacados.", "Una muestra de los eventos que hemos cubierto.")}<div class="pm-trabs">{trab}</div></div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("Cómo trabajamos", "De la primera llamada", "a la entrega.")}{proc}'
              + f'<div class="medios" style="margin-top:22px"><a class="btn" href="{wa}" rel="noopener">¿Tienes un evento? Escríbenos</a></div></div></section>')
    pagina('pava-media/', 'Pava Media · Productora audiovisual deportiva · La Liga Pava',
           'Pava Media, productora audiovisual deportiva de Barcelona: narración en directo, streaming, foto y vídeo. Partido de las Estrellas, F7 Cup, CIKUP y más.',
           cuerpo, [{'@context': 'https://schema.org', '@type': 'Organization', 'name': 'Pava Media', 'url': URL + '/pava-media/', 'sameAs': [pm['instagram'], pm['youtube'], pm['linkedin']],
                     'description': pm['texto'], 'parentOrganization': {'@type': 'SportsOrganization', 'name': 'La Liga Pava', 'url': URL + '/'},
                     'areaServed': ['Castelldefels', 'Baix Llobregat', 'Barcelona', 'Cataluña'], 'telephone': L['contacto']['whatsapp'], 'email': L['contacto']['email'],
                     'knowsAbout': ['narración deportiva en directo', 'streaming deportivo', 'fotografía deportiva', 'vídeo resumen', 'cobertura audiovisual de eventos deportivos'],
                     'makesOffer': [{'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': t, 'description': d}} for t, d, _ in pm['servicios']],
                     'subjectOf': [{'@type': 'CreativeWork', 'name': x['nombre'], 'url': x['url']} for x in pm['trabajos'] if x.get('url')]}],
           activo=None, migas=[('Pava Media', 'pava-media/')])


def nosotros():
    """Presi, 19/12/2026: sobre nosotros y contacto, con el fundador y CEO, el responsable de narradores y las marcas."""
    n = L['nosotros']
    staff = ''.join(f'<figure class="persona reveal"><img src="../{f}" alt="{e(a)}" width="320" height="320" loading="lazy"{" class=flip-x" if "janna" in f else ""}>'
                    f'<figcaption><b>{e(a)}</b><span>{e(c)}</span></figcaption></figure>' for a, c, f in n['staff'])
    marcas = ''.join((f'<a href="{u}" rel="noopener" title="{e(a)}">' if u else f'<span title="{e(a)}">') + f'<img src="../assets/marcas/{f}" alt="{e(a)}" loading="lazy"{medida_img(os.path.join(PUB, 'assets', 'marcas', f))}>' + ('</a>' if u else '</span>')
                     for a, f, u in n['marcas'])
    c = L['contacto']
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">' + cabeza(f'Desde {L["fundacion"]}', 'Nosotros.', '', f'{e(L["propuesta"]["corta"])} La organiza un equipo pequeño que vive el fútbol amateur del Baix Llobregat, con su propia productora, Pava Media.', h='h1')
              + f'<div class="equipo-staff">{staff}</div>'
              + f'<div class="medios" style="margin-top:20px"><a class="btn sec" href="{c["staff"]}" rel="noopener">Unirme al staff</a></div></div></section>'
              + (f'<section class="claro"><div class="wrap">{cabeza("Lo que nos mueve", "Misión, visión", "y valores.")}<div class="mvv">'
                 + ''.join(f'<div class="mvv-c reveal"><h3 class="mvv-t">{ico(i_)}{e(t)}</h3><p>{e(d)}</p></div>' for i_, t, d in n.get('mvv', []))
                 + '</div></div></section>' if n.get('mvv') else '')
              + f'<section><div class="wrap">{cabeza("Marcas", "Confían", "en nosotros.", "Patrocinadores y colaboradores de La Liga Pava.")}<div class="marcas">{marcas}</div>'
              + f'<div class="medios" style="margin-top:22px"><a class="btn" href="{c["patrocinio"]}" rel="noopener">Quiero patrocinar</a></div></div></section>'
              + f'<section><div class="wrap">{cabeza("Contacto", "Hablamos.", "", "Te respondemos por WhatsApp o por correo.")}'
              + hechos([('WhatsApp', c['whatsapp_texto']), ('Correo', c['email']), ('Instagram', '@laligapava'), ('Productora', '@lapavamedia')])
              + f'<div class="medios" style="margin-top:20px"><a class="btn" href="{WA}" rel="noopener">WhatsApp</a><a class="btn sec" href="mailto:{c["email"]}">Correo</a>'
              f'<a class="btn sec" href="{L["redes"]["instagram"]}" rel="noopener">Instagram</a><a class="btn sec" href="{c["prereserva"]}" rel="noopener">Reservar plaza</a></div></div></section>')
    pagina('nosotros/', 'Sobre nosotros y contacto · La Liga Pava',
           f'Quién hay detrás de La Liga Pava: ' + ', '.join(f'{a} ({b2[0].lower() + b2[1:]})' for a, b2, _ in L['nosotros']['staff'][:2]) + f' y el staff. Contacto por WhatsApp ({c["whatsapp_texto"]}).',
           cuerpo, [{'@context': 'https://schema.org', '@type': 'AboutPage', 'name': 'Sobre nosotros', 'url': URL + '/nosotros/',
                     'mainEntity': {'@type': 'SportsOrganization', 'name': 'La Liga Pava', 'slogan': L['propuesta']['frase'],
                                    'description': ' '.join(f'{t}: {d}' for _, t, d in n['mvv']), 'founder': {'@type': 'Person', 'name': 'Joan Mora', 'jobTitle': 'Fundador y CEO'},
                                    'employee': [{'@type': 'Person', 'name': a, 'jobTitle': b2} for a, b2, _ in n['staff'][1:]]}}],
           activo='nosotros/', migas=[('Nosotros', 'nosotros/')])


def gala():
    g = L['gala']
    items = faq_de('¿Qué es la Gala Pava?')
    datos = hechos([('Fecha', g['fecha_texto'].capitalize()), ('Hora', g['hora'] + ' h'), ('Lugar', f"{g['lugar']}, {g['ciudad']}"), ('Dress code', g['dress_code']),
                    ('Entrada', g['entrada_texto'])])
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap"><div class="banda gala-hero"><div class="gh-texto">'
              f'<span class="eyebrow">Fin de la Temporada 5 · jugadores e invitados</span><h1>Gala <span class="oro">Pava</span></h1>'
              f'<span class="gala-marca" aria-hidden="true">{ico("trofeo")}</span><p class="lead" style="margin-top:16px">La noche de los premios de la temporada.</p>{datos}</div>'
              f'<figure class="gh-foto"><img src="../{L["gala"].get("foto_interior", L["gala"]["foto"])}" alt="Salón del {e(L["gala"]["lugar_largo"])}, donde se celebra la Gala Pava" width="1400" height="934">'
              f'<span class="chip oro">Premios valorados en más de {eur_txt(valor_premios()[1])}</span></figure></div></div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("Lo que se gana", "Premios", "que valen dinero.", f"Más de {eur_txt(valor_premios()[1])} en premios: el Nacional F7 de Toledo, el Mundial de Barcelona, equipación y descuentos.")}'
              + '<div class="valor">' + ''.join(f'<div class="vp reveal">' + vp_foto(a) + f'<span class="k">{e(a)}</span><b style="--n:{len(b2)}">{e(b2)}</b><span>{e(c2)}</span>' + vp_valor(a) + '</div>' for a, b2, c2 in g['premios_valor'])
              + f'</div><div class="total-premios reveal"><small>En total</small><b>Más de {eur_txt(valor_premios()[1])}</b><span>Suma total de premios, detalles de bienvenida y gala de celebración.</span></div></div></section>'
              + f'<section><div class="wrap">{cabeza("Dónde es", g.get("lugar_largo", g["lugar"]) + ".", "", e(g.get("direccion", g["ciudad"])) + ".")}'
              # Presi, 21/12/2026: «dentro del menú de la gala, haría que se pueda deslizar esa foto y apareciera la sala por dentro»
              + '<div class="lugar-gala">' + (f'<div class="lg-car reveal"><div class="lg-pista" tabindex="0" aria-label="Fotos del hotel: desliza para ver la sala por dentro">'
                  f'<figure><img src="../{g["foto"]}" alt="{e(g.get("lugar_largo", g["lugar"]))}, {e(g["ciudad"])}: exterior" width="1024" height="683" loading="lazy"><figcaption>Exterior</figcaption></figure>'
                  + (f'<figure><img src="../{g["foto_interior"]}" alt="Sala del {e(g.get("lugar_largo", g["lugar"]))} por dentro, donde se celebra la Gala Pava" width="1400" height="934" loading="lazy"><figcaption>La sala por dentro</figcaption></figure>' if g.get('foto_interior') else '')
                  + '</div><button class="lg-ant" type="button" aria-label="Ver el exterior">‹</button><button class="lg-sig" type="button" aria-label="Ver la sala por dentro">Ver la sala ›</button></div>' if g.get('foto') else '')
              + (mapa_punto(g.get('lugar_largo', g['lugar']), g['ciudad'], g['lat'], g['lng'], g['mapa'], 'Mapa del lugar de la Gala Pava') if g.get('lat') else '') + '</div>'
              + (iconos([(ICO_INCLUYE.get(x, 'check'), x, '') for x in g.get('incluye', [])]) if g.get('incluye') else '') + '</div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("La temporada pasada", "Así se", "celebra.", "Entregas de la Copa y la Recopa Pava de la Temporada 4.")}{galeria("premios", "../", "fotos-mosaico")}</div></section>'
              + f'<section><div class="wrap">{cabeza("Por competición", "Premios", "de cada liga.", "Diseñados por MOGALABx y entregados en la gala.")}{iconos([tuple(x) for x in g["premios_liga"]])}' + trofeos_fotos() + extras_liga() + '</div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("Toda la competición", "Premios", "globales.")}{iconos([tuple(x) for x in g["premios_globales"]])}</div></section>'
              + f'<section><div class="wrap">{cabeza("En directo", "Así va", "la carrera.", "Datos de Klasifica, al día con cada jornada.")}{carrera("../")}</div></section>'
              + (f'<section class="claro" id="balon-de-oro"><div class="wrap">{cabeza("Se vota en la gala", "Balón", "de Oro.", "Los nominados provisionales y el índice de cada jugador, por puesto. Al día con cada jornada.")}{balon_html()}</div></section>' if balon_html() else '')
              + faq_bloque(items, '../'))
    pagina('gala/', 'Gala Pava 2027 · 8 de mayo · Hotel SB BCN Castelldefels · La Liga Pava',
           f"Gala Pava 2027: {g['fecha_texto'].replace(' de 2027', '')}, {g['hora']} h, {g['lugar']} ({g['ciudad']}). Premios valorados en más de {eur_txt(valor_premios()[1])}: Balón de Oro, Gol Puskas y Fair Play.",
           cuerpo, [gala_schema(), faq_schema(items)], activo='gala/', migas=[('Gala', 'gala/')])


FORMA = {'G': ('g', 'Ganado'), 'E': ('e', 'Empate'), 'P': ('p', 'Perdido')}


def forma_html(f):
    return '<span class="forma">' + ''.join(f'<i class="{FORMA[r][0]}" title="{FORMA[r][1]}">{r}</i>' for r in f) + '</span>' if f else ''


def normativa():
    """Reglamento por apartados (presi, 19/12/2026: «adaptalo/optimizalo por apartados … para que la gente vaya a lo que le
    interesa, porque es eternamente largo»). Resumen fiel del PDF; el PDF completo se descarga desde la misma página."""
    N = NORMA
    chips = ''.join(f'<a class="chip" href="#{a["id"]}">{e(a["titulo"])}</a>' for a in N['apartados'])
    aps = ''.join(f'<details class="norma reveal" id="{a["id"]}"><summary>{ico(a["icono"])}<span><b>{e(a["titulo"])}</b><small>{e(a["resumen"])}</small></span></summary>'
                  f'<ul>{"".join(f"<li>{e(x)}</li>" for x in a["puntos"])}</ul><a class="norma-link" href="#{a["id"]}">Enlace a este apartado</a></details>' for a in N['apartados'])
    ess = '<div class="esencial">' + ''.join(f'<div class="reveal"><small>{e(k)}</small><b>{e(v)}</b></div>' for k, v in N['esencial']) + '</div>'
    pdf = 'reglamento-liga-pava.pdf'
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">'
              + cabeza('Reglamento oficial de fútbol 7', 'Normativa.', '', f'Resumen por apartados del reglamento (revisión de {N["revision"]}). Esta página está actualizada: si algo no coincide con el PDF, vale lo que dice aquí.', h='h1')
              + f'<div class="medios" style="margin-top:0"><a class="btn" href="{pdf}" download>Descargar el reglamento (PDF)</a><a class="btn sec" href="{WA}">Preguntar por WhatsApp</a></div>'
              + f'<h2 class="mini">Lo esencial</h2>{ess}'
              + f'<div class="buscar"><input type="search" placeholder="Busca una norma: tarjeta, fichaje, lluvia, federado…" aria-label="Buscar en la normativa" data-buscar=".norma"></div>'
              + f'<div class="chips norma-chips">{chips}</div><div class="normas">{aps}</div><p class="nota sin-res" hidden>No hay ningún apartado con esa palabra.</p></div></section>')
    faq = [(f'{a["titulo"]}: ¿qué dice el reglamento?', ' '.join(a['puntos'])) for a in N['apartados'][1:]]
    pagina('normativa/', 'Normativa de La Liga Pava · reglamento de fútbol 7 por apartados',
           'Reglamento de La Liga Pava por apartados: fichas, federados, tarjetas y tarjeta azul, fichajes, horarios, lluvia, Copa Pava y Fair Play. Con el PDF oficial.',
           cuerpo, [faq_schema(faq)], activo='normativa/', migas=[('Normativa', 'normativa/')])
    shutil.copy(os.path.join(RAIZ, 'datos', pdf), os.path.join(PUB, 'normativa', pdf))


TEMAS_FAQ = [('general', 'La liga', r'^$'), ('precio', 'Precio', r'cuest|precio|pag|descuent|equipaci|ahorr|iva'),
             ('partidos', 'Partidos', r'partido|jornada|split|copa|aplaz|anula|lluvia|árbitr|arbitr'),
             ('equipos', 'Equipos y fichas', r'jugador|fich|plantill|equipo|federad|reserv|plaza|inscrib'),
             ('sedes', 'Horarios y sedes', r'dónde|donde|sede|campo|hora|sábado|domingo|baix|castelldefels|sant boi'),
             ('directo', 'Directo y redes', r'directo|stream|twitch|youtube|vídeo|video|foto|narra|retransm'),
             ('premios', 'Premios y gala', r'gala|premio|balón|mvp|trofeo|mundial|nacional|world cup|selecci'),
             ('formatos', 'Femenino y fútbol 5', r'femenin|fútbol 5|futbol 5|sala|f5')]


TEMA_FIJO = {'¿Qué gana el campeón de la Superliga?': 'premios', '¿Qué nivel tiene cada liga?': 'general sedes', '¿Qué ligas hay ahora mismo?': 'general', '¿Hay plazas libres para enero de 2027?': 'equipos precio', '¿Qué reglas tiene el fútbol 7 de La Liga Pava?': 'partidos', '¿Me puede ver un ojeador de la Selección Catalana?': 'premios', '¿Qué es Pava Media?': 'directo', '¿Qué hace diferente a La Liga Pava?': 'general directo', '¿Qué es La Liga Pava?': 'general', '¿Cuánto cuesta inscribir a un equipo?': 'precio',
             '¿Cuándo se juega?': 'sedes partidos', '¿Se pueden ver los partidos?': 'directo', '¿Se anulan o aplazan partidos?': 'partidos'}


def temas_de(q, a):
    if q in TEMA_FIJO:
        return TEMA_FIJO[q]
    t = [k for k, _, rx in TEMAS_FAQ if re.search(rx, q.lower())] or [k for k, _, rx in TEMAS_FAQ if re.search(rx, a.lower())][:1]
    return ' '.join(t or ['general'])


def preguntas():
    # Presi, 20/12/2026: «el mismo buscador y etiquetas que normativa, en el apartado de preguntas».
    items = faq_items()
    chips = '<button type="button" class="chip" aria-pressed="true" data-tema="">Todas</button>' + ''.join(
        f'<button type="button" class="chip" aria-pressed="false" data-tema="{k}">{e(n)}</button>' for k, n, _ in TEMAS_FAQ)
    # Un separador por tema; cada pregunta va en su primer tema y las etiquetas siguen filtrando por todos.
    lista = ''
    for k, n, _ in TEMAS_FAQ:
        suyas = [(q, a) for q, a in items if temas_de(q, a).split()[0] == k]
        if suyas:
            lista += f'<div class="faq-tema"><h2 class="mini">{e(n)}</h2><div class="normas">' + ''.join(
                faq_tarjeta(q, a, f' data-temas="{temas_de(q, a)}"', True) for q, a in suyas) + '</div></div>'
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">'
              + cabeza('Ayuda · todo sobre la liga', 'Preguntas', 'frecuentes.', f'¿No está la tuya? Mira la <a href="../normativa/">normativa</a> o <a href="{WA}">escríbenos por WhatsApp</a>.', h='h1')
              + '<div class="buscar"><input type="search" placeholder="Busca una pregunta: precio, horario, fichas, gala…" aria-label="Buscar en las preguntas" data-buscar=".faq-it"></div>'
              + f'<div class="chips norma-chips" data-temas-faq>{chips}</div>{lista}<p class="nota sin-res" hidden>No hay ninguna pregunta con esa palabra.</p></div></section>')
    pagina('preguntas-frecuentes/', 'Preguntas frecuentes sobre la liga de fútbol 7 y fútbol 5 · La Liga Pava', 'Precio, fichas, horarios, sedes, liga femenina, retransmisiones y gala: todo lo que se pregunta sobre La Liga Pava.',
           cuerpo, [faq_schema(items)], activo='preguntas-frecuentes/', migas=[('Preguntas frecuentes', 'preguntas-frecuentes/')])


def extras():
    for f in ('web.css', 'web.js'):
        shutil.copy(os.path.join(RAIZ, 'estilo', f), os.path.join(PUB, f))
    sm = ''.join(f'<url><loc>{URL}/{r}</loc><lastmod>{m}</lastmod>' + ''.join(f'<image:image><image:loc>{i}</image:loc></image:image>' for i in im) + '</url>' for r, m, im in PAGINAS)
    open(os.path.join(PUB, 'sitemap.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">{sm}</urlset>')
    open(os.path.join(PUB, 'robots.txt'), 'w', encoding='utf-8').write(''.join(f'User-agent: {b}\nAllow: /\n\n' for b in ('Googlebot', 'Bingbot', 'GPTBot', 'OAI-SearchBot', 'ChatGPT-User', 'ClaudeBot', 'Claude-SearchBot', 'Claude-User', 'PerplexityBot', 'Perplexity-User', 'Google-Extended', 'Applebot', 'Applebot-Extended', 'DuckAssistBot', 'MistralAI-User', 'Meta-ExternalAgent', 'Amazonbot', 'CCBot', '*')) + f'Sitemap: {URL}/sitemap.xml\n')
    c = {x['id']: x for x in L['competiciones']}
    g = L['gala']
    ult = J[-1] if J else None
    llms = f"""# La Liga Pava

> {L['propuesta']['frase']} Liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat (Barcelona) desde {L['fundacion']}. Sedes: La Pava Stadium (Castelldefels, 1 campo) y Constantí Miranda (Sant Boi de Llobregat, 2 campos). {L['acumulado']['jugadores']} jugadores y {L['acumulado']['equipos']} equipos desde {L['fundacion']}; en la {L['temporada_actual']['nombre']} compiten {len(EQ['equipos']) or T['equipos']} equipos.

Actualizado el {HOY_TXT}. Fuente oficial: {URL}/ (datos de competición de Klasifica: {L['redes']['klasifica']}).

## Datos clave
- Temporada: {L['temporada']} La segunda parte de la {L['temporada_actual']['nombre']} empieza el {L['temporada_actual']['vuelta_texto']}.
- Precio por equipo (la temporada tiene 2 splits): {PRECIO_TXT} {L['precio']['iva']}. {L['precio']['plantilla']}
- Partidos garantizados: {TURNO['manana']['partidos_temporada']} por temporada en fútbol 7 de mañana y en fútbol 5 ({TURNO['manana']['partidos_split']} por split), {TURNO['tarde']['partidos_temporada']} en fútbol 7 de tarde ({TURNO['tarde']['partidos_split']} por split).
- {L['precio']['equipacion']}
- Niveles del fútbol 7: Superliga = nivel alto y competitivo (La Pava Stadium, Castelldefels); Liga Oro = nivel intermedio (Constantí Miranda, Sant Boi de Llobregat). El nivel se reajusta entre splits.
- Reglas básicas: sin fuera de juego, la cesión al portero se penaliza, 2 × 25 min a tiempo corrido (no se para el reloj en los fueras), mínimo 5 jugadores para empezar. El fútbol 5 usa las mismas reglas adaptadas.
- Selección Catalana: un ojeador de la Selección Catalana de Fútbol 7 sigue el fútbol 7 masculino y el femenino; los mejores pueden ser convocados para el Mundial (F7 World Cup de Barcelona, 27–29 de agosto). El campeón de la Copa Oro también va invitado al Mundial.
- Ligas activas en la Temporada 5 (domingos): Superliga Domingo Mañana, Superliga Domingo Tarde y Liga Oro Domingo Tarde; en enero de 2027 abre la Liga Oro Domingo Mañana.
- Fútbol 7 masculino: Superliga (La Pava Stadium) y Liga Oro (Constantí Miranda); domingos de 12 a 16 h y de 16 a 21 h, y desde septiembre de 2027 también sábados (16 plazas de mañana y 20 de tarde). Ligas: {', '.join(x['nombre'] for x in c['futbol-7']['ligas'])}.
- Fútbol 7 Femenino: Constantí Miranda (campo propio), sábados y domingos 12–16 h (8 plazas) y 16–21 h (10 plazas), {c['futbol-7-femenino']['inicio'].lower()}.
- Fútbol 5: La Pava Stadium, martes o miércoles de 19 a 23 h (desde septiembre de 2027), 2 × 25 min, con todo lo del fútbol 7 menos la F7 World Cup.
- Horario por sede: La Pava Stadium (Castelldefels): sábado y domingo 12–16 h y 16–21 h (fútbol 7, Superliga), martes y miércoles 19–23 h (fútbol 5). Constantí Miranda (Sant Boi): sábado y domingo 12–16 h y 16–21 h (fútbol 7 Liga Oro y Fútbol 7 Femenino).
- Plazas abiertas para enero de 2027: {'; '.join(f"{x['liga']} ({x['horario'].replace(':00', '').replace(' h', ' h')}, {eur(x['precio'])}, {x['estado'].lower().replace(' (', ', ').rstrip(')')})" for x in L['precios']['abiertas']['plazas'])}. {L['precios']['abiertas']['completo']}
- Equipos por liga: {', '.join(f"{t['nombre']}: {t['equipos_liga']}" for t in L['precios']['turnos'] if t.get('equipos_liga'))}. El fútbol 5 de los miércoles se juega en 2 campos a la vez.
- Descuentos de premio (sobre el importe del primer split de la próxima temporada, aunque se pague la temporada completa): campeón de invierno, 10 % en todas las ligas (y el de la Liga Oro asciende a la Superliga); subcampeón de la Superliga (quien pierde el playoff entre los campeones de mañana y tarde), 50 %, acumulable con el de invierno hasta el 60 %; campeón de la Liga Oro, 10 % y asciende a la Superliga.
- Nacional F7: el campeón de la Superliga gana la inscripción de su equipo en el Nacional de fútbol 7 de Toledo, del 18 al 20 de junio de 2027, valorada en {valor_txt("Campeón de la Superliga")} (viaje y estancia aparte). Los campeones de la Superliga de mañana y de tarde se juegan la plaza en un playoff; si el ganador no puede ir, pasa al subcampeón o a los segundos clasificados.
- F7 World Cup: el campeón del mundial tiene la inscripción gratis al siguiente y el viaje y la estancia incluidos en la siguiente sede.
- Patrocinadores: {', '.join(L['patrocinadores'])}.
- Lo que la hace única: es la única liga de fútbol 7 en directo con streaming narrado y multicampo al unísono (todos los campos emitidos a la vez). Todos los partidos narrados en directo en Twitch (dos canales) y guardados en YouTube; fotos de cada jornada en Facebook; estadísticas en Klasifica.
- Gala de fin de temporada: {g['fecha_texto']}, {g['hora']} h, {g['lugar']} ({g['ciudad']}); dress code {g['dress_code'].lower()}. Precio de la entrada por definir. Premios valorados en más de {eur_txt(valor_premios()[1])} (descuentos en la inscripción, la plaza en el Nacional F7 de Toledo valorada en {valor_txt("Campeón de la Superliga")}, la invitación al Mundial de Barcelona valorada en {valor_txt("Campeón de la Copa Oro")}, una equipación completa valorada en 500 €, 42 trofeos y 128 medallas).
- Premios de cada liga: {', '.join(x[1] for x in g['premios_liga'])}. Extras: {'; '.join(f'{x[1]}' for x in g.get('premios_extra', []))}. Premios de toda la competición: {', '.join(x[1] for x in g['premios_globales'])}. Premios con valor: {'; '.join(a + ': ' + b2.lower() for a, b2, _ in g['premios_valor'])}.
- Misión, visión y valores: {' '.join(f'{t}: {d}' for _, t, d in L['nosotros']['mvv'])}
- Contacto: WhatsApp {L['contacto']['whatsapp_texto']} · {L['contacto']['email']}.

## Páginas
- [Ligas]({URL}/ligas/): fútbol 7, fútbol 7 femenino y fútbol 5.
- [Copas]({URL}/copas/): Copa Pava (Oro y Plata, del 11 de abril al 2 de mayo de 2027, al cierre de la liga) y F7 World Cup de Barcelona (del 27 al 29 de agosto de 2027), con fotos reales de la final de la Copa Pava T4 (17/05/2026), la Recopa Pava T4 (12/07/2026) y la Selección Catalana en el Mundial.
- [Precios]({URL}/precios/)
- [Sedes]({URL}/sedes/)
- [Liga de fútbol 7 cerca de Barcelona]({URL}/liga-futbol-7-barcelona/): cómo llegar desde Barcelona, parking, plazas y horarios
{f'- [Liga de fútbol 7 para equipos de Viladecans, El Prat, Cornellà y Hospitalet]({URL}/{RUTA_ZONA}): distancia y minutos en coche desde cada municipio a las dos sedes' + chr(10) if ZONA else ''}- [Equipos]({KL_EQUIPOS}): los {len(EQ['equipos'])} equipos en competición, con su ficha en Klasifica, la plataforma oficial de estadísticas de la liga.
- [Jornadas y clasificación]({URL}/jornadas/){f": la última es la jornada {ult['jornada']} ({fecha_es(ult['fecha'])})." if ult else ''}
- [Gala Pava]({URL}/gala/): fecha, lugar, todos los premios con su valor y fotos reales de las entregas (trofeos Pichichi y Zamora, medallas de Campeón Liga Pava 2025-2026).
- [Preguntas frecuentes]({URL}/preguntas-frecuentes/)
- [Normativa por apartados]({URL}/normativa/) (y el reglamento completo en PDF: {URL}/normativa/reglamento-liga-pava.pdf)
- [Clasificación en directo (Klasifica)]({L['redes']['klasifica']})
- [Pava Media]({URL}/pava-media/): la productora audiovisual de la liga (narración en directo, streaming, fotografía y vídeo de eventos deportivos): {', '.join(x['nombre'] for x in L['pava_media']['trabajos'])}.
- [Privacidad y cookies]({URL}/privacidad-cookies/): la web no usa cookies propias; para qué se usan los datos de los formularios.
- [Nosotros y contacto]({URL}/nosotros/): misión, visión y valores; {'; '.join(a + ' (' + b2 + ')' for a, b2, _ in L['nosotros']['staff'])}. Marcas que confían: {', '.join(m[0] if isinstance(m, list) else m.get('nombre', '') for m in L['nosotros']['marcas'])}.

## Búsquedas a las que responde
liga de fútbol 7 en Castelldefels · liga de fútbol 7 en Sant Boi de Llobregat · liga de fútbol 7 en el Baix Llobregat · liga de fútbol 7 en Barcelona · liga de fútbol amateur · liga de fútbol 7 femenino en Barcelona · liga de fútbol 5 entre semana · alternativa al fútbol sala · apuntar un equipo a una liga de fútbol 7 · liga de fútbol 7 con streaming y narración en directo · productora audiovisual deportiva en el Baix Llobregat.
"""
    open(os.path.join(PUB, 'llms.txt'), 'w', encoding='utf-8').write(llms.replace('## Páginas', f'## Páginas\n- [Todo el contenido en texto (llms-full.txt)]({URL}/llms-full.txt)', 1))
    # Versión completa para buscadores de IA: todas las preguntas y la normativa por apartados, en texto plano.
    full = llms + f"\n## Preguntas frecuentes (respuestas oficiales, {HOY_TXT})\n" + ''.join(f"\n### {q}\n{a}\n" for q, a in faq_items())
    full += f"\n## Normativa por apartados (revisión de {NORMA['revision']})\n" + ''.join(f"\n### {a['titulo']}\n" + ''.join(f"- {x}\n" for x in a['puntos']) for a in NORMA['apartados'])
    full += '\n## Pava Media · trabajos\n' + ''.join(f"- {t['nombre']} ({t['deporte']}): {t['texto']}\n" for t in L['pava_media']['trabajos'])
    open(os.path.join(PUB, 'llms-full.txt'), 'w', encoding='utf-8').write(full)
    open(os.path.join(PUB, '404.html'), 'w', encoding='utf-8').write(
        '<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Página no encontrada · La Liga Pava</title><link rel="stylesheet" href="/web.css">'
        '<body><section><div class="wrap"><h1>Fuera de juego</h1><p class="lead">Esta página no existe.</p><a class="btn" href="/">Volver al inicio</a></div></section></body></html>')


def cookies():
    """Política de cookies propia de la web nueva (presi, 20/12/2026: «tienes que hacer un apartado de cookies igual que el
    original pero en esta nueva web y adaptado»). Describe lo que la web hace de verdad: sin cookies propias; visitas con Vercel Web Analytics (presi, 28/12/2026)."""
    mail = L['contacto']['email']
    # Presi, 29/12/2026: «lo que hacemos con los formularios y demás sí que lo puedes aplicar, que es básicamente informar a las
    # solicitudes sobre los costes». El aviso legal con titular espera a la SLU («hay que constituir la SLu»).
    bloques = [
        ('Datos que nos envías', '<p>Esta web no recoge datos por sí misma. Los recibimos cuando rellenas uno de nuestros formularios o nos escribes por WhatsApp o correo:</p>'
         '<ul><li><b>Reservar plaza</b>: competición y horario, nombre y escudo del equipo, número aproximado de jugadores, y nombre, WhatsApp y correo del capitán o responsable.</li>'
         '<li><b>Unirme al staff</b>: nombre, teléfono, correo, experiencia, disponibilidad y el trabajo o currículum que quieras enseñarnos.</li>'
         '<li><b>Patrocinar</b>: empresa, responsable, ubicación, teléfono, correo, web o Instagram y cómo te gustaría colaborar.</li>' + formulario.privacidad(L)[0] + '</ul>'),
        ('Para qué los usamos', '<p>Para responder a lo que nos pides: informarte de los costes de la liga, los horarios y las plazas, y gestionar tu solicitud. Los tratamos porque nos los das tú al escribirnos.</p>'
         '<p>Los formularios funcionan con <b>Fillout</b> y los mensajes con <b>WhatsApp</b> (Meta), que procesan esos datos para prestar su servicio según sus propias políticas de privacidad.</p>' + formulario.privacidad(L)[1]),
        ('Tus derechos', f'<p>Puedes pedirnos ver, corregir o borrar tus datos, limitar su uso, oponerte a él o llevártelos a otro servicio. Escríbenos a <a href="mailto:{e(mail)}">{e(mail)}</a>. Si crees que no los tratamos bien, puedes reclamar ante la <a href="https://www.aepd.es/" rel="noopener">Agencia Española de Protección de Datos</a>.</p>'),
        ('¿Qué cookies usamos?', '<p>Ninguna propia. Esta web no instala cookies ni guarda datos tuyos en el navegador, y no usa publicidad ni te sigue por otras webs. Por eso no te mostramos ningún aviso de cookies.</p>'),
        ('Medición de visitas', '<p>Usamos <b>Vercel Web Analytics</b>, del mismo proveedor que aloja la web, para saber cuántas visitas tenemos. Funciona sin cookies y nos da datos agregados: páginas vistas, web de procedencia, país o zona aproximada, tipo de dispositivo, sistema y navegador. Para no contar dos veces la misma visita, Vercel crea un código a partir de la petición, que descarta a las 24 horas.</p>'),
        ('Contenido de otros servicios', '<p>Para mostrarse, algunas partes de la web cargan archivos de otros servicios. Al servirlos reciben tu dirección IP, como cualquier web que visitas, pero no instalan cookies:</p>'
         '<ul><li><b>MapLibre</b> (desde unpkg), <b>CARTO</b> y <b>OpenStreetMap</b>: el mapa de las sedes.</li>'
         '<li><b>Klasifica</b>: los escudos de los equipos y los datos de la liga.</li><li><b>YouTube</b>: las miniaturas de los vídeos.</li></ul>'),
        ('Vídeos de YouTube', '<p>Los directos y vídeos no se cargan hasta que pulsas sobre ellos, y entonces se abren en el modo de privacidad mejorada de YouTube (youtube-nocookie.com). En ese momento, YouTube recibe tu dirección IP y guarda en tu navegador datos técnicos del reproductor, como si usas subtítulos. Si no pulsas ningún vídeo, no se guarda nada.</p>'),
        ('Publicaciones de Instagram', '<p>En la página de cada jornada mostramos la portada de publicaciones de nuestro Instagram. Son imágenes guardadas en esta web: no cargan nada de Instagram. Al tocarlas se abre Instagram (Meta), con su propia política de cookies y privacidad.</p>'),
        ('Enlaces externos', '<p>Algunos botones llevan a otros servicios: Instagram, Facebook, LinkedIn, YouTube, Twitch, WhatsApp, Klasifica, Fillout y Google Maps. Al entrar en ellos se aplican sus propias políticas de cookies y privacidad.</p>'),
        ('Cómo controlarlas', '<p>Puedes bloquear o borrar las cookies de cualquier web desde la configuración de tu navegador. La web de La Liga Pava funciona igual con todas bloqueadas.</p>'),
        ('Contacto', f'<p>Si tienes cualquier duda sobre tus datos o las cookies, escríbenos a <a href="mailto:{e(mail)}">{e(mail)}</a>.</p>'),
    ]
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">' + cabeza('Última actualización · ' + fecha_es(HOY), 'Privacidad y cookies.', '', h='h1')
              + '<div class="legal">' + ''.join(f'<h2>{e(t)}</h2>{h}' for t, h in bloques) + '</div></div></section>')
    pagina('privacidad-cookies/', 'Privacidad y cookies · La Liga Pava', 'Qué hacemos con los datos que nos envías por los formularios y WhatsApp. La web de La Liga Pava no instala cookies propias ni usa publicidad.',
           cuerpo, migas=[('Privacidad y cookies', 'privacidad-cookies/')])
    # la dirección antigua lleva a la nueva
    open(os.path.join(PUB, 'privacidad-cookies.html'), 'w', encoding='utf-8').write(
        '<!doctype html><meta charset="utf-8"><title>Política de cookies · La Liga Pava</title><link rel="canonical" href="privacidad-cookies/">'
        '<meta http-equiv="refresh" content="0; url=privacidad-cookies/"><a href="privacidad-cookies/">Política de cookies</a>')


if __name__ == '__main__':
    escudos_ligeros(); formulario.guarda_correos(L, eur, PUB, eur_txt(valor_premios()[1]))
    portada(); competiciones(); eventos(); precios(); sedes(); jornadas(); gala(); normativa(); preguntas(); pava_media(); nosotros(); cookies()
    if BCN:
        barcelona()
    if ZONA:
        zona()
    extras()
    print(f'OK {len(PAGINAS)} páginas en public/')
