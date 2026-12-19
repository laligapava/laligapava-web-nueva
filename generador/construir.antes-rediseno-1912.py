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
       'description': f"Liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat desde {L['fundacion']}, con sedes en Castelldefels y Sant Boi de Llobregat.",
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
<meta name="theme-color" content="#F26B1F">
<link rel="icon" href="{b}assets/logo-halcon-opt.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anton&family=Archivo:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap">
<link rel="stylesheet" href="{b}web.css?v={HOY}">
<script>document.documentElement.className='js'</script>
{ld(ORG)}{''.join(ld(s) for s in schema)}
</head><body>
<header class="top"><div class="wrap">
<a class="marca" href="{b or './'}"><img src="{b}assets/logo-halcon-opt.png" alt="" width="36" height="36">LA LIGA PAVA</a>
<button class="hamb" aria-expanded="false" aria-controls="menu">Menú</button>
<ul class="menu" id="menu">{menu}</ul>
<a class="btn" href="{L['contacto']['prereserva']}">Quiero jugar</a>
</div></header>
<main>{('<div class="wrap" style="padding-top:28px">' + mig + '</div>') if mig else ''}{cuerpo}</main>
<footer class="pie"><div class="wrap cols">
<div><h3>La Liga Pava</h3><p>Liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat desde {L['fundacion']}. Sedes en Castelldefels (La Pava Stadium) y Sant Boi de Llobregat (Constantí Miranda). {e(L['lema'])}.</p>
<p>WhatsApp <a href="{WA}">{L['contacto']['whatsapp_texto']}</a> · <a href="mailto:{L['contacto']['email']}">{L['contacto']['email']}</a></p></div>
<div><h3>La liga</h3><ul>{''.join(f'<li><a href="{b}{u}">{n}</a></li>' for n, u in MENU)}<li><a href="{L['normativa_pdf']}" rel="noopener">Normativa (PDF)</a></li></ul></div>
<div><h3>Únete</h3><ul><li><a href="{L['contacto']['prereserva']}">Pre-reservar plaza</a></li><li><a href="{L['contacto']['patrocinio']}">Patrocinar</a></li><li><a href="{L['contacto']['staff']}">Unirme al staff</a></li></ul></div>
<div><h3>Síguenos</h3><ul><li><a href="{L['redes']['instagram']}">Instagram</a></li><li><a href="{L['redes']['twitch']}">Twitch</a></li><li><a href="{L['redes']['youtube']}">YouTube</a></li><li><a href="{L['redes']['facebook']}">Facebook</a></li><li><a href="{L['redes']['klasifica']}">Klasifica</a></li></ul></div>
</div><div class="wrap" style="margin-top:34px;font-size:13px;color:#8d887f">© {dt.date.today().year} La Liga Pava · Producción audiovisual: {e(L['produccion'])} · <a href="{b}privacidad-cookies.html">Privacidad y cookies</a></div></footer>
<div class="barra"><a class="btn" href="{L['contacto']['prereserva']}">Quiero jugar</a><a class="btn sec" href="{WA}">WhatsApp</a></div>
<script src="{b}web.js?v={HOY}" defer></script>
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
    filas = ''.join(f'<tr><td>{x["pos"]}</td><td><span class="eq">{escudo(x.get("escudo"), 22)}{e(x["equipo"])}</span></td>'
                    f'<td>{x["pj"]}</td><td>{x["g"]}</td><td>{x["e"]}</td><td>{x["p"]}</td><td>{x["gf"]}:{x["gc"]}</td><td><b>{x["pts"]}</b></td></tr>' for x in t)
    return (f'<div style="overflow-x:auto"><table class="tabla"><thead><tr><th>#</th><th>Equipo</th><th>PJ</th><th>G</th><th>E</th><th>P</th><th>Goles</th>'
            f'<th>Pts</th></tr></thead><tbody>{filas}</tbody></table></div>')


