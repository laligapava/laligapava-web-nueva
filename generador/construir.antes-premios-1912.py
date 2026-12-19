"""Construye la web estática de La Liga Pava en public/ a partir de datos/ (liga.json, temporada.json, jornadas/*.json).

Presi, 19/12/2026: «podrias copiar si quieres como lo tiene estructurado lo de tikitaka con esa manera interactiva que me gusta,
siguiendo nuestro estilo claramente» e «incluso puedes crear un diseño algo diferente para que sea mas intuitivo y facil».
Una página por pregunta (competición, sede, precios, jornada, gala, FAQ), todo el texto en el HTML para buscadores e IAs
(lo interactivo sólo enseña u oculta), datos estructurados schema.org, sitemap con lastmod y llms.txt.

Uso: python generador/construir.py   (después de sincronizar.py). Sin dependencias fuera de la librería estándar.
"""
import datetime as dt
import glob
import html
import json
import os
import shutil

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(RAIZ, 'public')
L = json.load(open(os.path.join(RAIZ, 'datos', 'liga.json'), encoding='utf-8'))
T = json.load(open(os.path.join(RAIZ, 'datos', 'temporada.json'), encoding='utf-8'))
J = sorted((json.load(open(f, encoding='utf-8')) for f in glob.glob(os.path.join(RAIZ, 'datos', 'jornadas', '*.json'))),
           key=lambda j: (j['temporada'], j['jornada']))
URL = L['url']
HOY = dt.date.today().isoformat()
import hashlib
# Versión de CSS/JS por contenido: si cambia el estilo, cambia la URL y ningún móvil se queda con el antiguo en caché
# (presi, 19/12/2026, capturas del iPhone con la plantilla sin estilo).
VER = hashlib.md5(b''.join(open(os.path.join(RAIZ, 'estilo', f), 'rb').read() for f in ('web.css', 'web.js'))).hexdigest()[:10]
SEDES = {s['id']: s for s in L['sedes']}
e = html.escape
PAGINAS = []  # (ruta, lastmod)
WA = f"https://wa.me/{L['contacto']['whatsapp'].lstrip('+')}?text=" + 'Hola%2C%20quiero%20informaci%C3%B3n%20de%20La%20Liga%20Pava'
MENU = [('Competiciones', 'competiciones/'), ('Precios', 'precios/'), ('Sedes', 'sedes/'), ('Jornadas', 'jornadas/'),
        ('Gala', 'gala/'), ('Preguntas', 'preguntas-frecuentes/')]


def eur(n):
    return f'{n:,}'.replace(',', '.') + ' €'


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'


ORG = {'@context': 'https://schema.org', '@type': 'SportsOrganization', '@id': URL + '/#liga', 'name': L['nombre'], 'url': URL + '/',
       'logo': URL + '/assets/logo-halcon.png', 'sport': 'Fútbol 7', 'foundingDate': str(L['fundacion']),
       'founder': {'@type': 'Person', 'name': L['fundador']}, 'slogan': L['lema'],
       'description': f"{L['propuesta']['frase']} Liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat desde {L['fundacion']}, con sedes en Castelldefels y Sant Boi de Llobregat.",
       'knowsAbout': ['Fútbol 7', 'Fútbol 5', 'Retransmisión deportiva en directo', 'Streaming narrado', 'Multicampo'],
       'areaServed': ['Castelldefels', 'Sant Boi de Llobregat', 'Baix Llobregat', 'Barcelona'],
       'email': L['contacto']['email'], 'telephone': L['contacto']['whatsapp'],
       'contactPoint': {'@type': 'ContactPoint', 'contactType': 'inscripciones', 'telephone': L['contacto']['whatsapp'],
                        'email': L['contacto']['email'], 'availableLanguage': ['es', 'ca']},
       'location': [{'@type': 'SportsActivityLocation', 'name': s['nombre'],
                     'address': {'@type': 'PostalAddress', 'addressLocality': s['ciudad'], 'addressRegion': 'Barcelona', 'addressCountry': 'ES'},
                     **({'geo': {'@type': 'GeoCoordinates', 'latitude': s['lat'], 'longitude': s['lng']}} if s.get('lat') else {}),
                     'hasMap': s['mapa']} for s in L['sedes']],
       'sameAs': [v for v in L['redes'].values()]}


