"""Formulario «¿Quieres saber más?» de la portada y los correos automáticos que lo acompañan.
Presi, 01/01/2027: «se podría montar un formulario de quieres saber más? No sé si con cuenta Gmail se puede automatizar» y
«Respecto al formulario, hazlo, e incluso antes de pedir WhatsApp, añadiría un como te gustaría que te contestemos, si llamada, WhatsApp o correo».
El envío lo hace correo-automatico/Codigo.gs (Apps Script de laligapava@gmail.com). Su dirección va en liga.json → contacto.formulario:
mientras esté vacía, la web no enseña el formulario. FORM_VISTA=<url> lo enseña solo para probarlo.
Presi, 01/01/2027: «le dejaría caer alguno de los premios valorados en 10.000€ […] aunque no gane pueden optar a selección catalana […] que sea obligatorio el teléfono siempre y el nombre, en caso que tenga equipo que ponga nombre equipo y núm jugadores».
Los textos de los correos salen de aquí (public/correos.json) con los precios y plazas de liga.json: así nunca se quedan viejos."""
import os, json, html
e = lambda s: html.escape(str(s), quote=True)
# Presi, 01/01/2027: «El seleccionador de qué quieren, lo haría más estético en la web, que no quede tan separado...»: un solo bloque con icono.
INTERES = [('equipo', 'Inscribir un equipo', 'escudo'), ('jugador', 'Jugar sin equipo', 'camiseta'), ('septiembre', 'Ligas de septiembre', 'calendario'), ('otra', 'Otra consulta', 'pregunta')]
CANAL = [('whatsapp', 'WhatsApp', 'mensaje'), ('llamada', 'Llamada', 'telefono'), ('correo', 'Correo', 'sobre')]
FRANJA = [('manana', 'Mañana', None), ('tarde', 'Tarde', None), ('noche', 'Desde las 20 h', None)]
ICONOS = {'escudo': '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>', 'camiseta': '<path d="M8 3l-5 3 2 5 3-1v11h8V10l3 1 2-5-5-3a4 4 0 0 1-8 0z"/>',
          'calendario': '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>', 'pregunta': '<circle cx="12" cy="12" r="9"/><path d="M9.4 9.4a2.7 2.7 0 1 1 3.9 2.5c-.9.5-1.3 1-1.3 2M12 17v.01"/>',
          'mensaje': '<path d="M4 20l1.3-4A8 8 0 1 1 8.3 18.9z"/>', 'telefono': '<path d="M6 3h3l1.5 4.5-2 1.5a12 12 0 0 0 6.5 6.5l1.5-2L21 15v3a3 3 0 0 1-3 3A15 15 0 0 1 3 6a3 3 0 0 1 3-3z"/>',
          'sobre': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M4 7l8 6 8-6"/>'}


def url(L):
    return os.environ.get('FORM_VISTA') or L['contacto'].get('formulario', '')


def opciones(nombre, items, marcada=None):
    ico = lambda i: f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONOS[i]}</svg>' if i else ''
    return f'<div class="fo-ops n{len(items)}">' + ''.join(f'<label><input type="radio" name="{nombre}" value="{v}"{" checked" if v == marcada else ""} required><span>{ico(i)}{e(t)}</span></label>' for v, t, i in items) + '</div>'