def faq_items():
    g = L['gala']
    c = {x['id']: x for x in L['competiciones']}
    return [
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


# ======================= PÁGINAS =======================
def portada():
    ult = J[-1] if J else None
    comp = ''.join(tarjeta_comp(c, '') for c in L['competiciones'])
    inc = ''.join(f'<li><b>{e(a)}</b><span>{e(b)}</span></li>' for a, b in L['incluye'])
    sedes = ''.join(f'<a class="tarjeta" href="sedes/{s["id"]}/"><img class="foto-r" src="{s["foto"]}" alt="{e(s["nombre"])}, {e(s["ciudad"])}" loading="lazy" width="1100" height="619">'
                    f'<span class="k">{s["campos"]} {"campo" if s["campos"] == 1 else "campos"} · {e(s["ciudad"])}</span><h3>{e(s["nombre"])}</h3></a>' for s in L['sedes'])
    jor = ''
    if ult:
        ligas = ''.join(f'<div class="tarjeta"><span class="k">{e(n)}</span>{partidos_html(l["partidos"])}</div>' for n, l in ult['ligas'].items())
        jor = f"""<section class="gris"><div class="wrap">
<span class="eyebrow">Última jornada · {fecha_es(ult['fecha'])}</span><h2>Jornada {ult['jornada']}</h2>
<p class="lead">{e(' '.join(l['cronica'] for l in ult['ligas'].values()))}</p>
<div class="jornada-c" style="margin-top:26px">{ligas}</div>
<div class="medios"><a class="btn" href="jornadas/t{ult['temporada']}-jornada-{ult['jornada']}/">Ver la jornada: fotos, vídeos y clasificación</a></div></div></section>"""
    items = faq_items()[:5]
    g = L['gala']
    cuerpo = f"""
<section class="hero"><div class="wrap"><div class="hero-g">
<div><span class="eyebrow">{e(L['temporada_actual']['nombre'])} · Vuelve el {e(L['temporada_actual']['vuelta_texto'])}</span>
<h1>Liga de fútbol 7 amateur <span class="nar">en el Baix Llobregat</span></h1>
<p class="lead" style="margin-top:22px">La Liga Pava es la liga de fútbol 7 y fútbol 5 amateur de Castelldefels y Sant Boi de Llobregat desde {L['fundacion']}: árbitros federados, estadísticas en directo y cada partido narrado y retransmitido. Domingo tras domingo, el Domingo Pavo.</p>
<div class="acciones"><a class="btn" href="{L['contacto']['prereserva']}">Pre-reservar plaza</a><a class="btn sec" href="precios/">Ver precios</a></div></div>
<div class="hero-foto"><img src="assets/champ-mami.jpg" alt="Jugador de Mamitongas FC celebrando en La Liga Pava" width="1200" height="1593" fetchpriority="high"></div>
</div>
<div class="cifras"><div><b>{L['acumulado']['jugadores']}</b><span>jugadores desde {L['fundacion']}</span></div><div><b>{L['acumulado']['equipos']}</b><span>equipos desde {L['fundacion']}</span></div>
<div><b>{T['equipos']}</b><span>equipos esta temporada</span></div><div><b>3</b><span>campos en 2 sedes</span></div></div></div></section>

<section><div class="wrap"><span class="eyebrow">Competiciones</span><h2>Elige tu liga</h2>
<p class="lead">Tres maneras de jugar. Precio por equipo y split (dos por temporada), {L['precio']['iva']}, en un pago o en dos plazos.</p>
<div class="tarjetas" style="margin-top:30px">{comp}</div></div></section>

<section class="oscuro"><div class="wrap"><span class="eyebrow">Qué incluye</span><h2>Tú juegas. <span class="nar">Nosotros, todo lo demás.</span></h2>
<p class="lead">{e(L['precio']['plantilla'])} {e(L['precio']['equipacion'])}</p>
<ul class="lista-check" style="margin-top:30px">{inc}</ul></div></section>
{jor}
<section><div class="wrap"><span class="eyebrow">Sedes</span><h2>Dónde se juega</h2><div class="tarjetas" style="margin-top:30px">{sedes}</div></div></section>

<section class="oscuro"><div class="wrap dos"><div><span class="eyebrow">{e(g['fecha_texto'])} · {g['hora']} h</span><h2>Gala <span class="oro">Pava</span></h2>
<p class="lead" style="margin-top:18px">La temporada se cierra con la gala oficial en el {e(g['lugar'])} ({e(g['ciudad'])}): Balón de Oro, Gol del año, Fair Play y todos los premios. Para jugadores e invitados.</p>
<a class="btn" href="gala/">Toda la info de la gala</a></div>
<ul class="lista-check">{''.join(f'<li><b>{e(p)}</b></li>' for p in g['premios'][:6])}</ul></div></section>

<section><div class="wrap"><span class="eyebrow">Preguntas frecuentes</span><h2>Lo que más nos preguntan</h2><div style="margin-top:20px">{faq_html(items)}</div>
<p style="margin-top:22px"><a class="btn sec" href="preguntas-frecuentes/">Todas las preguntas</a></p></div></section>"""
    pagina('', 'La Liga Pava · Liga de fútbol 7 amateur en Castelldefels y Sant Boi (Baix Llobregat)',
           f"Liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat desde {L['fundacion']}. Domingos en Castelldefels y Sant Boi, desde 840 € por equipo y split, árbitros federados y partidos narrados en directo.",
           cuerpo, [{'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'La Liga Pava', 'url': URL + '/', 'inLanguage': 'es-ES'}, faq_schema(items)])


def competiciones():
    b = '../'
    cuerpo = f"""<section style="padding-top:20px"><div class="wrap"><span class="eyebrow">Competiciones</span><h1>Competiciones</h1>
<p class="lead" style="margin-top:18px">Fútbol 7 masculino los domingos, la nueva liga de Fútbol 7 Femenino y Fútbol 5 entre semana. Todas con liga, árbitros, estadísticas y producción audiovisual.</p>
<div class="tarjetas" style="margin-top:34px">{''.join(tarjeta_comp(c, b) for c in L['competiciones'])}</div></div></section>"""
    pagina('competiciones/', 'Competiciones de fútbol 7 y fútbol 5 · La Liga Pava', 'Fútbol 7 masculino, Fútbol 7 Femenino y Fútbol 5 en Castelldefels y Sant Boi: ligas, horarios, sedes y precios.',
           cuerpo, activo='competiciones/', migas=[('Competiciones', 'competiciones/')])
    for c in L['competiciones']:
        ruta = f'competiciones/{c["id"]}/'
        b = '../../'
        plazas_col = any(x.get('plazas') or x.get('estado') for x in c['ligas'])
        filas = ''.join(f"<tr><td>{e(x['nombre'])}{' <span class=chip>Nueva</span>' if x.get('nueva') else ''}</td><td>{e(x['dia'])}</td><td>{e(x['horario'])}</td>"
                        f"<td>{e(x.get('sede_texto') or (SEDES[x['sede']]['nombre'] + ', ' + SEDES[x['sede']]['ciudad']))}</td>"
                        + (f"<td>{e(x.get('estado', ''))}{(' · ' + str(x['plazas']) + ' plazas') if x.get('plazas') else ''}</td>" if plazas_col else '')
                        + '</tr>' for x in c['ligas'])
        notas = ''.join(f"<p>{e(x['nota'])}</p>" for x in c['ligas'] if x.get('nota'))
        inc = ''.join(f'<li><b>{e(a)}</b><span>{e(b2)}</span></li>' for a, b2 in L['incluye'] if c['world_cup'] or a != 'F7 World Cup')
        cuerpo = f"""<section style="padding-top:20px"><div class="wrap dos" style="align-items:start">
<div><span class="eyebrow">{e(c['formato'])}{(' · ' + e(c['inicio'])) if c.get('inicio') else ''}</span><h1>{e(c['nombre'])}</h1>
<p class="lead" style="margin-top:18px">{e(c['texto'])}</p>
<div class="acciones" style="display:flex;gap:12px;flex-wrap:wrap;margin-top:24px"><a class="btn" href="{L['contacto']['prereserva']}">Pre-reservar plaza</a><a class="btn sec" href="{b}precios/">Precios</a></div></div>
<div class="tarjeta"><span class="k">Precio</span><div class="precio">{c['precio_desde']} €<small>desde, por equipo y split</small></div>
<ul><li>{e(L['precio']['iva'])}</li><li>{e(L['precio']['pago'])}</li><li>Hasta {c['fichas']} fichas y {c['fichajes']} fichajes incluidos</li><li>El precio no cambia con la plantilla</li></ul></div></div></section>
<section class="gris"><div class="wrap"><span class="eyebrow">Dónde y cuándo</span><h2>Ligas y horarios</h2>
<div style="overflow-x:auto;margin-top:24px"><table class="tabla"><thead><tr><th style="text-align:left">Liga</th><th style="text-align:left">Día</th><th style="text-align:left">Horario</th><th style="text-align:left">Sede</th>{'<th style="text-align:left">Plazas</th>' if plazas_col else ''}</tr></thead>
<tbody>{filas.replace('<td>', '<td style="text-align:left">')}</tbody></table></div>{notas}</div></section>
<section class="oscuro"><div class="wrap"><span class="eyebrow">Incluido</span><h2>Qué incluye</h2><ul class="lista-check" style="margin-top:28px">{inc}</ul>
<p class="lead" style="margin-top:24px">{e(L['precio']['equipacion'])}</p></div></section>"""
        pagina(ruta, f"{c['nombre']} en el Baix Llobregat · La Liga Pava",
               f"{c['titular']}: ligas, horarios y sedes en Castelldefels y Sant Boi. Desde {c['precio_desde']} € por equipo y split, hasta {c['fichas']} fichas.",
               cuerpo, [{'@context': 'https://schema.org', '@type': 'SportsEvent', 'name': f"{c['nombre']} · La Liga Pava", 'sport': c['nombre'],
                         'organizer': {'@id': URL + '/#liga'}, 'offers': {'@type': 'Offer', 'price': c['precio_desde'], 'priceCurrency': 'EUR',
                         'description': 'Precio por equipo y split, desde'}, 'location': [{'@type': 'Place', 'name': SEDES[s]['nombre'],
                         'address': {'@type': 'PostalAddress', 'addressLocality': SEDES[s]['ciudad'], 'addressCountry': 'ES'}}
                         for s in sorted({x['sede'] for x in c['ligas'] if x.get('sede')})]}],
               activo='competiciones/', migas=[('Competiciones', 'competiciones/'), (c['nombre'], ruta)])


def precios():
    P = L['precios']
    filas = ''.join(f'<tr><td style="text-align:left"><b style="font-family:var(--body);font-weight:700;font-size:16px">{e(t["nombre"])}</b><br><span style="color:var(--soft)">{e(t["horario"])} · {t["fichas"]} fichas</span></td>'
                    f'<td><b data-split>{eur(t["split"])}</b><b data-temp hidden>{eur(t["temporada"])}</b></td></tr>' for t in P['turnos'])
    selector = ('<div class="tabs" data-modo role="group" aria-label="Ver precio"><button type="button" aria-pressed="true" data-ver="split">Por split</button>'
                '<button type="button" aria-pressed="false" data-ver="temp">Temporada completa</button></div>')
    abiertas = ''.join(f"""<div class="tarjeta"><span class="k">{e(x['estado'])}</span><h3>{e(x['liga'])}</h3>
<p style="margin:0;color:var(--soft)">{e(x['dia'])} {e(x['horario'])} · {e(SEDES[x['sede']]['nombre'])}</p><div class="precio">{eur(x['precio'])}<small>por equipo</small></div>
<p style="margin:0;color:var(--soft);font-size:15px">{e(x['detalle'])} · {e(L['precio']['iva'])}</p></div>""" for x in P['abiertas']['plazas'])
    C = L['comparativa']
    comp = ''.join(f'<tr><td style="text-align:left">{e(a)}</td><td style="text-align:left"><b class="gana{" corto" if len(n) <= 12 else ""}">{e(n)}</b></td>'
                   f'<td style="text-align:left;color:var(--soft)">{e(o)}</td></tr>' for a, n, o in C['filas'])
    items = [q for q in faq_items() if q[0] in ('¿Cuánto cuesta inscribir a un equipo?', '¿La equipación está incluida?', '¿Cuántos jugadores puede tener un equipo?', '¿Cómo se reserva una plaza?')]
    cuerpo = f"""<section style="padding-top:20px"><div class="wrap"><span class="eyebrow">{e(L['temporada_actual']['nombre'])} · {e(L['precio']['iva'])}</span><h1>Precios</h1>
<p class="lead" style="margin-top:18px">Una cuota por equipo, con todas las fichas incluidas: no aumenta por jugador. La temporada tiene {P['splits_por_temporada']} splits y se paga en un pago o en dos plazos.</p>
{selector}
<div class="tarjeta" style="padding:8px 22px"><table class="tabla precios"><thead><tr><th style="text-align:left">Turno</th><th><span data-split>Por split</span><span data-temp hidden>Temporada</span></th></tr></thead><tbody>{filas}</tbody></table></div>
<p style="margin-top:16px;color:var(--soft)">Fútbol 7 masculino y femenino tienen el mismo precio. {e(L['precio']['plantilla'])}</p>
<div class="acciones" style="display:flex;gap:12px;flex-wrap:wrap;margin-top:22px"><a class="btn" href="{L['contacto']['prereserva']}">Pre-reservar plaza</a><a class="btn sec" href="{WA}">Preguntar por WhatsApp</a></div></div></section>
<section class="gris"><div class="wrap"><span class="eyebrow">Ahora mismo</span><h2>{e(P['abiertas']['titulo'])}</h2>
<p class="lead">Para entrar en la segunda parte de la temporada, desde el {e(L['temporada_actual']['vuelta_texto'])}. {e(P['abiertas']['completo'])}</p>
<div class="tarjetas" style="margin-top:26px">{abiertas}</div></div></section>
<section><div class="wrap"><span class="eyebrow">Compara</span><h2>Más liga por menos</h2>
<p class="lead">Lo que cuesta un equipo de fútbol 7 aquí y en {e(C['otra'][0].lower() + C['otra'][1:])}.</p>
<div class="tarjeta" style="padding:8px 22px;margin-top:24px;overflow-x:auto"><table class="tabla"><thead><tr><th style="text-align:left"></th><th style="text-align:left">La Liga Pava</th><th style="text-align:left">Otra liga</th></tr></thead><tbody>{comp}</tbody></table></div>
<p style="margin-top:12px;font-size:14px;color:var(--soft)">Precios por equipo con IVA incluido de la temporada 2026-27.</p></div></section>
<section class="oscuro"><div class="wrap"><span class="eyebrow">Incluido en todas las ligas</span><h2>Qué pagas</h2>
<ul class="lista-check" style="margin-top:28px">{''.join(f'<li><b>{e(a)}</b><span>{e(b)}</span></li>' for a, b in L['incluye'])}</ul>
<p class="lead" style="margin-top:24px">{e(L['precio']['equipacion'])} La F7 World Cup es para los equipos de fútbol 7.</p></div></section>
<section><div class="wrap"><span class="eyebrow">Sobre el pago</span><h2>Preguntas sobre el precio</h2><div style="margin-top:20px">{faq_html(items)}</div></div></section>"""
    pagina('precios/', 'Precios de la liga de fútbol 7 y fútbol 5 · La Liga Pava',
           'Fútbol 7: 840 € por split de mañana y 940 € de tarde (1.680 € y 1.880 € la temporada). Fútbol 5: 640 € por split. Por equipo, IVA incluido, hasta 16 fichas.',
           cuerpo, [faq_schema(items)] + [{'@context': 'https://schema.org', '@type': 'Offer', 'name': t['nombre'], 'price': t['split'], 'priceCurrency': 'EUR',
                                           'description': f"Precio por equipo y split ({t['horario']}); temporada completa {t['temporada']} €, IVA incluido.",
                                           'offeredBy': {'@id': URL + '/#liga'}} for t in P['turnos']], activo='precios/', migas=[('Precios', 'precios/')])


def sedes():
    cuerpo = f"""<section style="padding-top:20px"><div class="wrap"><span class="eyebrow">2 sedes · 3 campos</span><h1>Sedes</h1>
<p class="lead" style="margin-top:18px">Se juega en Castelldefels y en Sant Boi de Llobregat, siempre en césped artificial.</p>
<div class="tarjetas" style="margin-top:30px">{''.join(f'<a class="tarjeta" href="{s["id"]}/"><img class="foto-r" src="../{s["foto"]}" alt="{e(s["nombre"])}, {e(s["ciudad"])}" loading="lazy" width="1100" height="619"><span class="k">{s["campos"]} {"campo" if s["campos"] == 1 else "campos"} · {e(s["ciudad"])}</span><h3>{e(s["nombre"])}</h3><p style="margin:0;color:var(--soft)">{e(s["texto"])}</p></a>' for s in L['sedes'])}</div></div></section>"""
    pagina('sedes/', 'Sedes: La Pava Stadium y Constantí Miranda · La Liga Pava', 'Dónde se juega La Liga Pava: La Pava Stadium en Castelldefels (1 campo) y el Constantí Miranda en Sant Boi de Llobregat (2 campos).',
           cuerpo, activo='sedes/', migas=[('Sedes', 'sedes/')])
    for s in L['sedes']:
        ligas = [(c, x) for c in L['competiciones'] for x in c['ligas'] if x.get('sede') == s['id']]
        lis = ''.join(f"<li><b>{e(x['nombre'])}</b><span>{e(c['nombre'])} · {e(x['dia'])} {e(x['horario'])}</span></li>" for c, x in ligas)
        ruta = f'sedes/{s["id"]}/'
        cuerpo = f"""<section style="padding-top:20px"><div class="wrap dos"><div><span class="eyebrow">{s['campos']} {"campo" if s['campos'] == 1 else "campos"} · {e(s['superficie'])}</span>
<h1>{e(s['nombre'])}</h1><p class="lead" style="margin-top:18px">{e(s.get('nombre_largo', s['nombre']))}, {e(s['ciudad'])}. {e(s['texto'])}</p>
<a class="btn" href="{s['mapa']}" rel="noopener">Cómo llegar (Google Maps)</a></div>
<img class="foto-r" src="../../{s['foto']}" alt="{e(s['nombre'])}, {e(s['ciudad'])}" width="1100" height="619"></div></section>
<section class="gris"><div class="wrap"><span class="eyebrow">Qué se juega aquí</span><h2>Ligas en {e(s['nombre'])}</h2><ul class="lista-check" style="margin-top:26px">{lis}</ul></div></section>"""
        pagina(ruta, f"{s['nombre']} ({s['ciudad']}) · Sede de La Liga Pava", f"{s['nombre']}, {s['ciudad']}: {s['campos']} {'campo' if s['campos'] == 1 else 'campos'} de fútbol 7 de césped artificial. Ligas, horarios y cómo llegar.",
               cuerpo, [{'@context': 'https://schema.org', '@type': 'SportsActivityLocation', 'name': s.get('nombre_largo', s['nombre']), 'hasMap': s['mapa'],
                         'address': {'@type': 'PostalAddress', 'addressLocality': s['ciudad'], 'addressRegion': 'Barcelona', 'addressCountry': 'ES'},
                         **({'geo': {'@type': 'GeoCoordinates', 'latitude': s['lat'], 'longitude': s['lng']}} if s.get('lat') else {})}],
               activo='sedes/', migas=[('Sedes', 'sedes/'), (s['nombre'], ruta)])


MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()


def fecha_es(iso):
    d = dt.date.fromisoformat(iso)
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


def jornadas():
    lista = ''.join(f'<a class="tarjeta" href="t{j["temporada"]}-jornada-{j["jornada"]}/"><span class="k">{fecha_es(j["fecha"])}</span><h3>Jornada {j["jornada"]}</h3>'
                    f'<p style="margin:0;color:var(--soft)">{sum(len(l["partidos"]) for l in j["ligas"].values())} partidos · {sum(v["n"] for v in j["fotos"].values())} fotos</p></a>' for j in reversed(J))
    clas = tabs('clas', [(n, tabla_html(t)) for n, t in T['clasificaciones'].items()])
    gol = ''.join(f'<tr><td>{i + 1}</td><td>{e(g["jugador"])}</td><td>{e(g["equipo"])}</td><td><b>{g["goles"]}</b></td></tr>' for i, g in enumerate(T['goleadores']))
    cuerpo = f"""<section style="padding-top:20px"><div class="wrap"><span class="eyebrow">{e(L['temporada_actual']['nombre'])}</span><h1>Jornadas y clasificación</h1>
<p class="lead" style="margin-top:18px">Resultados, fotos y vídeos de cada jornada. Datos de Klasifica ({e(T['fuente'].split(', ')[-1])}).</p>
<div class="tarjetas" style="margin-top:30px">{lista}</div></div></section>
<section class="gris"><div class="wrap"><span class="eyebrow">Ahora mismo</span><h2>Clasificación</h2>{clas}</div></section>
<section><div class="wrap"><span class="eyebrow">Pichichi</span><h2>Máximos goleadores</h2>
<div style="overflow-x:auto;margin-top:22px"><table class="tabla"><thead><tr><th>#</th><th>Jugador</th><th style="text-align:left">Equipo</th><th>Goles</th></tr></thead><tbody>{gol.replace('</td><td>', '</td><td style="text-align:left">', 2)}</tbody></table></div></div></section>"""
    pagina('jornadas/', f"Jornadas, resultados y clasificación · {L['temporada_actual']['nombre']} · La Liga Pava",
           'Resultados de cada jornada, clasificación de la Superliga Mañana, Superliga Tarde y Liga Oro Tarde, goleadores, fotos y vídeos de La Liga Pava.',
           cuerpo, activo='jornadas/', migas=[('Jornadas', 'jornadas/')])
    for i, j in enumerate(J):
        ruta = f'jornadas/t{j["temporada"]}-jornada-{j["jornada"]}/'
        b = '../../'
        ligas = ''.join(f'<div class="tarjeta"><span class="k">{e(n)}{(" · " + SEDES[l["sede"]]["nombre"]) if l.get("sede") else ""}</span>{partidos_html(l["partidos"])}'
                        f'<p style="margin:10px 0 0;color:var(--soft);font-size:15px">{e(l["cronica"])}</p></div>' for n, l in j['ligas'].items())
        fotos = ''
        for sede, f in j['fotos'].items():
            fotos += (f'<h3 style="margin-top:30px">{e(SEDES[sede]["nombre"])} · {f["n"]} fotos</h3><div class="galeria" style="margin-top:14px">'
                      + ''.join(f'<img src="{b}{r}" alt="Jornada {j["jornada"]} en {e(SEDES[sede]["nombre"])}" loading="lazy" width="1280" height="853">' for r in f['fotos'])
                      + f'</div><div class="medios"><a class="btn sec" href="{f["album"]}" rel="noopener">Álbum completo en Facebook</a></div>')
        med = ''.join(f'<a class="btn sec" href="{v["url"]}" rel="noopener">▶ {e(v.get("titulo", "Vídeo en YouTube"))}</a>' for v in j['youtube'])
        med += ''.join(f'<a class="btn sec" href="{p["url"]}" rel="noopener">Instagram · {e(p["titulo"])}</a>' for p in j['instagram'])
        mvp = (f'<div class="tarjeta" style="margin-top:20px"><span class="k">MVP de la jornada</span><h3>{e(j["mvp"]["jugador"])}</h3>'
               f'<p style="margin:0;color:var(--soft)">{e(j["mvp"]["equipo"])}{(" · " + str(j["mvp"]["goles"]) + " goles") if j["mvp"].get("goles") else ""}</p></div>') if j.get('mvp') else ''
        nav = '<div class="pagina-j">' + (f'<a class="btn sec" href="../t{J[i - 1]["temporada"]}-jornada-{J[i - 1]["jornada"]}/">← Jornada {J[i - 1]["jornada"]}</a>' if i else '<span></span>') + \
              (f'<a class="btn sec" href="../t{J[i + 1]["temporada"]}-jornada-{J[i + 1]["jornada"]}/">Jornada {J[i + 1]["jornada"]} →</a>' if i + 1 < len(J) else '') + '</div>'
        cuerpo = f"""<section style="padding-top:20px"><div class="wrap"><span class="eyebrow">{fecha_es(j['fecha'])} · Temporada {j['temporada']}</span><h1>Jornada {j['jornada']}</h1>
<p class="lead" style="margin-top:18px">{e(' '.join(l['cronica'] for l in j['ligas'].values()))}</p>{mvp}
<div class="jornada-c" style="margin-top:26px">{ligas}</div>
{('<h2 style="margin-top:56px">Fotos y vídeos</h2>' + fotos + ('<div class="medios">' + med + '</div>' if med else '')) if (fotos or med) else ''}
<p style="margin-top:28px;font-size:14px;color:var(--soft)">Versión {j['version']} · actualizada el {fecha_es(j['actualizada'])} · datos de Klasifica.</p>{nav}</div></section>"""
        PAGINAS_J = {'@context': 'https://schema.org', '@type': 'SportsEvent', 'name': f"La Liga Pava · Jornada {j['jornada']} · Temporada {j['temporada']}",
                     'startDate': j['fecha'], 'organizer': {'@id': URL + '/#liga'}, 'eventStatus': 'https://schema.org/EventScheduled',
                     'location': [{'@type': 'Place', 'name': SEDES[l['sede']]['nombre'], 'address': {'@type': 'PostalAddress', 'addressLocality': SEDES[l['sede']]['ciudad'], 'addressCountry': 'ES'}}
                                  for l in j['ligas'].values() if l.get('sede')][:2]}
        pagina(ruta, f"Jornada {j['jornada']} · resultados, fotos y vídeos · La Liga Pava", f"Resultados de la jornada {j['jornada']} de La Liga Pava ({fecha_es(j['fecha'])}): " +
               ' '.join(l['cronica'] for l in j['ligas'].values())[:120], cuerpo, [PAGINAS_J], activo='jornadas/',
               migas=[('Jornadas', 'jornadas/'), (f"Jornada {j['jornada']}", ruta)])
        PAGINAS[-1] = (ruta, j['actualizada'])


def gala():
    g = L['gala']
    filas = [('Fecha', g['fecha_texto'].capitalize()), ('Hora', g['hora'] + ' h'), ('Lugar', f"{g['lugar']}, {g['ciudad']}"), ('Dress code', g['dress_code']),
             ('Entrada', f"{g['entrada']} € (precio simbólico para confirmar asistencia)"), ('Grupos', g['grupo_texto']), ('Venta', g['venta'])]
    cuerpo = f"""<section style="padding-top:20px"><div class="wrap"><span class="eyebrow">Fin de la Temporada 5 · Para jugadores e invitados</span><h1>Gala <span class="oro">Pava</span></h1>
<p class="lead" style="margin-top:18px">La noche en la que se entregan todos los premios de la temporada. {e(g['fecha_texto'].capitalize())}, {g['hora']} h, {e(g['lugar'])} ({e(g['ciudad'])}).</p>
<div style="overflow-x:auto;margin-top:26px"><table class="tabla"><tbody>{''.join(f'<tr><td style="text-align:left;width:30%;font-family:var(--mono);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--soft)">{a}</td><td style="text-align:left"><b style="font-family:var(--body);font-weight:700;font-size:16px">{e(b)}</b></td></tr>' for a, b in filas)}</tbody></table></div></div></section>
<section class="oscuro"><div class="wrap"><span class="eyebrow">Premios</span><h2>Todos los premios</h2><ul class="lista-check" style="margin-top:28px">{''.join(f'<li><b>{e(p)}</b></li>' for p in g['premios'])}</ul></div></section>"""
    pagina('gala/', 'Gala Pava 2027 · 8 de mayo · Hotel SB BCN Castelldefels · La Liga Pava',
           f"Gala de fin de temporada de La Liga Pava: {g['fecha_texto']}, {g['hora']} h, {g['lugar']} ({g['ciudad']}). Entrada 3 €, grupos 2 €. Balón de Oro, Gol del año, Fair Play y más.",
           cuerpo, [gala_schema()], activo='gala/', migas=[('Gala', 'gala/')])


def preguntas():
    items = faq_items()
    cuerpo = f"""<section style="padding-top:20px"><div class="wrap"><span class="eyebrow">Ayuda</span><h1>Preguntas frecuentes</h1>
<p class="lead" style="margin-top:18px">¿No está tu pregunta? Escríbenos por WhatsApp al {L['contacto']['whatsapp_texto']}.</p><div style="margin-top:26px">{faq_html(items)}</div></div></section>"""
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

> Liga de fútbol 7 y fútbol 5 amateur del Baix Llobregat (Barcelona) desde {L['fundacion']}. Sedes: La Pava Stadium (Castelldefels, 1 campo) y Constantí Miranda (Sant Boi de Llobregat, 2 campos). {L['acumulado']['jugadores']} jugadores y {L['acumulado']['equipos']} equipos desde {L['fundacion']}; en la {L['temporada_actual']['nombre']} compiten {T['jugadores']} jugadores en {T['equipos']} equipos.

## Datos clave
- Temporada: {L['temporada']} La segunda parte de la {L['temporada_actual']['nombre']} empieza el {L['temporada_actual']['vuelta_texto']}.
- Precio por equipo (la temporada tiene 2 splits): fútbol 7 masculino o femenino, 840 € por split de mañana (12–16 h) y 940 € de tarde (16–21 h), es decir 1.680 € y 1.880 € la temporada; fútbol 5, 640 € por split (1.280 € la temporada). {L['precio']['iva']}, en un pago o en dos plazos. {L['precio']['plantilla']}
- {L['precio']['equipacion']}
- Fútbol 7: domingos de 12 a 16 h y de 16 a 21 h (y sábados desde septiembre de 2027). Ligas: {', '.join(x['nombre'] for x in c['futbol-7']['ligas'])}.
- Fútbol 7 Femenino: Constantí Miranda, domingos 12–16 h y 16–21 h, {c['futbol-7-femenino']['inicio'].lower()}.
- Fútbol 5: La Pava Stadium, martes y miércoles de 19 a 23 h (desde septiembre de 2027), con todo lo del fútbol 7 menos la F7 World Cup.
- Plazas abiertas para enero de 2027: Liga Oro Mañanas (Constantí Miranda, domingo 12–16 h, 1.440 €) y Liga Oro Tarde (domingo 16–21 h, 1.060 €). La Pava Stadium está completo los domingos.
- Todos los partidos narrados en directo en Twitch y guardados en YouTube; fotos de cada jornada en Facebook; estadísticas en Klasifica.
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