def pagina(ruta, titulo, descripcion, cuerpo, schema=(), activo=None, migas=None):
    """ruta '' = portada; 'precios/' → public/precios/index.html."""
    prof = ruta.count('/')
    b = '../' * prof
    can = URL + '/' + ruta
    menu = ''.join(f'<li><a href="{b}{u}"{" aria-current=page" if activo == u else ""}>{n}</a></li>' for n, u in MENU)
    mig = ''
    if migas:
        items = [('Inicio', '')] + migas
        mig = '<nav class="migas" aria-label="Migas">' + ' / '.join(
            f'<a href="{b}{u}">{e(n)}</a>' if i < len(items) - 1 else e(n) for i, (n, u) in enumerate(items)) + '</nav>'
        schema = list(schema) + [{'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': URL + '/' + u} for i, (n, u) in enumerate(items)]}]
    doc = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<link rel="canonical" href="{can}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta property="og:type" content="website"><meta property="og:site_name" content="La Liga Pava"><meta property="og:locale" content="es_ES">
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(descripcion)}"><meta property="og:url" content="{can}">
<meta property="og:image" content="{URL}/assets/og-liga-pava.jpg"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0B0B0E">
<link rel="icon" href="{b}assets/logo-halcon-opt.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anton&family=Archivo:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap">
<link rel="stylesheet" href="{b}web.css?v={VER}">
<script>document.documentElement.className='js'</script>
{ld(ORG)}{''.join(ld(s) for s in schema)}
</head><body>
<header class="top"><div class="wrap">
<a class="marca" href="{b or './'}"><img src="{b}assets/logo-halcon-opt.png" alt="" width="36" height="36">LA LIGA PAVA</a>
<button class="hamb" aria-expanded="false" aria-controls="menu">Menú</button>
<ul class="menu" id="menu">{menu}</ul>
<a class="btn" href="{L['contacto']['prereserva']}">Quiero jugar</a>
</div></header>
<main>{('<div class="wrap pagina-cab">' + mig + '</div>') if mig else ''}{cuerpo}</main>
<footer class="pie"><div class="wrap cols">
<div><h3>La Liga Pava</h3><p>{e(L['propuesta']['corta'])} Liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat desde {L['fundacion']}. Sedes en Castelldefels (La Pava Stadium) y Sant Boi de Llobregat (Constantí Miranda). {e(L['lema'])}.</p>
<p>WhatsApp <a href="{WA}">{L['contacto']['whatsapp_texto']}</a> · <a href="mailto:{L['contacto']['email']}">{L['contacto']['email']}</a></p></div>
<div><h3>La liga</h3><ul>{''.join(f'<li><a href="{b}{u}">{n}</a></li>' for n, u in MENU)}<li><a href="{L['normativa_pdf']}" rel="noopener">Normativa (PDF)</a></li></ul></div>
<div><h3>Únete</h3><ul><li><a href="{L['contacto']['prereserva']}">Pre-reservar plaza</a></li><li><a href="{L['contacto']['patrocinio']}">Patrocinar</a></li><li><a href="{L['contacto']['staff']}">Unirme al staff</a></li></ul></div>
<div><h3>Síguenos</h3><ul><li><a href="{L['redes']['instagram']}">Instagram</a></li><li><a href="{L['redes']['twitch']}">Twitch</a></li><li><a href="{L['redes']['youtube']}">YouTube</a></li><li><a href="{L['redes']['facebook']}">Facebook</a></li><li><a href="{L['redes']['klasifica']}">Klasifica</a></li></ul></div>
</div><div class="wrap" style="margin-top:34px;font-size:13px;color:#8d887f">© {dt.date.today().year} La Liga Pava · Producción audiovisual: {e(L['produccion'])} · <a href="{b}privacidad-cookies.html">Privacidad y cookies</a></div></footer>
<div class="barra"><a class="btn" href="{L['contacto']['prereserva']}">Quiero jugar</a><a class="btn sec" href="{WA}">WhatsApp</a></div>
<script src="{b}web.js?v={VER}" defer></script>
</body></html>"""
    dest = os.path.join(PUB, ruta, 'index.html')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'w', encoding='utf-8').write(doc)
    PAGINAS.append((ruta, HOY))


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
    href = f' href="{b}competiciones/{c["id"]}/"' if link else ''
    extra = f'<span class="chip">{e(c["inicio"])}</span>' if c.get('inicio') else ''
    return (f'<{tag} class="tarjeta"{href}><span class="k">{e(c["formato"])}</span><h3>{e(c["nombre"])}</h3>{extra}'
            f'<div class="precio">{c["precio_desde"]} €<small>desde, por split</small></div>'
            f'<p style="margin:0;color:var(--soft)">{e(c["texto"])}</p><ul>{ligas}</ul></{tag}>')


def escudo(url, t=26):
    return f'<img src="{e(url)}" alt="" loading="lazy" width="{t}" height="{t}">' if url else ''


def partidos_html(ps):
    out = ''
    for p in ps:
        m = f"{p['gl']} - {p['gv']}" if p['estado'] == 'jugado' else 'Aplazado'
        cls = 'partido' if p['estado'] == 'jugado' else 'partido aplazado'
        out += (f'<div class="{cls}"><span class="l">{e(p["local"])}{escudo(p.get("escudo_l"))}</span><span class="m">{m}</span>'
                f'<span class="v">{escudo(p.get("escudo_v"))}{e(p["visitante"])}</span></div>')
    return out


def tabla_html(t):
    filas = ''.join(f'<tr><td>{x["pos"]}</td><td class="izq"><span class="eq">{escudo(x.get("escudo"), 22)}{e(x["equipo"])}</span></td>'
                    f'<td>{x["pj"]}</td><td>{x["g"]}</td><td>{x["e"]}</td><td>{x["p"]}</td><td>{x["gf"]}:{x["gc"]}</td><td><b>{x["pts"]}</b></td></tr>' for x in t)
    return (f'<div><table class="tabla"><thead><tr><th>#</th><th class="izq">Equipo</th><th>PJ</th><th>G</th><th>E</th><th>P</th><th>Goles</th>'
            f'<th>Pts</th></tr></thead><tbody>{filas}</tbody></table></div>')


def faq_items():
    g = L['gala']
    c = {x['id']: x for x in L['competiciones']}
    return [
        ('¿Qué hace diferente a La Liga Pava?', f"Es la única liga de fútbol 7 en directo: todos los partidos se narran en streaming y se emiten varios campos a la vez (multicampo), en La Pava Stadium y en el Constantí Miranda, por Twitch (twitch.tv/laligapava y twitch.tv/laligapava2), con la repetición en YouTube y las estadísticas al momento en Klasifica."),
        ('¿Qué es La Liga Pava?', f"Una liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat que existe desde {L['fundacion']}. Se juega en La Pava Stadium (Castelldefels) y en el Constantí Miranda (Sant Boi de Llobregat), con árbitros federados, estadísticas en Klasifica y todos los partidos narrados en directo. Desde {L['fundacion']} han pasado por la liga {L['acumulado']['jugadores']} jugadores y {L['acumulado']['equipos']} equipos; esta temporada compiten {T['jugadores']} jugadores en {T['equipos']} equipos."),
        ('¿Cuánto cuesta inscribir a un equipo?', f"En fútbol 7 (masculino o femenino), 840 € por equipo y split en horario de mañana y 940 € de tarde: 1.680 € y 1.880 € la temporada completa, que tiene dos splits. En fútbol 5, 640 € por split (1.280 € la temporada). {L['precio']['iva']}, en un pago o en dos plazos. {L['precio']['plantilla']}"),
        ('¿La equipación está incluida?', L['precio']['equipacion']),
        ('¿Cuántos jugadores puede tener un equipo?', 'Hasta 16 fichas en fútbol 7 y hasta 12 en fútbol 5, con 3 fichajes incluidos durante la temporada. El precio es el mismo tengas los jugadores que tengas.'),
        ('¿Cuándo se juega?', f"La temporada va {L['temporada'][3:].lower() if L['temporada'].startswith('De ') else L['temporada']} El fútbol 7 se juega los domingos de 12 a 16 h (mañana) y de 16 a 21 h (tarde), y desde septiembre de 2027 también los sábados. El fútbol 5 se juega martes y miércoles de 19 a 23 h en La Pava Stadium. La segunda parte de la {L['temporada_actual']['nombre']} arranca el {L['temporada_actual']['vuelta_texto']}."),
        ('¿Dónde se juega?', 'En La Pava Stadium (Castelldefels, 1 campo) y en el Estadi Municipal Constantí Miranda (Sant Boi de Llobregat, 2 campos), los dos de césped artificial. El fútbol 5 se juega en La Pava Stadium.'),
        ('¿Qué incluye el fútbol 5?', 'Lo mismo que el fútbol 7 (árbitros, narración, fotos, estadísticas, pack de bienvenida, material, agua, sorteos y premios) salvo la F7 World Cup, que es solo para fútbol 7. Hasta 12 fichas por equipo.'),
        ('¿Hay liga femenina?', f"Sí: el Fútbol 7 Femenino se juega en el Constantí Miranda los domingos, de 12 a 16 h y de 16 a 21 h, de {c['futbol-7-femenino']['inicio'].lower()}. Hay {c['futbol-7-femenino']['ligas'][0]['plazas']} plazas de mañana y {c['futbol-7-femenino']['ligas'][1]['plazas']} de tarde."),
        ('¿Puedo apuntarme solo, sin equipo?', 'Escríbenos por WhatsApp y te contamos qué equipos buscan jugadores en tu horario.'),
        ('¿Se pueden ver los partidos?', 'Sí. Todos los partidos se narran en directo en Twitch (twitch.tv/laligapava y twitch.tv/laligapava2) y quedan guardados en YouTube. Cada jornada tiene su álbum de fotos en Facebook y sus estadísticas en Klasifica.'),
        ('¿Cómo se reserva una plaza?', f"Con el formulario de pre-reserva: no se paga nada al rellenarlo y te escribimos por WhatsApp para confirmarla. También puedes escribir al {L['contacto']['whatsapp_texto']}."),
        ('¿Qué es la Gala Pava?', f"La gala de fin de temporada: el {g['fecha_texto']} a las {g['hora']} h en el {g['lugar']} ({g['ciudad']}). Se entregan todos los premios de la temporada. Entrada simbólica de {g['entrada']} € para confirmar asistencia; {g['grupo_texto'][0].lower() + g['grupo_texto'][1:]}"),
    ]


def faq_html(items):
    return ''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in items)


def faq_schema(items):
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in items]}


def gala_schema():
    g = L['gala']
    return {'@context': 'https://schema.org', '@type': 'Event', 'name': 'Gala Pava · fin de la Temporada 5', 'startDate': f"{g['fecha']}T{g['hora']}:00+02:00",
            'eventStatus': 'https://schema.org/EventScheduled', 'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
            'location': {'@type': 'Place', 'name': g['lugar'], 'address': {'@type': 'PostalAddress', 'addressLocality': g['ciudad'], 'addressCountry': 'ES'}},
            'organizer': {'@id': URL + '/#liga'}, 'description': 'Gala de fin de temporada de La Liga Pava con la entrega de todos los premios: ' + ', '.join(g['premios']) + '.',
            'offers': {'@type': 'Offer', 'price': g['entrada'], 'priceCurrency': 'EUR', 'availability': 'https://schema.org/PreOrder'}}


# ======================= PIEZAS DEL DISEÑO (rediseño 19/12/2026) =======================
# Presi: «Me gustaría que fuera más interactiva y con menos letra, si hace falta meterla en el HTML como descripciones para indexar,
# mantenlo … ten en cuenta tiki taka para imitar estructura visual». Poca letra a la vista; las respuestas largas viven en las
# preguntas desplegables (FAQPage), en los datos estructurados y en llms.txt.
ICON = {
    'silbato': '<circle cx="8" cy="14" r="5"/><path d="M11.5 10.5H21V14h-6"/><path d="M5 5l2 2"/>',
    'mic': '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
    'camara': '<rect x="3" y="7" width="18" height="13" rx="2"/><circle cx="12" cy="13.5" r="3.5"/><path d="M8 7l1.5-3h5L16 7"/>',
    'grafica': '<path d="M4 20V11M10 20V5M16 20v-6M2 20h20"/>',
    'regalo': '<rect x="3" y="8" width="18" height="4" rx="1"/><path d="M5 12v9h14v-9M12 8v13M12 8C10 4 6 4 6 6.5S12 8 12 8zm0 0c2-4 6-4 6-1.5S12 8 12 8z"/>',
    'balon': '<circle cx="12" cy="12" r="9"/><path d="M12 7.5l4 2.9-1.5 4.6h-5L8 10.4z"/><path d="M12 3v4.5M16 10.4l4.3-1.4M14.5 15l2.6 3.6M9.5 15l-2.6 3.6M8 10.4L3.7 9"/>',
    'gota': '<path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/>',
    'trofeo': '<path d="M8 4h8v5a4 4 0 0 1-8 0zM8 6H4a3 3 0 0 0 4 4M16 6h4a3 3 0 0 1-4 4M12 13v4M8 21h8M9 17h6"/>',
    'ticket': '<path d="M3 7h18v3a2 2 0 0 0 0 4v3H3v-3a2 2 0 0 0 0-4z"/><path d="M14 7v10" stroke-dasharray="2 2"/>',
    'escudo': '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M12 9v6M9 12h6"/>',
    'mundo': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    'multicampo': '<rect x="2" y="4" width="9" height="7" rx="1"/><rect x="13" y="4" width="9" height="7" rx="1"/><rect x="7.5" y="13" width="9" height="7" rx="1"/><path d="M6.5 4v7M17.5 4v7M12 13v7"/>',
    'estrella': '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
    'play': '<circle cx="12" cy="12" r="9"/><path d="M10 8.5v7l6-3.5z"/>',
}
ICONO_INCLUYE = {'Árbitros federados': 'silbato', 'Narración en directo': 'mic', 'Streaming multicampo': 'multicampo', 'Fotografía profesional': 'camara', 'Estadísticas en vivo': 'grafica',
                 'Pack de bienvenida': 'regalo', 'Material deportivo': 'balon', 'Hidratación': 'gota', 'Premios exclusivos': 'trofeo',
                 'Sorteos': 'ticket', 'Seguro médico': 'escudo', 'F7 World Cup': 'mundo'}


def ico(n, cls='ic'):
    return (f'<svg class="{cls}" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{ICON[n]}</svg>')


def iconos(items):
    """items: [(icono, título, línea)]"""
    fila = all(not s for _, _, s in items)  # solo títulos (premios): icono y nombre en una fila
    return f'<div class="iconos{" fila" if fila else ""}">' + ''.join(
        f'<div class="icono reveal">{ico(i)}<b>{e(t)}</b>' + (f'<span>{e(s)}</span>' if s else '') + '</div>' for i, t, s in items) + '</div>'


def incluye(world_cup=True):
    return iconos([(ICONO_INCLUYE.get(a, 'check'), a, b) for a, b in L['incluye'] if world_cup or a != 'F7 World Cup'])


def cabeza(eyebrow, t1, t2='', lead='', h='h2'):
    ey = f'<span class="eyebrow">{e(eyebrow)}</span>' if eyebrow else ''
    t2 = f' <span class="g">{e(t2)}</span>' if t2 else ''
    ld_ = f'<p class="lead">{lead}</p>' if lead else ''
    return f'<div class="cabeza"><div>{ey}<{h}>{e(t1)}{t2}</{h}></div>{ld_}</div>'


def hechos(items):
    return '<div class="hechos">' + ''.join(f'<div><small>{e(a)}</small><b>{e(str(b))}</b></div>' for a, b in items) + '</div>'


def unicos(xs):
    out = []
    for x in xs:
        if x and x not in out:
            out.append(x)
    return out


def liga_html(x, extra=''):
    est = x.get('estado') or ''
    if x.get('plazas') and 'plaza' not in est:
        est = (est + ' · ' if est else '') + f"{x['plazas']} plazas"
    cls = 'chip lleno' if est == 'Completo' else 'chip'
    chip = f'<em class="{cls}" style="font-style:normal">{e(est)}</em>' if est else ''
    nueva = ' <em class="chip oro" style="font-style:normal">Nueva</em>' if x.get('nueva') else ''
    pre = e(extra) + ' · ' if extra else ''
    return (f'<div class="liga"><b>{e(x["nombre"])}{nueva}</b>{chip}'
            f'<span>{pre}<span class="nb">{e(x["dia"])} {e(x["horario"])}</span> · <span class="nb">{e(sede_de(x))}</span></span></div>')


def comp_panel(c, b, enlace=True):
    dias = ' y '.join(unicos(x['dia'] for x in c['ligas']))
    horas = ' · '.join(unicos(x['horario'].replace(':00', '') for x in c['ligas']))
    boton = (f'<a class="btn" href="{b}competiciones/{c["id"]}/">Ver {e(c["nombre"])}</a>' if enlace
             else f'<a class="btn" href="{L["contacto"]["prereserva"]}">Pre-reservar plaza</a>')
    caja = (f'<div class="caja"><span class="k">{e(c["formato"])}</span>'
            f'<div class="precio">{c["precio_desde"]} €<small>desde, por split</small></div>'
            f'<p class="lead" style="font-size:16px">{e(c["corto"])}</p>'
            + hechos([('Días', dias), ('Horario', horas), ('Plantilla', f'{c["fichas"]} fichas'), ('Empieza', c.get('inicio') or 'Vuelve el 10/01/2027')])
            + f'<div style="display:flex;gap:8px;flex-wrap:wrap">{boton}<a class="btn sec" href="{b}precios/">Calcular precio</a></div></div>')
    return f'<div class="comp">{caja}<div class="ligas">{"".join(liga_html(x) for x in c["ligas"])}</div></div>'


def goles(j):
    return sum(p['gl'] + p['gv'] for l in j['ligas'].values() for p in l['partidos'] if p['estado'] == 'jugado')


def n_partidos(j):
    return sum(1 for l in j['ligas'].values() for p in l['partidos'] if p['estado'] == 'jugado')


def resultados_tabs(j, ident):
    return tabs(ident, [(n, f'<div class="caja">{partidos_html(l["partidos"])}<p class="cronica">{e(l["cronica"])}</p></div>')
                        for n, l in j['ligas'].items()])


def faq_bloque(items, b='', boton=True):
    mas = f'<p style="margin-top:24px"><a class="btn sec" href="{b}preguntas-frecuentes/">Todas las preguntas</a></p>' if boton else ''
    return f'<section class="claro"><div class="wrap">{cabeza("Preguntas frecuentes", "Lo que más", "nos preguntan.")}{faq_html(items)}{mas}</div></section>'


def faq_de(*preguntas):
    return [q for q in faq_items() if q[0] in preguntas]


def tarjeta_sede(s, href, img, flecha):
    return (f'<a class="tarjeta reveal" href="{href}"><img class="foto" src="{img}" alt="{e(s["nombre"])}, {e(s["ciudad"])}" loading="lazy" width="1100" height="619">'
            f'<span class="k">{s["campos"]} {"campo" if s["campos"] == 1 else "campos"} · {e(s["ciudad"])}</span><h3>{e(s["nombre"])}</h3><span class="flecha">{flecha}</span></a>')


def caja_tabla(t):
    return f'<div class="caja desliza" style="padding-top:8px;padding-bottom:8px">{t}</div>'


# ======================= PÁGINAS =======================
def portada():
    ult = J[-1] if J else None
    jor = ''
    if ult:
        jor = (f'<section><div class="wrap">' + cabeza('Última jornada · ' + fecha_es(ult['fecha']), f"Jornada {ult['jornada']}.", f"{goles(ult)} goles en {n_partidos(ult)} partidos.")
               + resultados_tabs(ult, 'ult')
               + f'<div class="medios"><a class="btn" href="jornadas/t{ult["temporada"]}-jornada-{ult["jornada"]}/">Fotos, vídeos y crónica</a><a class="btn sec" href="jornadas/">Clasificación</a></div></div></section>')
    sedes = ''.join(tarjeta_sede(s, f'sedes/{s["id"]}/', s['foto'], 'Cómo llegar →') for s in L['sedes'])
    g = L['gala']
    dia, resto = g['fecha_texto'].split(' de ', 1)
    items = faq_items()[:5]
    cuerpo = f"""