def seccion(L, b, wa, cabeza, premios):
    u = url(L)
    if not u:
        return ''
    return f"""<section class="info" id="quiero-saber-mas"><div class="wrap info-g"><div class="info-txt">{cabeza('Sin compromiso', '¿Quieres', 'saber más?')}
<p class="lead">Cuéntanos qué buscas y te mandamos precios, horarios, plazas y los premios: más de {premios} esta temporada.</p></div>
<form class="caja fo" data-info action="{e(u)}" method="post" novalidate>
<fieldset><legend>¿Qué te interesa?</legend>{opciones('interes', INTERES)}</fieldset>
<div class="fo-campo"><label for="fo-nombre">Nombre</label><input id="fo-nombre" name="nombre" autocomplete="name" maxlength="60" required></div>
<div class="fo-dos" data-si-interes="equipo septiembre"><div class="fo-campo"><label for="fo-equipo">Nombre del equipo <small data-si-tienes>(si ya tienes)</small></label><input id="fo-equipo" name="equipo" maxlength="60" autocomplete="off" placeholder="Aunque sea provisional"></div>
<div class="fo-campo"><label for="fo-jugadores">¿Cuántos sois?</label><input id="fo-jugadores" name="jugadores" inputmode="numeric" maxlength="2" autocomplete="off"></div></div>
<div class="fo-campo" data-si-interes="otra"><label for="fo-mensaje">¿Qué quieres saber?</label><textarea id="fo-mensaje" name="mensaje" rows="3" maxlength="600"></textarea></div>
<fieldset><legend>¿Cómo prefieres que te contestemos?</legend>{opciones('canal', CANAL)}</fieldset>
<div class="fo-campo"><label for="fo-tel" data-tel>Teléfono</label><input id="fo-tel" name="telefono" type="tel" inputmode="tel" autocomplete="tel" maxlength="20" required></div>
<fieldset data-si-canal="llamada"><legend>¿Cuándo te va bien?</legend>{opciones('franja', FRANJA).replace(' required', '')}</fieldset>
<div class="fo-campo"><label for="fo-correo">Correo <small data-opcional>(opcional)</small></label><input id="fo-correo" name="correo" type="email" inputmode="email" autocomplete="email" maxlength="120" aria-describedby="fo-nota"><p class="fo-nota" id="fo-nota">Ahí te llega la información al momento.</p></div>
<div class="fo-miel" aria-hidden="true"><label>Web<input name="web" tabindex="-1" autocomplete="off"></label></div>
<label class="fo-ok"><input type="checkbox" name="privacidad" value="si" required><span>He leído la <a href="{b}privacidad-cookies/">política de privacidad</a> y quiero que me contestéis.</span></label>
<p class="fo-error" role="alert" hidden></p>
<button class="btn" type="submit">Quiero saber más</button>
</form>
<div class="caja fo-hecho" data-info-hecho tabindex="-1" hidden><h3>¡Recibido!</h3><p data-hecho-txt></p><a class="btn sec" href="{b}precios/">Ver precios</a></div>
<noscript><p>Escríbenos por <a href="{wa}">WhatsApp</a>.</p></noscript></div></section>"""


def privacidad(L):
    """(punto de «Datos que nos envías», párrafo de quién los procesa), solo si el formulario está puesto"""
    if not url(L):
        return '', ''
    return ('<li><b>¿Quieres saber más?</b>: nombre, teléfono, qué te interesa y cómo prefieres que te contestemos. Si lo pones, también tu correo, el nombre de tu equipo y cuántos sois.</li>',
            '<p>El formulario «¿Quieres saber más?» se guarda en una hoja de <b>Google</b> de la liga, y las respuestas salen de nuestra cuenta de Gmail. Solo usamos esos datos para contestarte.</p>')


# ------------------------------------------------ correos automáticos
NAR = '#F26B1F'


def _boton(t, u, sec=False):
    return f'<a href="{e(u)}" style="display:inline-block;margin:0 8px 10px 0;padding:13px 22px;border-radius:999px;background:{"#1B1B20" if sec else NAR};color:#ffffff;text-decoration:none;font-weight:bold;font-size:15px">{e(t)}</a>'


def _tabla(filas):
    return '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;margin:6px 0 18px">' + ''.join(
        f'<tr><td style="padding:12px 10px 12px 0;border-bottom:1px solid #e6e2da;font-size:15px;line-height:1.4"><b>{e(a)}</b><br><span style="color:#6b665d">{e(d)}</span></td>'
        f'<td align="right" style="padding:12px 0;border-bottom:1px solid #e6e2da;font-size:17px;font-weight:bold;white-space:nowrap;vertical-align:top">{e(p)}</td></tr>' for a, d, p in filas) + '</table>'