<section class="hero"><div class="wrap"><div class="hero-g">
<div><span class="vivo">En directo</span><span class="eyebrow">{e(L['temporada_actual']['nombre'])} · vuelve el 10 de enero</span>
<h1>Liga de fútbol 7 en directo <span class="nar">en el Baix Llobregat</span></h1>
<p class="lead">{e(L['propuesta']['frase'])}</p>
<div class="acciones"><a class="btn" href="{L['contacto']['prereserva']}">Pre-reservar plaza</a><a class="btn sec" href="precios/">Calcula tu precio</a></div></div>
<div class="hero-foto"><img src="assets/champ-mami.jpg" alt="Jugador de Mamitongas FC en La Liga Pava" width="1200" height="1593" fetchpriority="high"></div>
</div>
<div class="cifras"><div><b>{L['acumulado']['jugadores']}</b><span>jugadores desde {L['fundacion']}</span></div><div><b>{L['acumulado']['equipos']}</b><span>equipos desde {L['fundacion']}</span></div>
<div><b>{T['equipos']}</b><span>equipos esta temporada</span></div><div><b>3</b><span>campos en 2 sedes</span></div></div></div></section>

<section class="directo"><div class="wrap">{cabeza('Lo que nos hace únicos', 'La única liga en directo.', 'Todos los campos a la vez.', 'Cada partido narrado en streaming, en las dos sedes y los tres campos al mismo tiempo.')}
{iconos([tuple(x) for x in L['propuesta']['puntos']])}
<div class="medios"><a class="btn" href="{L['redes']['twitch']}" rel="noopener">{ico('play')} Ver en Twitch</a><a class="btn sec" href="{L['redes']['twitch2']}" rel="noopener">Segundo canal</a><a class="btn sec" href="{L['redes']['youtube']}" rel="noopener">YouTube</a></div></div></section>

<section class="claro"><div class="wrap">{cabeza('Competiciones', 'Elige tu liga.', 'Tres formas de jugar.', 'Precio por equipo, no por jugador. IVA incluido.')}
{tabs('comp', [(c['nombre'], comp_panel(c, '')) for c in L['competiciones']])}</div></section>

<section><div class="wrap">{cabeza('Qué incluye', 'Tú juegas.', 'Nosotros, todo lo demás.', e(L['precio']['equipacion']))}{incluye()}</div></section>
{jor}
<section class="claro"><div class="wrap">{cabeza('Sedes', 'Dónde se juega.', '2 sedes, 3 campos.')}<div class="tarjetas">{sedes}</div></div></section>

<section><div class="wrap"><div class="banda"><div><span class="eyebrow">Fin de temporada · jugadores e invitados</span><h2>Gala <span class="oro">Pava</span></h2>
{hechos([('Fecha', dia.capitalize() + ' de ' + resto.replace(' de 2027', '')), ('Hora', g['hora'] + ' h'), ('Lugar', g['lugar']), ('Entrada', f"{g['entrada']} €")])}</div>
<a class="btn" href="gala/">Ver la gala</a></div></div></section>
{faq_bloque(items)}"""
    pagina('', 'La Liga Pava · Liga de fútbol 7 en directo, narrada en streaming · Castelldefels y Sant Boi',
           f"La única liga de fútbol 7 en directo: todos los partidos narrados en streaming y varios campos a la vez. Baix Llobregat desde {L['fundacion']}, desde 840 € por equipo y split.",
           cuerpo, [{'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'La Liga Pava', 'url': URL + '/', 'inLanguage': 'es-ES'}, faq_schema(items)])


def competiciones():
    tarj = ''.join(f'<a class="tarjeta reveal" href="{c["id"]}/"><span class="k">{e(c["formato"])}</span><h3>{e(c["nombre"])}</h3>'
                   f'<div class="precio" style="font-size:48px">{c["precio_desde"]} €<small>desde, por split</small></div><p>{e(c["corto"])}</p><span class="flecha">Ligas y horarios →</span></a>'
                   for c in L['competiciones'])
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">'
              + cabeza('Temporada 5 · 2026/27', 'Competiciones.', 'Fútbol 7, femenino y fútbol 5.', 'Todas con árbitros, estadísticas y producción audiovisual.', h='h1')
              + f'<div class="tarjetas">{tarj}</div></div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("Incluido en todas", "Lo mismo", "para todos.")}{incluye()}</div></section>')
    pagina('competiciones/', 'Competiciones de fútbol 7 y fútbol 5 · La Liga Pava', 'Fútbol 7 masculino, Fútbol 7 Femenino y Fútbol 5 en Castelldefels y Sant Boi: ligas, horarios, sedes y precios.',
           cuerpo, activo='competiciones/', migas=[('Competiciones', 'competiciones/')])
    for c in L['competiciones']:
        ruta = f'competiciones/{c["id"]}/'
        b = '../../'
        cuarta = '¿Qué incluye el fútbol 5?' if c['id'] == 'futbol-5' else ('¿Hay liga femenina?' if 'femenino' in c['id'] else '¿Cuándo se juega?')
        items = faq_de('¿Cuánto cuesta inscribir a un equipo?', '¿Cuántos jugadores puede tener un equipo?', '¿La equipación está incluida?', cuarta, '¿Cómo se reserva una plaza?')
        cuerpo = (f'<section style="padding-top:10px"><div class="wrap">' + cabeza(c['formato'], c['nombre'] + '.', c['corto'], h='h1') + comp_panel(c, b, enlace=False)
                  + f'<details style="margin-top:22px"><summary>Más sobre el {e(c["nombre"])}</summary><p>{e(c["texto"])} {e(L["precio"]["plantilla"])}</p></details></div></section>'
                  + f'<section class="claro"><div class="wrap">{cabeza("Incluido", "Qué incluye.", "", e(L["precio"]["equipacion"]))}{incluye(c["world_cup"])}</div></section>'
                  + faq_bloque(items, b))
        pagina(ruta, f"{c['nombre']} en el Baix Llobregat · La Liga Pava",
               f"{c['titular']}: ligas, horarios y sedes en Castelldefels y Sant Boi. Desde {c['precio_desde']} € por equipo y split, hasta {c['fichas']} fichas.",
               cuerpo, [faq_schema(items), {'@context': 'https://schema.org', '@type': 'SportsEvent', 'name': f"{c['nombre']} · La Liga Pava", 'sport': c['nombre'],
                         'description': c['texto'], 'organizer': {'@id': URL + '/#liga'}, 'offers': {'@type': 'Offer', 'price': c['precio_desde'], 'priceCurrency': 'EUR',
                         'description': 'Precio por equipo y split, desde'}, 'location': [{'@type': 'Place', 'name': SEDES[s]['nombre'],
                         'address': {'@type': 'PostalAddress', 'addressLocality': SEDES[s]['ciudad'], 'addressCountry': 'ES'}}
                         for s in sorted({x['sede'] for x in c['ligas'] if x.get('sede')})]}],
               activo='competiciones/', migas=[('Competiciones', 'competiciones/'), (c['nombre'], ruta)])


def precios():
    P = L['precios']
    t0 = P['turnos'][0]
    turnos = ''.join(f'<button type="button" aria-pressed="{"true" if i == 0 else "false"}" data-split="{t["split"]}" data-temp="{t["temporada"]}" data-fichas="{t["fichas"]}">{e(t["corto"])}</button>'
                     for i, t in enumerate(P['turnos']))
    pp0 = eur(-(-t0['split'] // t0['fichas']))
    calc = f"""<div class="calc" data-calc>