def bloque_premios(L, total, para):
    """Premios publicados en la web (liga.json → gala). para: equipo | jugador | septiembre"""
    V, mas = L['gala']['valores'], L['gala']['valores_mas_de']
    miles = lambda n: f'{n:,}'.replace(',', '.') + '\u00a0€'
    val = lambda k: ('más de ' if k in mas else '') + miles(V[k])
    fila = lambda t, d, v='': (f'<tr><td style="padding:11px 10px 11px 0;border-top:1px solid #33333a;font-size:15px;line-height:1.4;color:#ffffff"><b>{e(t)}</b><br><span style="color:#b9b4aa">{e(d)}</span></td>'
                               f'<td align="right" style="padding:11px 0;border-top:1px solid #33333a;font-size:14px;font-weight:bold;color:#E9B94A;vertical-align:top;white-space:nowrap">{e(v)}</td></tr>')
    grandes = [fila('Mundial de Barcelona', 'Para el campeón de la Copa Oro, junto a la Selección Catalana.', val('Campeón de la Copa Oro')),
               fila('Nacional de fútbol 7 en Toledo', 'La inscripción del equipo, para el campeón de la Superliga.', val('Campeón de la Superliga')),
               fila('Equipación completa', 'Para todo el equipo campeón de la Copa Plata.', val('Campeón de la Copa Plata')),
               fila('Descuentos para la próxima temporada', 'Campeones de invierno, campeón de la Liga Oro y subcampeón de la Superliga, sobre el primer split.', 'del 10 al 50 %')]
    todos = [fila('Selección Catalana de Fútbol 7', 'Un ojeador sigue la liga: los mejores jugadores y jugadoras pueden ser convocados para el Mundial.'),
             fila('Premios para todos los perfiles', 'Balón de Oro, MVP, Pichichi, Zamora, 7 ideal, mejor gol, mejor parada, mejor entrenador, Fair Play y mejor afición.')]
    sub = lambda t: f'<tr><td colspan="2" style="padding:16px 0 8px;font-size:12px;letter-spacing:1px;font-weight:bold;color:{NAR}">{e(t)}</td></tr>'
    cuerpo = (sub('PARA TI, AUNQUE TU EQUIPO NO GANE') + ''.join(todos) + sub('SI TU EQUIPO GANA') + ''.join(grandes)) if para == 'jugador' else (sub('SI GANÁIS') + ''.join(grandes) + sub('Y AUNQUE NO GANÉIS') + ''.join(todos))
    pie = 'El Mundial y el Nacional son para equipos de fútbol 7. ' if para == 'septiembre' else ''
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#131317;border-radius:14px;margin:8px 0 22px"><tr><td style="padding:22px 22px 18px">'
            f'<div style="font-size:24px;line-height:1.2;font-weight:bold;color:#E9B94A">Más de {e(total)} en premios</div><div style="font-size:14px;color:#b9b4aa;margin-top:4px">Lo que se reparte esta temporada entre todas las ligas.</div>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">{cuerpo}</table>'
            f'<p style="margin:12px 0 0;font-size:13px;color:#b9b4aa">{pie}<a href="{L["url"]}/gala/" style="color:#ffffff">Ver todos los premios</a></p></td></tr></table>')