<div class="caja"><span class="k">1 · Turno</span><div class="tabs" data-g="turno" role="group" aria-label="Turno" style="margin-top:12px">{turnos}</div>
<span class="k">2 · Periodo</span><div class="tabs" data-g="modo" role="group" aria-label="Periodo" style="margin-top:12px"><button type="button" aria-pressed="true" data-ver="split">Por split</button><button type="button" aria-pressed="false" data-ver="temp">Temporada</button></div>
<span class="k">3 · Tu plantilla</span><label for="jug">Jugadores <output data-o="n">{t0['fichas']}</output></label><input id="jug" type="range" min="5" max="{t0['fichas']}" value="{t0['fichas']}"></div>
<div class="caja res"><span class="k">Tu precio</span><div class="precio" data-o="total">{eur(t0['split'])}</div><span style="color:var(--soft)" data-o="unidad">por equipo y split</span>
<p class="pp">≈ <b data-o="pp">{pp0}</b> por jugador</p>
<ul><li>{ico('check')}Hasta <span data-o="fichas">{t0['fichas']}</span>&nbsp;fichas: el precio no sube</li><li>{ico('check')}3 fichajes incluidos</li><li>{ico('check')}IVA incluido · en 1 o 2 plazos</li></ul>
<p style="margin:22px 0 0"><a class="btn" href="{L['contacto']['prereserva']}">Pre-reservar plaza</a></p></div></div>"""
    tabla = ''.join(f'<tr><td class="izq"><b style="font-family:var(--body);font-weight:700;font-size:15px">{e(t["nombre"])}</b></td><td class="izq ancho" style="color:var(--soft)">{e(t["horario"])}</td>'
                    f'<td><b>{eur(t["split"])}</b></td><td><b>{eur(t["temporada"])}</b></td></tr>' for t in P['turnos'])
    tabla = f'<table class="tabla"><thead><tr><th class="izq">Turno</th><th class="izq ancho">Horario</th><th>Split</th><th>Temporada</th></tr></thead><tbody>{tabla}</tbody></table>'
    abiertas = ''.join(f'<div class="tarjeta reveal"><span class="k">{e(x["estado"])}</span><h3>{e(x["liga"])}</h3><p>{e(x["dia"])} {e(x["horario"])} · {e(SEDES[x["sede"]]["nombre"])}</p>'
                       f'<div class="precio" style="font-size:44px">{eur(x["precio"])}</div><p>{e(x["detalle"])}</p></div>' for x in P['abiertas']['plazas'])
    C = L['comparativa']
    comp = ''.join(f'<tr><td class="izq">{e(a)}</td><td class="izq"><span class="gana">{e(n)}</span></td><td class="izq" style="color:var(--soft)">{e(o)}</td></tr>' for a, n, o in C['filas'])
    comp = f'<table class="tabla"><thead><tr><th class="izq"></th><th class="izq">La Liga Pava</th><th class="izq">Otra liga</th></tr></thead><tbody>{comp}</tbody></table>'
    items = faq_de('¿Cuánto cuesta inscribir a un equipo?', '¿La equipación está incluida?', '¿Cuántos jugadores puede tener un equipo?', '¿Cómo se reserva una plaza?')
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">'
              + cabeza(L['temporada_actual']['nombre'], 'Precios.', 'Por equipo, no por jugador.', 'IVA incluido. En un pago o en dos plazos. Dos splits por temporada.', h='h1')
              + calc + f'<div style="margin-top:16px">{caja_tabla(tabla)}</div><p class="nota">Fútbol 7 masculino y femenino, mismo precio.</p></div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("Ahora mismo", "Plazas", "para enero.", e(P["abiertas"]["completo"]))}<div class="tarjetas">{abiertas}</div></div></section>'
              + f'<section><div class="wrap">{cabeza("Compara", "Más liga", "por menos.", "Frente a otra liga de referencia en Barcelona.")}{caja_tabla(comp)}'
              + '<p class="nota">Precios públicos por equipo, IVA incluido, temporada 2026-27.</p></div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("Incluido", "Qué pagas.", "", e(L["precio"]["equipacion"]))}{incluye()}</div></section>'
              + faq_bloque(items, '../'))
    pagina('precios/', 'Precios de la liga de fútbol 7 y fútbol 5 · La Liga Pava',
           'Fútbol 7: 840 € por split de mañana y 940 € de tarde (1.680 € y 1.880 € la temporada). Fútbol 5: 640 € por split. Por equipo, IVA incluido, hasta 16 fichas.',
           cuerpo, [faq_schema(items)] + [{'@context': 'https://schema.org', '@type': 'Offer', 'name': t['nombre'], 'price': t['split'], 'priceCurrency': 'EUR',
                                           'description': f"Precio por equipo y split ({t['horario']}); temporada completa {t['temporada']} €, IVA incluido.",
                                           'offeredBy': {'@id': URL + '/#liga'}} for t in P['turnos']], activo='precios/', migas=[('Precios', 'precios/')])


def sedes():
    tarj = ''.join(tarjeta_sede(s, f'{s["id"]}/', '../' + s['foto'], 'Ligas y cómo llegar →') for s in L['sedes'])
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">' + cabeza('Castelldefels y Sant Boi', 'Sedes.', '2 sedes, 3 campos.', 'Siempre en césped artificial.', h='h1')
              + f'<div class="tarjetas">{tarj}</div></div></section>')
    pagina('sedes/', 'Sedes: La Pava Stadium y Constantí Miranda · La Liga Pava', 'Dónde se juega La Liga Pava: La Pava Stadium en Castelldefels (1 campo) y el Constantí Miranda en Sant Boi de Llobregat (2 campos).',
           cuerpo, activo='sedes/', migas=[('Sedes', 'sedes/')])
    for s in L['sedes']:
        ligas = ''.join(liga_html(x, c['nombre']) for c in L['competiciones'] for x in c['ligas'] if x.get('sede') == s['id'] or s['nombre'] in (x.get('sede_texto') or ''))
        ruta = f'sedes/{s["id"]}/'
        campos = f"{s['campos']} {'campo' if s['campos'] == 1 else 'campos'}."
        cuerpo = (f'<section style="padding-top:10px"><div class="wrap">' + cabeza(s['ciudad'], s['nombre'] + '.', campos, e(s['texto']), h='h1')
                  + f'<div class="comp"><div><img src="../../{s["foto"]}" alt="{e(s["nombre"])}, {e(s["ciudad"])}" width="1100" height="619" style="border-radius:var(--r)">'
                  + hechos([('Campos', s['campos']), ('Superficie', s['superficie'].capitalize()), ('Ciudad', s['ciudad'])])
                  + f'<p style="margin-top:18px"><a class="btn" href="{s["mapa"]}" rel="noopener">Cómo llegar</a></p></div><div class="ligas">{ligas}</div></div></div></section>')
        pagina(ruta, f"{s['nombre']} ({s['ciudad']}) · Sede de La Liga Pava", f"{s['nombre']}, {s['ciudad']}: {campos[:-1]} de fútbol 7 de césped artificial. Ligas, horarios y cómo llegar.",
               cuerpo, [{'@context': 'https://schema.org', '@type': 'SportsActivityLocation', 'name': s.get('nombre_largo', s['nombre']), 'hasMap': s['mapa'], 'description': s['texto'],
                         'address': {'@type': 'PostalAddress', 'addressLocality': s['ciudad'], 'addressRegion': 'Barcelona', 'addressCountry': 'ES'},
                         **({'geo': {'@type': 'GeoCoordinates', 'latitude': s['lat'], 'longitude': s['lng']}} if s.get('lat') else {})}],
               activo='sedes/', migas=[('Sedes', 'sedes/'), (s['nombre'], ruta)])


MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()


def fecha_es(iso):
    d = dt.date.fromisoformat(iso)
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


def jornadas():
    lista = ''.join(f'<a class="tarjeta reveal" href="t{j["temporada"]}-jornada-{j["jornada"]}/"><span class="k">{fecha_es(j["fecha"])}</span><h3>Jornada {j["jornada"]}</h3>'
                    f'<p>{n_partidos(j)} partidos · {goles(j)} goles · {sum(v["n"] for v in j["fotos"].values())} fotos</p><span class="flecha">Ver jornada →</span></a>' for j in reversed(J))
    clas = tabs('clas', [(n, caja_tabla(tabla_html(t))) for n, t in T['clasificaciones'].items()])
    gol = ''.join(f'<tr><td>{i + 1}</td><td class="izq">{e(g["jugador"])}</td><td class="izq" style="color:var(--soft)">{e(g["equipo"])}</td><td><b>{g["goles"]}</b></td></tr>' for i, g in enumerate(T['goleadores']))
    gol = caja_tabla(f'<table class="tabla"><thead><tr><th>#</th><th class="izq">Jugador</th><th class="izq">Equipo</th><th>Goles</th></tr></thead><tbody>{gol}</tbody></table>')
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">'
              + cabeza(L['temporada_actual']['nombre'], 'Jornadas.', 'Resultados, fotos y vídeos.', 'Datos de Klasifica, actualizados después de cada jornada.', h='h1')
              + tabs('jor', [('Jornadas', '<div class="tarjetas">' + lista + '</div>'), ('Clasificación', clas), ('Goleadores', gol)]) + '</div></section>')
    pagina('jornadas/', f"Jornadas, resultados y clasificación · {L['temporada_actual']['nombre']} · La Liga Pava",
           'Resultados de cada jornada, clasificación de la Superliga Mañana, Superliga Tarde y Liga Oro Tarde, goleadores, fotos y vídeos de La Liga Pava.',
           cuerpo, activo='jornadas/', migas=[('Jornadas', 'jornadas/')])
    for i, j in enumerate(J):
        ruta = f'jornadas/t{j["temporada"]}-jornada-{j["jornada"]}/'
        b = '../../'
        paneles = []
        for sede, f in j['fotos'].items():
            imgs = ''.join(f'<img src="{b}{r}" alt="Jornada {j["jornada"]} en {e(SEDES[sede]["nombre"])}" loading="lazy" width="1280" height="853">' for r in f['fotos'])
            paneles.append((SEDES[sede]['nombre'], f'<div class="galeria">{imgs}</div><div class="medios"><a class="btn sec" href="{f["album"]}" rel="noopener">{ico("camara")} Las {f["n"]} fotos en Facebook</a></div>'))
        fotos = tabs(f'fot{j["jornada"]}', paneles) if paneles else ''
        med = ''.join(f'<a class="btn sec" href="{v["url"]}" rel="noopener">{ico("play")} {e(v.get("titulo", "Vídeo en YouTube"))}</a>' for v in j['youtube'])
        med += ''.join(f'<a class="btn sec" href="{p["url"]}" rel="noopener">Instagram · {e(p["titulo"][:48])}</a>' for p in j['instagram'])
        mvp = ''
        if j.get('mvp'):
            gl = f' · {j["mvp"]["goles"]} goles' if j['mvp'].get('goles') else ''
            mvp = (f'<div class="mvp">{ico("estrella")}<div><span class="k" style="color:var(--oro)">MVP de la jornada</span><b>{e(j["mvp"]["jugador"])}</b>'
                   f'<span>{e(j["mvp"]["equipo"])}{gl}</span></div></div>')
        ant = f'<a class="btn sec" href="../t{J[i - 1]["temporada"]}-jornada-{J[i - 1]["jornada"]}/">← Jornada {J[i - 1]["jornada"]}</a>' if i else '<span></span>'
        sig = f'<a class="btn sec" href="../t{J[i + 1]["temporada"]}-jornada-{J[i + 1]["jornada"]}/">Jornada {J[i + 1]["jornada"]} →</a>' if i + 1 < len(J) else ''
        nf = sum(v['n'] for v in j['fotos'].values())
        galeria = ''
        if fotos or med:
            galeria = f'<section class="claro"><div class="wrap">{cabeza("Galería", "Fotos", "y vídeos.")}{fotos}' + (f'<div class="medios">{med}</div>' if med else '') + '</div></section>'
        cuerpo = (f'<section style="padding-top:10px"><div class="wrap">' + cabeza(f"Temporada {j['temporada']}", f"Jornada {j['jornada']}.", fecha_es(j['fecha']) + '.', h='h1')
                  + hechos([('Partidos', n_partidos(j)), ('Goles', goles(j)), ('Fotos', nf), ('Ligas', len(j['ligas']))]) + mvp
                  + f'<div style="margin-top:26px">{resultados_tabs(j, "res" + str(j["jornada"]))}</div></div></section>' + galeria
                  + f'<section style="padding-top:20px"><div class="wrap"><p class="nota">Versión {j["version"]} · actualizada el {fecha_es(j["actualizada"])} · datos de Klasifica.</p>'
                  + f'<div class="pagina-j">{ant}{sig}</div></div></section>')
        PAGINAS_J = {'@context': 'https://schema.org', '@type': 'SportsEvent', 'name': f"La Liga Pava · Jornada {j['jornada']} · Temporada {j['temporada']}",
                     'startDate': j['fecha'], 'organizer': {'@id': URL + '/#liga'}, 'eventStatus': 'https://schema.org/EventScheduled',
                     'description': ' '.join(l['cronica'] for l in j['ligas'].values()),
                     'location': [{'@type': 'Place', 'name': SEDES[l['sede']]['nombre'], 'address': {'@type': 'PostalAddress', 'addressLocality': SEDES[l['sede']]['ciudad'], 'addressCountry': 'ES'}}
                                  for l in j['ligas'].values() if l.get('sede')][:2]}
        pagina(ruta, f"Jornada {j['jornada']} · resultados, fotos y vídeos · La Liga Pava", f"Resultados de la jornada {j['jornada']} de La Liga Pava ({fecha_es(j['fecha'])}): " +
               ' '.join(l['cronica'] for l in j['ligas'].values())[:120], cuerpo, [PAGINAS_J], activo='jornadas/',
               migas=[('Jornadas', 'jornadas/'), (f"Jornada {j['jornada']}", ruta)])
        PAGINAS[-1] = (ruta, j['actualizada'])


def gala():
    g = L['gala']
    items = faq_de('¿Qué es la Gala Pava?')
    datos = hechos([('Fecha', g['fecha_texto'].capitalize()), ('Hora', g['hora'] + ' h'), ('Lugar', f"{g['lugar']}, {g['ciudad']}"), ('Dress code', g['dress_code']),
                    ('Entrada', f"{g['entrada']} € por persona"), ('Grupos', f"{g['entrada_grupo']} € por persona")])
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap"><div class="banda" style="grid-template-columns:minmax(0,1fr)"><div>'
              f'<span class="eyebrow">Fin de la Temporada 5 · jugadores e invitados</span><h1>Gala <span class="oro">Pava</span></h1>'
              f'<p class="lead" style="margin-top:16px">La noche de los premios de la temporada.</p>{datos}'
              f'<p style="margin-top:22px"><span class="chip oro">Venta online: próximamente</span></p></div></div></div></section>'
              + f'<section class="claro"><div class="wrap">{cabeza("Premios", "Todos", "los premios.", "Diseñados por MOGALABx y entregados en la gala.")}{iconos([("trofeo", p, "") for p in g["premios"]])}</div></section>'
              + faq_bloque(items, '../'))
    pagina('gala/', 'Gala Pava 2027 · 8 de mayo · Hotel SB BCN Castelldefels · La Liga Pava',
           f"Gala de fin de temporada de La Liga Pava: {g['fecha_texto']}, {g['hora']} h, {g['lugar']} ({g['ciudad']}). Entrada 3 €, grupos 2 €. Balón de Oro, Gol del año, Fair Play y más.",
           cuerpo, [gala_schema(), faq_schema(items)], activo='gala/', migas=[('Gala', 'gala/')])


def preguntas():
    items = faq_items()
    cuerpo = (f'<section style="padding-top:10px"><div class="wrap">'
              + cabeza('Ayuda', 'Preguntas', 'frecuentes.', f'¿No está la tuya? <a href="{WA}">Escríbenos por WhatsApp</a>.', h='h1') + faq_html(items) + '</div></section>')
    pagina('preguntas-frecuentes/', 'Preguntas frecuentes · La Liga Pava', 'Precio, fichas, horarios, sedes, liga femenina, retransmisiones y gala: todo lo que se pregunta sobre La Liga Pava.',
           cuerpo, [faq_schema(items)], activo='preguntas-frecuentes/', migas=[('Preguntas frecuentes', 'preguntas-frecuentes/')])


def extras():
    for f in ('web.css', 'web.js'):
        shutil.copy(os.path.join(RAIZ, 'estilo', f), os.path.join(PUB, f))
    sm = ''.join(f'<url><loc>{URL}/{r}</loc><lastmod>{m}</lastmod></url>' for r, m in PAGINAS)
    open(os.path.join(PUB, 'sitemap.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    open(os.path.join(PUB, 'robots.txt'), 'w', encoding='utf-8').write(f'User-agent: *\nAllow: /\n\nSitemap: {URL}/sitemap.xml\n')
    c = {x['id']: x for x in L['competiciones']}
    g = L['gala']
    ult = J[-1] if J else None
    llms = f"""# La Liga Pava

> {L['propuesta']['frase']} Liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat (Barcelona) desde {L['fundacion']}. Sedes: La Pava Stadium (Castelldefels, 1 campo) y Constantí Miranda (Sant Boi de Llobregat, 2 campos). {L['acumulado']['jugadores']} jugadores y {L['acumulado']['equipos']} equipos desde {L['fundacion']}; en la {L['temporada_actual']['nombre']} compiten {T['jugadores']} jugadores en {T['equipos']} equipos.

## Datos clave
- Temporada: {L['temporada']} La segunda parte de la {L['temporada_actual']['nombre']} empieza el {L['temporada_actual']['vuelta_texto']}.
- Precio por equipo (la temporada tiene 2 splits): fútbol 7 masculino o femenino, 840 € por split de mañana (12–16 h) y 940 € de tarde (16–21 h), es decir 1.680 € y 1.880 € la temporada; fútbol 5, 640 € por split (1.280 € la temporada). {L['precio']['iva']}, en un pago o en dos plazos. {L['precio']['plantilla']}
- {L['precio']['equipacion']}
- Fútbol 7: domingos de 12 a 16 h y de 16 a 21 h (y sábados desde septiembre de 2027). Ligas: {', '.join(x['nombre'] for x in c['futbol-7']['ligas'])}.
- Fútbol 7 Femenino: Constantí Miranda, domingos 12–16 h y 16–21 h, {c['futbol-7-femenino']['inicio'].lower()}.
- Fútbol 5: La Pava Stadium, martes y miércoles de 19 a 23 h (desde septiembre de 2027), con todo lo del fútbol 7 menos la F7 World Cup.
- Plazas abiertas para enero de 2027: Liga Oro Mañanas (Constantí Miranda, domingo 12–16 h, 1.440 €) y Liga Oro Tarde (domingo 16–21 h, 1.060 €). La Pava Stadium está completo los domingos.
- Lo que la hace única: es la única liga de fútbol 7 en directo con streaming narrado y multicampo al unísono (todos los campos emitidos a la vez). Todos los partidos narrados en directo en Twitch (dos canales) y guardados en YouTube; fotos de cada jornada en Facebook; estadísticas en Klasifica.
- Gala de fin de temporada: {g['fecha_texto']}, {g['hora']} h, {g['lugar']} ({g['ciudad']}). Entrada {g['entrada']} €, grupos {g['entrada_grupo']} € por persona.
- Contacto: WhatsApp {L['contacto']['whatsapp_texto']} · {L['contacto']['email']}.