def correos(L, eur, total):
    web, c, P = L['url'], L['contacto'], L['precios']
    T = {t['id']: t for t in P['turnos']}
    sede = {s['id']: s['nombre'] + ', ' + s['ciudad'].replace(' de Llobregat', '') for s in L['sedes']}
    wa = 'https://wa.me/' + c['whatsapp'].lstrip('+')
    h2 = lambda t: f'<h2 style="font-size:18px;margin:22px 0 4px;color:#131317">{e(t)}</h2>'
    p = lambda t: f'<p style="font-size:16px;line-height:1.55;margin:0 0 14px">{t}</p>'
    lista = lambda xs: '<ul style="font-size:15px;line-height:1.6;margin:4px 0 18px;padding-left:20px">' + ''.join(f'<li>{e(x)}</li>' for x in xs) + '</ul>'
    limpia = lambda s: s.replace('⁠', '').replace('\u00a0', ' ')
    ab = P['abiertas']['plazas']
    plazas = [(x['liga'], limpia(f"{x['horario']} · {sede[x['sede']]} · {x['detalle'].split(' · ')[0] if 'garantizados' in x['detalle'] else 'mínimo ' + x['detalle'].split('mínimo ')[1].split(' ·')[0]} · {x['estado'].split(' (')[0]}"), eur(x['precio'])) for x in ab]
    incluye = ['Árbitros federados en cada partido', 'Todos los partidos narrados en directo', 'Fotografía profesional de cada jornada', 'Estadísticas en vivo, MVP y 7 ideal', 'Medallas y trofeos en la Gala Pava']
    premios = lambda para: bloque_premios(L, total, para)
    sept = [('Fútbol 7 · mañana', f"Sábados o domingos · 12 a 16 h · mínimo {T['manana']['partidos_temporada']} partidos", eur(T['manana']['temporada'])),
            ('Fútbol 7 · tarde', f"Sábados o domingos · 16 a 21 h · mínimo {T['tarde']['partidos_temporada']} partidos", eur(T['tarde']['temporada'])),
            ('Fútbol 7 femenino', 'Sábados o domingos en Sant Boi · mismas condiciones', 'desde ' + eur(T['manana']['temporada'])),
            ('Fútbol 5', f"Martes o miércoles · 19 a 23 h en Castelldefels · mínimo {T['f5']['partidos_temporada']} partidos", eur(T['f5']['temporada']))]
    M = {
        'equipo': ('Plazas, precios y premios de La Liga Pava',
                   (p('Gracias por escribirnos. Esto es lo que tenemos libre ahora mismo para tu equipo:') + h2('Plazas para enero') + _tabla(plazas) + p('Precio por equipo, IVA incluido.')
                    if plazas else p('Gracias por escribirnos. Ahora mismo las ligas están completas, pero ya se puede reservar para septiembre:') + _tabla(sept) + p('Precio por equipo y temporada completa, IVA incluido.'))
                   + premios('equipo') + h2('Qué incluye') + lista(incluye) + p(e(L['precio']['equipacion'])) + _boton('Reservar plaza', c['prereserva']) + _boton('Ver precios', web + '/precios/', True)),
        'jugador': ('Jugar en La Liga Pava sin equipo',
                    p('Gracias por escribirnos. No hace falta que tengas equipo: te ayudamos a encontrar uno que busque jugadores en tu horario.')
                    + h2('Cuéntanos esto y vamos más rápido') + lista(['En qué posición juegas', 'Si prefieres domingo por la mañana o por la tarde', 'Si te va mejor Castelldefels o Sant Boi']) + p('Puedes contestar a este mismo correo o escribirnos por WhatsApp.') + premios('jugador')
                    + _boton('Escribir por WhatsApp', wa + '?text=Hola%2C%20quiero%20jugar%20y%20no%20tengo%20equipo.') + _boton('Ver las ligas', web + '/ligas/', True)),
        'septiembre': ('Las ligas de septiembre de La Liga Pava',
                       p('Gracias por escribirnos. En septiembre de 2027 abrimos ligas nuevas: fútbol 7 los sábados, fútbol 7 femenino y fútbol 5.') + _tabla(sept)
                       + p('Precio por equipo y temporada completa en un único pago, IVA incluido.') + premios('septiembre') + h2('Qué incluye') + lista(incluye) + p(e(L['precio']['equipacion'])) + _boton('Reservar plaza', c['prereserva']) + _boton('Ver precios', web + '/precios/', True)),
        'otra': ('Hemos recibido tu consulta', p('Gracias por escribirnos. Hemos recibido tu consulta y la leemos en persona.') + p('Mientras tanto, puede que la respuesta ya esté en nuestras preguntas frecuentes.') + _boton('Preguntas frecuentes', web + '/preguntas-frecuentes/'))}
    sal = {}
    for k, (asunto, cuerpo) in M.items():
        sal[k] = {'asunto': asunto, 'html': f'<div style="background:#f1eee8;padding:20px 10px;font-family:Arial,Helvetica,sans-serif;color:#131317"><div style="max-width:560px;margin:0 auto;background:#ffffff;border-radius:16px;overflow:hidden">'
                  f'<div style="background:#0B0B0E;padding:20px 26px"><img src="{web}/assets/logo-halcon-opt.png" alt="" width="44" height="44" style="vertical-align:middle;margin-right:12px"><span style="color:#ffffff;font-size:19px;font-weight:bold;vertical-align:middle">LA LIGA PAVA</span></div>'
                  f'<div style="padding:26px 26px 14px">{p("Hola, <b>{{NOMBRE}}</b>:")}{cuerpo}{p("{{CONTESTA}}")}<p style="font-size:16px;margin:0 0 14px">Un saludo,<br><b>La Liga Pava</b></p></div>'
                  f'<div style="background:#f7f5f1;padding:16px 26px;font-size:12px;line-height:1.5;color:#6b665d">Recibes este correo porque alguien ha puesto tu dirección en el formulario de <a href="{web}" style="color:#6b665d">laligapava.com</a>. Si no has sido tú, no tienes que hacer nada. Para ver o borrar tus datos, contesta a este correo. <a href="{web}/privacidad-cookies/" style="color:#6b665d">Privacidad</a></div></div></div>'}
    return sal


def guarda_correos(L, eur, pub, total):
    if url(L):
        json.dump(correos(L, eur, total), open(os.path.join(pub, 'correos.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