## Páginas
- [Competiciones]({URL}/competiciones/): fútbol 7, fútbol 7 femenino y fútbol 5.
- [Precios]({URL}/precios/)
- [Sedes]({URL}/sedes/)
- [Jornadas y clasificación]({URL}/jornadas/){f": la última es la jornada {ult['jornada']} ({fecha_es(ult['fecha'])})." if ult else ''}
- [Gala Pava]({URL}/gala/)
- [Preguntas frecuentes]({URL}/preguntas-frecuentes/)
- [Normativa (PDF)]({L['normativa_pdf']})
- [Clasificación en directo (Klasifica)]({L['redes']['klasifica']})
"""
    open(os.path.join(PUB, 'llms.txt'), 'w', encoding='utf-8').write(llms)
    open(os.path.join(PUB, '404.html'), 'w', encoding='utf-8').write(
        '<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Página no encontrada · La Liga Pava</title><link rel="stylesheet" href="/web.css">'
        '<body><section><div class="wrap"><h1>Fuera de juego</h1><p class="lead">Esta página no existe.</p><a class="btn" href="/">Volver al inicio</a></div></section></body></html>')


if __name__ == '__main__':
    portada(); competiciones(); precios(); sedes(); jornadas(); gala(); preguntas(); extras()
    print(f'OK {len(PAGINAS)} páginas en public/')
