"""Sincroniza la web con lo que ya tiene el bot de La Liga Pava y decide si hay una VERSIÓN SIGNIFICATIVA.

Presi, 19/12/2026: «la web deberia actualizarse cuando se suban las fotos, lo mismo que youtube... que haga versiones digamos
significativas».

Fuentes (todas locales, las mantiene el bot; este script no llama a ninguna API):
  · Klasifica  → <bot>/datos-klasifica/<fecha>.json (el más reciente): resultados, clasificación, MVP, goleadores.
  · Facebook   → <bot>/fotos/facebook/indice.json + rasgos.json: álbum de cada jornada y sede, y sus fotos.
  · Instagram  → <bot>/datos-instagram/medios.json: publicaciones de la semana de cada jornada.
  · YouTube    → datos/youtube.json (lo rellena el bot o se edita a mano: [{"jornada": 9, "url": ..., "titulo": ...}]).

Escribe datos/temporada.json y datos/jornadas/t<T>-j<NN>.json. Una jornada cambia de versión sólo cuando cambia algo que
se ve: resultados nuevos, el álbum de fotos aparece (o crece de 50 en 50), sale el vídeo o una publicación de Instagram.
Las variaciones pequeñas (una foto más, un like) NO crean versión. Cada versión se apunta en datos/versiones.json y el
resumen se imprime en la última línea («VERSION: …» o «SIN CAMBIOS»), para que el bot lo mande por Telegram.

Uso: python generador/sincronizar.py --bot "D:/CLAUDE CEREBRO/bot telegram/liga-pava-posts"
Aborta si falta una fuente obligatoria (Klasifica); las demás son opcionales y se dicen en la salida.
"""
import argparse
from collections import Counter
import datetime as dt
import glob
import hashlib
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, 'datos')
FOTOS_WEB = os.path.join(RAIZ, 'public', 'fotos')
FOTOS_POR_SEDE = 4          # fotos que se copian a la web por álbum (el resto, en Facebook)
ESCALON_FOTOS = 50          # el álbum sólo cuenta como cambio cada 50 fotos
SEDE_WEB = {'La Pava Stadium': 'la-pava-stadium', 'Constanti Miranda Stadium': 'constanti-miranda', 'Constantí Miranda': 'constanti-miranda'}
NOMBRE_LIGA = {'SUPERLIGA MAÑANA': 'Superliga Domingo Mañana', 'SUPERLIGA TARDE': 'Superliga Domingo Tarde', 'LIGA ORO TARDE': 'Liga Oro Domingo Tarde',
               'LIGA ORO MAÑANAS': 'Liga Oro Domingo Mañana'}  # presi, 20/12/2026: nombres uniformes


def nombra_ligas(k):
    """Una liga nueva de Klasifica (la Liga Oro de mañanas empieza el 10/01/2027 y aún no se sabe cómo la escribirán) recibe el
    nombre uniforme por sus palabras: Superliga | Liga Oro + Mañana | Tarde."""
    for g in {m['group_name'] for m in k['partidos']} | set(k['clasificaciones']):
        t = g.upper()
        if g in NOMBRE_LIGA or 'FEMENIN' in t or '5' in t:
            continue
        nivel = 'Liga Oro' if 'ORO' in t else 'Superliga' if 'SUPER' in t else None
        franja = 'Mañana' if 'MAÑANA' in t or 'MANANA' in t else 'Tarde' if 'TARDE' in t else None
        if nivel and franja:
            NOMBRE_LIGA[g] = f"{nivel} {'Sábado' if 'SÁBADO' in t or 'SABADO' in t else 'Domingo'} {franja}"


def lee(p, defecto=None):
    if not os.path.exists(p):
        if defecto is None:
            sys.exit(f'ABORTO: falta {p}')
        return defecto
    with open(p, encoding='utf-8') as f:
        return json.load(f)


SIMULA = False   # --simula: calcula la versión sin tocar ningún fichero (lo usa el bot para preguntar antes de publicar)


def escribe(p, d):
    if SIMULA:
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


SIGLAS = {'FC', 'UE', 'UD', 'AC', 'CF', 'CD', 'SD', 'CE', 'II', 'III'}
MINUS = {'de', 'del', 'la', 'las', 'los', 'el', 'y', 'do', 'da'}


MARCA = {}   # nombre Klasifica → [nombre exacto de marca, slug] (skill-liga-pava/reference/equipos-klasifica.json)
IG_EQ = {}   # nombre Klasifica → cuenta de Instagram (reference/equipos-instagram.json)


def nombre_equipo(n):
    """Nombre de marca del equipo (reference/equipos.md manda: p. ej. «UE Roda Nois», nunca «UE Rodanois»). Si no está en la
    tabla del bot: «JUNIOR DO BRASIL FC» → «Junior do Brasil FC» (siglas en mayúscula, artículos en minúscula)."""
    if n in MARCA:
        return MARCA[n][0]
    out = []
    for i, w in enumerate(n.split()):
        lw = w.lower()
        out.append(w.upper() if w.upper() in SIGLAS else lw if (i and lw in MINUS) else lw[:1].upper() + lw[1:])
    return ' '.join(out)


def klasifica(bot):
    fs = sorted(glob.glob(os.path.join(bot, 'datos-klasifica', '20*.json')))
    if not fs:
        sys.exit('ABORTO: no hay ninguna descarga de Klasifica en datos-klasifica/')
    for f in reversed(fs):  # la más reciente que esté entera
        k = lee(f)
        tablas = [[x['team_name'] for x in t] for t in (k.get('clasificaciones') or {}).values()]
        eqs = [x for t in tablas for x in t]
        # 29/12/2026: un equipo que sube o baja está en dos ligas hasta que se carga el segundo split de las dos (Magol y Pollablava).
        # Eso vale (equipos() se queda con la liga donde juega ahora); repetido dentro de una misma tabla, no.
        if eqs and (len(eqs) == len(set(eqs)) or ('_fase_tabla' in k and all(len(t) == len(set(t)) for t in tablas))):
            rep = sorted(x for x, n in Counter(eqs).items() if n > 1)
            if rep:
                print(f"AVISO: {os.path.basename(f)} equipos en dos ligas: {', '.join(rep)}")
            return k, os.path.basename(f)[:10]
        # 19/12/2026: la descarga de ese día traía la Superliga Tarde con 20 equipos (repetidos y de otra liga), seguramente
        # porque se estaban montando los grupos de enero en Klasifica. Una tabla así no se publica.
        rep = sorted(x for x, n in Counter(eqs).items() if n > 1)
        print(f"AVISO: {os.path.basename(f)} descartada: equipos repetidos o en dos ligas: {', '.join(rep) or 'sin clasificación'}")
    sys.exit('ABORTO: ninguna descarga de Klasifica está entera')


def fotos_por_jornada(bot):
    """{jornada: {sede_web: {'album': url, 'n': nº de fotos, 'mejores': [rutas]}}} con las fotos más nítidas con caras."""
    ind = lee(os.path.join(bot, 'fotos', 'facebook', 'indice.json'), [])
    ras = lee(os.path.join(bot, 'fotos', 'facebook', 'rasgos.json'), {})
    ras = dict(ras) if isinstance(ras, list) else ras
    out = {}
    for x in ind:
        j, sede = x.get('jornada'), SEDE_WEB.get(x.get('sede'))
        if not j or not sede:
            continue
        a = out.setdefault(j, {}).setdefault(sede, {'album': f"https://www.facebook.com/media/set/?set=a.{x['album_id']}", 'n': 0, 'cand': [],
                                                    'dia': x.get('dia')})
        a['n'] += 1
        r = ras.get(x['archivo'], {})
        if r.get('caras') and x.get('ancho', 0) > x.get('alto', 0):  # horizontales con gente: van bien en la página
            a['cand'].append((r.get('nitidez', 0), x['archivo']))
    for j in out.values():
        for a in j.values():
            a['mejores'] = [f for _, f in sorted(a.pop('cand'), reverse=True)[:FOTOS_POR_SEDE]]
    return out


def instagram(bot):
    m = lee(os.path.join(bot, 'datos-instagram', 'medios.json'), {})
    return [{'url': v.get('permalink'), 'fecha': (v.get('timestamp') or '')[:10],
             'titulo': (v.get('caption') or '').strip().split('\n')[0][:120]} for v in m.values() if v.get('permalink')]


def copia_foto(bot, ruta, destino):
    """Copia reducida (1280 px, JPEG 82) a public/fotos/…; sin recortes: la foto entera, caras incluidas."""
    if SIMULA or os.path.exists(destino):
        return
    from PIL import Image
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    im = Image.open(os.path.join(bot, ruta)).convert('RGB')
    im.thumbnail((1280, 1280))
    im.save(destino, 'JPEG', quality=82, optimize=True, progressive=True)


def cronica(liga_nombre, partidos):
    """Storytelling a partir de los datos: el resultado más amplio y el más ajustado. Sin inventar nada que no esté en el dato."""
    jug = [p for p in partidos if p['estado'] == 'jugado']
    if not jug:
        return ''
    ancho = max(jug, key=lambda p: abs(p['gl'] - p['gv']))
    justo = min(jug, key=lambda p: (abs(p['gl'] - p['gv']), -(p['gl'] + p['gv'])))
    goles = sum(p['gl'] + p['gv'] for p in jug)
    marcador = lambda p: f'{max(p["gl"], p["gv"])}-{min(p["gl"], p["gv"])}'
    gana = lambda p: (p['local'], p['visitante']) if p['gl'] > p['gv'] else (p['visitante'], p['local'])
    t = [f'{goles} goles en {len(jug)} partidos en la {liga_nombre}.']
    if ancho['gl'] != ancho['gv'] and abs(ancho['gl'] - ancho['gv']) >= 3:
        g, p = gana(ancho)
        t.append(f'{g} firmó el resultado más contundente de la jornada: {marcador(ancho)} a {p}.')
    if justo is not ancho:
        if justo['gl'] == justo['gv']:
            t.append(f'{justo["local"]} y {justo["visitante"]} se repartieron los puntos ({justo["gl"]}-{justo["gv"]}).')
        elif abs(justo['gl'] - justo['gv']) == 1:
            g, p = gana(justo)
            t.append(f'{g} ganó por la mínima a {p}, {marcador(justo)}.')
    return ' '.join(t)


# ---- Premios de la gala que se pueden seguir durante la temporada ----
# Presi, 19/12/2026: «la jornada no se actualiza el mvp, sale siempre el mismo … meter también algo del 7 ideal de la
# jornada para dar más interés, pichichi actualizado, zamora… lo que tenga relación con los premios que se entregan en la gala».
# Se reutiliza el cálculo del bot (skill-liga-pava/scripts: ideal_jornada.py y pava_base.goleadores_liga), por liga, porque
# «no vale mezclar las ligas en títulos individuales» (cliente, 26/10/2026).
PLANTILLAS = {}


def herramientas_bot(bot):
    ruta = os.path.join(os.path.dirname(os.path.abspath(bot)), 'skill-liga-pava', 'scripts')
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
    try:
        import ideal_jornada
        import pava_base
        import premios
        global PR
        PR = premios
        global PLANTILLAS
        c = os.path.join(os.path.abspath(bot), 'bot', 'posiciones-klasifica.json')  # caché del bot, sin red
        PLANTILLAS = {int(x): v for x, v in lee(c, {}).get('p', {}).items()}
        global PB
        PB = pava_base
        return ideal_jornada, pava_base
    except Exception as ex:  # sin las herramientas del bot la web sigue, sin 7 ideal
        print('AVISO: sin herramientas del bot (7 ideal):', ex)
        return None, None


PR = None  # premios.py del bot
PB = None  # pava_base del bot (formato de nombres «Nombre Apellido» corto, igual que en las stories)


def nombre_mvp(m):
    v = m.get('mvp') or {}
    f = PLANTILLAS.get(v.get('player_id') or -1)
    if PB and f:
        return PB.nombre_jugador(f.get('first', ''), f.get('last', ''), f.get('alias', ''))
    n = (v.get('alias') or v.get('name') or '').replace(' .', '').strip()
    return n.title() if n.isupper() else n


def premios_temporada(k, pb, pr, ij=None):
    """Carreras a los premios de la gala con las reglas del bot (skill-liga-pava/scripts/premios.py, Normativa 26-27 art. 17):
    pichichi, MVP y zamora por liga; fair play (amarilla 1, azul 3, roja 5) y Balón de Oro con todas las competiciones.
    Nunca se publica quién está a una amarilla de sanción (eso es solo para el presi)."""
    if not (pb and pr):
        return {}
    ligas = {}
    for liga in k['clasificaciones']:
        ide = (k.get('ideal') or {}).get(liga)
        ligas[NOMBRE_LIGA.get(liga, liga.title())] = {
            'pichichi': [{'jugador': pb.nombre_jugador(g['player__first_name'], g['player__last_name'], g['player__alias']),
                          'equipo': nombre_equipo(g['team__name']), 'n': g['goals']} for g in pb.goleadores_liga(k, liga)[:5]],
            'mvp': [{'jugador': j, 'equipo': nombre_equipo(e or ''), 'n': n} for j, e, n in pr.mvp_liga(k, liga)[:5]],
            'zamora': [{'equipo': nombre_equipo(e), 'n': gc, 'pj': pj} for e, gc, pj in pr.zamora(k, liga)[:3]],
            'ideal': {'formacion': ide.get('formation'), 'jugadores': [
                {'pos': x['position'], 'nombre': x.get('alias') or x['name'], 'equipo': nombre_equipo(x['team_name']), 'nota': x.get('rating')}
                for x in ide['players']]} if ide else None}
    return {'ligas': ligas,
            # Fair Play por liga (el PDF de la gala lo entrega en cada liga), con los puntos del art. 17 sexies
            'fairplay': {NOMBRE_LIGA.get(l2, l2.title()): [{'equipo': nombre_equipo(e), 'n': pt} for e, l, pt, a, z, r in pr.fair_play(k) if l == l2][:3]
                         for l2 in k['clasificaciones']},
            'balon': [{'jugador': j, 'equipo': nombre_equipo(e or ''), 'liga': NOMBRE_LIGA.get(l, l.title()), 'n': n, 'goles': g}
                      for j, e, l, n, g in pr.nominados_balon(k, 7)],
            'invierno': campeones_invierno(k),
            'mvp_historico': mvp_historico(k, ij),
            'balon_oro': balon_oro(k, ij),
            # Presi, 20/12/2026: «lo de independientemente del mvp, me referia que aunque ganen trofeo mvp pueden ir balon de oro o no,
            # segun las estadisticas … no que le quites la puntuacion de mvp». Orden por índice (nota + MVP + 7 ideal).
            'balon_oro_todos': list(BALON_FILAS)}


# Presi, 19/12/2026: «meteria campeon de invierno de cada liga». Es el líder al acabar el primer split (jornada 9), como
# en las stories «Campeón de invierno … Tras la jornada 9» (Marroni, Reyes del Pescaíto y Magol).
JORNADAS_SPLIT = 9


def campeones_invierno(k):
    out = {}
    for liga in k['clasificaciones']:
        ms = [m for m in k['partidos'] if m['group_name'] == liga and m['status'] == 'played']
        rondas = {m['round'] for m in ms}
        if not rondas or '01' <= min(m['date'] for m in ms)[5:7] <= '07':  # una liga que empieza en enero no tiene campeón de invierno
            continue
        t = {}
        for m in ms:
            if m['round'] > JORNADAS_SPLIT:
                continue
            for eq, gf, gc in ((m['home_team']['name'], m['home_goals'] or 0, m['away_goals'] or 0), (m['away_team']['name'], m['away_goals'] or 0, m['home_goals'] or 0)):
                x = t.setdefault(eq, {'pts': 0, 'pj': 0, 'dg': 0, 'gf': 0, 'gv': 0})
                x['pj'] += 1; x['gf'] += gf; x['dg'] += gf - gc; x['gv'] += gf > gc
                x['pts'] += 3 if gf > gc else 1 if gf == gc else 0
        def directo(eq):  # puntos contra los empatados a puntos con él (normativa: primer desempate)
            rivales = {e2 for e2, y in t.items() if y['pts'] == t[eq]['pts'] and e2 != eq}
            pt = 0
            for m in ms:
                if m['round'] > JORNADAS_SPLIT:
                    continue
                h, a2, gh, ga = m['home_team']['name'], m['away_team']['name'], m['home_goals'] or 0, m['away_goals'] or 0
                if eq == h and a2 in rivales:
                    pt += 3 if gh > ga else 1 if gh == ga else 0
                elif eq == a2 and h in rivales:
                    pt += 3 if ga > gh else 1 if ga == gh else 0
            return pt
        orden = sorted(t.items(), key=lambda kv: (-kv[1]['pts'], -directo(kv[0]), -kv[1]['dg'], -kv[1]['gv'], -kv[1]['gf']))
        cerrado = max(rondas) >= JORNADAS_SPLIT
        eq, x = orden[0]
        out[NOMBRE_LIGA.get(liga, liga.title())] = {'equipo': nombre_equipo(eq), 'pts': x['pts'], 'pj': x['pj'], 'dg': x['dg'],
                                                     'cerrado': cerrado, 'jornada': JORNADAS_SPLIT if cerrado else max(rondas)}
    return out


# Presi, 19/12/2026: «si que meteria balon de oro de los nominados momentaneos pero tienen que tener en cuenta zamoras, algun
# defensa, 60% asistencia a los partidos disputados hasta la vista, menor cantidad de tarjetas en caso de empate a mvps y veces
# del 7 ideal, todo eso contabiliza para el balon de oro como la nota de promedio que calculaste, pero deberia repartirse no
# solo en goleadores sino tambien porteros o cualquier posicion del campo».
# Índice = nota Pava media de la temporada (ideal_jornada.temporada: incluye portería a cero de porteros y defensas y
# penaliza las ausencias) + 0,5 por cada MVP + 0,25 por cada 7 ideal de la jornada. Solo entra quien ha estado convocado
# en el 60 % de los partidos de su equipo. Empate: menos tarjetas (amarilla 1, azul 3, roja 5) y luego más partidos.
# Reparto por puestos: 1 portero, 3 defensas, 3 medios y 3 delanteros. El ganador se vota en la gala.
def mvp_historico(k, ij):
    """MVP del mes y del split de cada liga. Presi, 31/12/2026: «cuando acabe el mes salga el MVP del mes (vaya saliendo un
    histórico por mes …) y de cada split (invierno y verano), incluyéndole una foto de Facebook que se puede sacar enlazando
    dorsal y datos de klasifica». Mes: la misma Nota Pava mensual que ya usa el bot (ideal_jornada.mensual). Split: nota
    media con el 60 % de las jornadas jugadas. Solo sale lo cerrado: nunca un líder provisional.
    Un MVP cerrado se guarda en datos/mvp-cerrados.json y ya no se recalcula: Klasifica borra las plantillas de los equipos que
    se van y la nota de un mes pasado podría cambiar. La foto se elige en datos/mvp-fotos.json, clave «periodo|liga»; sin
    foto sale el escudo."""
    if not ij:
        return {}
    elegidas, meses, splits = lee(os.path.join(DATOS, 'mvp-fotos.json'), {}), {}, []
    f_cerrados = os.path.join(DATOS, 'mvp-cerrados.json')
    cerrados = lee(f_cerrados, {})
    pl = ij.plantillas()
    def elige(r, ms):
        """Con menos de una décima de diferencia gana quien tenga más MVP de partido, como en Klasifica. Presi, 31/12/2026:
        «correcto, intentamos coincidir con klasifica para que no haya diferencias notorias» (Mercado, 4 MVP y 7,88, sobre
        Aitor Fernandez, 2 MVP y 7,92)."""
        n = Counter(v.get('player_id') if isinstance(v, dict) else v for v in (m.get('mvp') for m in ms) if v)
        return max((x for x in r if round(r[0][2] - x[2], 2) < .1), key=lambda x: (n[x[5]], x[2]))
    def ficha(r, liga, periodo):
        nombre, equipo, nota, pj, _, pid = r
        f = pl.get(pid) or pl.get(str(pid)) or {}
        nl = NOMBRE_LIGA.get(liga, liga.title())
        c = cerrados.setdefault(f'{periodo}|{nl}', {'liga': nl, 'jugador': nombre, 'equipo': nombre_equipo(equipo), 'nota': nota, 'pj': pj, 'dorsal': f.get('dorsal')})
        return {**c, 'foto': elegidas.get(f'{periodo}|{nl}')}
    for liga in k['clasificaciones']:
        ms = [m for m in k['partidos'] if m['group_name'] == liga]
        jug = [m for m in ms if m['status'] == 'played']
        for mes in sorted({m['date'][:7] for m in jug}):
            if any(m['status'] != 'played' and m['date'][:7] == mes for m in ms) and mes >= dt.date.today().isoformat()[:7]:
                continue  # aún queda jornada este mes
            r = ij.mensual(k, liga, mes, pl)
            if r:
                meses.setdefault(mes, []).append(ficha(elige(r, [m for m in jug if m['date'][:7] == mes]), liga, mes))
        # invierno: hasta diciembre · verano: desde enero, cuando no queda ningún partido
        for nombre, dentro in (('invierno', lambda d: d[5:7] >= '08'), ('verano', lambda d: d[5:7] < '08')):
            su = [m for m in jug if dentro(m['date'])]
            if not su or any(m['status'] != 'played' and dentro(m['date']) and m['date'][:10] >= dt.date.today().isoformat() for m in ms):
                continue
            n = len({m['round'] for m in su})
            r = ij.temporada({**k, 'partidos': [m for m in k['partidos'] if m['group_name'] != liga or dentro(m['date'])]}, liga, pl, minimo=-(-n * 6 // 10))
            if r:
                periodo = f"{nombre}-{max(m['date'] for m in su)[:4]}"
                splits.append({'split': nombre, 'periodo': periodo, **ficha(elige(r, su), liga, periodo)})
    escribe(f_cerrados, cerrados)
    return {'meses': [{'mes': m, 'ganadores': g} for m, g in sorted(meses.items(), reverse=True)], 'splits': splits}


BALON_PESOS = {'mvp': .5, 'ideal': .25, 'asistencia': .6}
# Presi, 20/12/2026: «haría 1 portero nominado, y el resto posiciones 3, por tanto entraría un delantero más».
BALON_CUPOS = [('goalkeeper', 'Porteros', 1), ('defender', 'Defensas', 3), ('midfielder', 'Medios', 3), ('forward', 'Delanteros', 3)]
PUNTOS_TARJETA = {'yellow': 1, 'blue': 3, 'red': 5}
BALON_FILAS = []


def balon_oro(k, ij):
    if not ij:
        return []
    ms = [m for m in k['partidos'] if m['status'] == 'played']
    tpj, conv, pos, eq_de = Counter(), Counter(), {}, {}
    for m in ms:
        tit = (k.get('titulares') or {}).get(str(m['id'])) or {}
        for t in (m['home_team']['name'], m['away_team']['name']):
            if t not in tit:
                continue
            tpj[t] += 1
            for x in tit[t]:
                if x.get('convocado'):
                    conv[x['id']] += 1
                    pos.setdefault(x['id'], Counter())[x.get('pos')] += 1
                    eq_de[x['id']] = t
    mvp = Counter(m['mvp']['player_id'] for m in ms if m.get('mvp'))
    tar = Counter()
    for m in ms:
        for ev in k['eventos'].get(str(m['id']), []):
            if ev['tipo'] == 'card' and ev.get('jugador'):
                tar[ev['jugador']] += PUNTOS_TARJETA.get(ev.get('tarjeta'), 0)
    nota, ide, liga_de = {}, Counter(), {}
    for liga in k['clasificaciones']:
        for nom, eq, media, jug, aus, pid in ij.temporada(k, liga, PLANTILLAS, minimo=1):
            if pid:
                nota[pid] = (nom, eq, media, jug)
                liga_de[pid] = liga
        for J in sorted({m['round'] for m in ms if m['group_name'] == liga}):
            try:
                r = ij.calcula(k, liga, J, PLANTILLAS)
            except Exception:
                r = None
            if not r:
                continue
            idx = {(v['nombre'], v['equipo']): p for p, v in r['notas'].items()}
            for x in r['jugadores']:
                if idx.get((x['nombre'], x['equipo'])):
                    ide[idx[(x['nombre'], x['equipo'])]] += 1
    filas = []
    for pid, (nom, eq, media, jug) in nota.items():
        t = eq_de.get(pid, eq)
        if not tpj.get(t) or conv[pid] / tpj[t] < BALON_PESOS['asistencia']:
            continue
        p = (pos.get(pid) or Counter()).most_common(1)
        p = (p[0][0] if p else None) or (PLANTILLAS.get(pid) or {}).get('pos')
        if not p:
            continue
        filas.append({'jugador': nom, 'equipo': nombre_equipo(eq), 'liga': NOMBRE_LIGA.get(liga_de[pid], liga_de[pid].title()), 'pos': p,
                      'indice': round(media + BALON_PESOS['mvp'] * mvp[pid] + BALON_PESOS['ideal'] * ide[pid], 2), 'nota': round(media, 2),
                      'mvp': mvp[pid], 'ideal': ide[pid], 'tarjetas': tar[pid], 'asistencia': round(100 * conv[pid] / tpj[t]), 'pj': conv[pid]})
    filas.sort(key=lambda x: (-x['indice'], x['tarjetas'], -x['pj']))
    BALON_FILAS[:] = filas
    return [{'puesto': nombre, 'jugadores': [x for x in filas if x['pos'] == clave][:n]} for clave, nombre, n in BALON_CUPOS]


def ideal_de(ij, k, liga, n):
    if not ij:
        return None
    try:  # sólo el cálculo local (Nota Pava); la web no llama a la API de Klasifica
        r = ij.calcula(k, liga, n, PLANTILLAS)
    except Exception as ex:
        print(f'AVISO: 7 ideal {liga} J{n}: {ex}')
        return None
    if not r or not r.get('jugadores'):
        return None
    return {'formacion': r.get('formacion', '1-3-2-1'), 'fuente': r.get('fuente'), 'jugadores': [
        {'pos': x['pos'], 'nombre': x['nombre'], 'equipo': nombre_equipo(x['equipo']), 'nota': x.get('nota'), 'detalle': x.get('detalle', ''),
         'mvp': bool(x.get('mvp'))} for x in r['jugadores']]}


def slug_equipo(n):
    if n in MARCA:
        return MARCA[n][1]
    import re
    import unicodedata
    t = unicodedata.normalize('NFD', n.lower())
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', re.sub(r'\bfc\b', '', t)).strip('-')


def equipos(k, pr):
    """Ficha de cada equipo activo (presi, 19/12/2026: «un apartado donde verifique los equipos que tenemos activos en la misma
    web, al tener klasifica podemos meter todos esos datos»): clasificación, forma, resultados, próximo partido, goleadores,
    MVPs y fair play. Solo datos de Klasifica; nunca quién está a una amarilla de sanción."""
    from collections import Counter
    from historia import equipo_de_jugador
    hoy = dt.date.today().isoformat()
    tarj = pr.tarjetas(k)[0] if pr else {}
    out = []
    en_ligas = Counter(t['team_name'] for tabla in k['clasificaciones'].values() for t in tabla)
    liga_actual = {}  # la de su último partido del calendario, jugado o no
    for m in sorted(k['partidos'], key=lambda m: m['date']):
        liga_actual[m['home_team']['name']] = liga_actual[m['away_team']['name']] = m['group_name']
    for liga, tabla in k['clasificaciones'].items():
        for t in tabla:
            n = t['team_name']
            if en_ligas[n] > 1 and liga_actual.get(n, liga) != liga:
                continue
            # Todos sus partidos de la temporada, también los de la liga de la que viene (ascensos y descensos del segundo split)
            ms = sorted((m for m in k['partidos'] if n in (m['home_team']['name'], m['away_team']['name'])), key=lambda m: m['date'])
            jug, forma, res = [m for m in ms if m['status'] == 'played'], [], []
            for m in jug:
                loc = m['home_team']['name'] == n
                gf, gc = (m['home_goals'], m['away_goals']) if loc else (m['away_goals'], m['home_goals'])
                r = 'G' if gf > gc else 'E' if gf == gc else 'P'
                forma.append(r)
                riv = m['away_team'] if loc else m['home_team']
                res.append({'jornada': m['round'], 'fecha': m['date'][:10], 'rival': nombre_equipo(riv['name']), 'escudo_r': riv.get('shield_url'),
                            'casa': loc, 'gf': gf, 'gc': gc, 'r': r, 'mvp': nombre_mvp(m) or None})
            prox = next((m for m in ms if m['status'] == 'pending' and m['date'][:10] >= hoy), None)
            gol, nom = Counter(), {}
            for m in jug:
                for x in k['eventos'].get(str(m['id']), []):
                    if x['tipo'] == 'goal' and x['jugador'] and x['gol_tipo'] != 'own_goal' and x['equipo'] == n:
                        gol[x['jugador']] += 1
                        nom[x['jugador']] = x['jugador_nombre']
            def jn(pid):
                f = PLANTILLAS.get(pid)
                return PB.nombre_jugador(f.get('first', ''), f.get('last', ''), f.get('alias', '')) if (PB and f) else (PB.nombre_jugador(nom.get(pid, '')) if PB else nom.get(pid, ''))
            mv = Counter()
            for m in jug:
                v = m.get('mvp') or {}
                if v.get('player_id') and equipo_de_jugador(k, v['player_id']) == n:
                    mv[v['player_id']] += 1
                    nom.setdefault(v['player_id'], v.get('name', ''))
            plantilla = {x['id'] for m in jug for x in (k.get('titulares', {}).get(str(m['id']), {}).get(n) or []) if x.get('convocado')}
            c = tarj.get(n, Counter())
            out.append({'nombre': nombre_equipo(n), 'slug': slug_equipo(n), 'liga': NOMBRE_LIGA.get(liga, liga.title()), 'klasifica_id': t.get('team_id'),
                        'sede': SEDE_WEB.get(next((m for m in reversed(ms) if m['group_name'] == liga), ms[-1])['venue']['name']) if ms else None, 'escudo': t.get('shield_url'),
                        'colores': [t.get('primary_color'), t.get('secondary_color')], 'instagram': IG_EQ.get(n),
                        'pos': t['position'], 'pj': t['played'], 'g': t['won'], 'e': t['drawn'], 'p': t['lost'], 'gf': t['goals_for'],
                        'gc': t['goals_against'], 'pts': t['points'], 'equipos_liga': len(tabla), 'forma': forma[-5:], 'resultados': res,
                        'proximo': {'fecha': prox['date'][:10], 'hora': prox['date'][11:16], 'rival': nombre_equipo(
                            (prox['away_team'] if prox['home_team']['name'] == n else prox['home_team'])['name'])} if prox else None,
                        'goleadores': [{'jugador': jn(pid), 'n': v} for pid, v in gol.most_common(5)],
                        'mvps': [{'jugador': jn(pid), 'n': v} for pid, v in mv.most_common(5)],
                        'jugadores': len(plantilla), 'fairplay': sum({'yellow': 1, 'blue': 3, 'red': 5}[x] * v for x, v in c.items())})
    # Quien ya no sale en ninguna tabla (baja de liga y la nueva aún no está cargada) conserva su última ficha: su página no desaparece
    estan = {x['slug'] for x in out}
    juegan = {slug_equipo(m[c]['name']) for m in k['partidos'] for c in ('home_team', 'away_team')}
    for x in (lee(os.path.join(DATOS, 'equipos.json'), {}) or {}).get('equipos', []):
        if x['slug'] not in estan and x['slug'] in juegan:
            print(f"AVISO: {x['nombre']} no está en ninguna tabla; se conserva su última ficha")
            out.append(x)
    return out


def huella(j):
    """Lo que cuenta como cambio visible de una jornada."""
    s = {'res': sorted((p['local'], p['gl'], p['gv']) for l in j['ligas'].values() for p in l['partidos'] if p['estado'] == 'jugado'),
         'fotos': {k: v['n'] // ESCALON_FOTOS + 1 for k, v in j['fotos'].items()},
         'yt': sorted(v['url'] for v in j['youtube']), 'ig': sorted(v['url'] for v in j['instagram']),
         'mvp': sorted(p.get('mvp') or '' for l in j['ligas'].values() for p in l['partidos']),
         'ideal': {n: [x['nombre'] for x in (l.get('ideal') or {}).get('jugadores', [])] for n, l in j['ligas'].items()}}
    return hashlib.sha1(json.dumps(s, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def desfases(partidos):
    """{grupo: jornadas de desfase}: 0 para las ligas que empezaron con la temporada; para una liga que empieza más tarde, el
    número de la jornada de las demás que cae la misma semana que su jornada 1, menos 1."""
    grupos = {}
    for m in partidos:
        grupos.setdefault(m['group_name'], []).append(m)
    inicio = {}
    for g, ms in grupos.items():
        r0 = min(m['round'] for m in ms)
        inicio[g] = dt.date.fromisoformat(min(m['date'] for m in ms if m['round'] == r0)[:10])
    if not inicio:
        return {}
    d0 = min(inicio.values())
    base = {}
    for g, ms in grupos.items():
        if (inicio[g] - d0).days <= 6:
            for m in ms:
                d = dt.date.fromisoformat(m['date'][:10])
                base[m['round']] = min(base.get(m['round'], d), d)
    out = {}
    for g, ms in grupos.items():
        if (inicio[g] - d0).days <= 6 or not base:
            continue
        r = min(base, key=lambda x: abs((base[x] - inicio[g]).days))
        out[g] = r - min(m['round'] for m in ms)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bot', required=True, help='carpeta liga-pava-posts del bot')
    ap.add_argument('--temporada', type=int, default=5)
    ap.add_argument('--simula', action='store_true', help='no escribe nada: solo dice si habría VERSION')
    a = ap.parse_args()
    global SIMULA
    SIMULA = a.simula
    k, fecha_k = klasifica(a.bot)
    nombra_ligas(k)
    ref = os.path.join(os.path.dirname(os.path.abspath(a.bot)), 'skill-liga-pava', 'reference')
    MARCA.update({x: v for x, v in lee(os.path.join(ref, 'equipos-klasifica.json'), {}).items() if not x.startswith('_')})
    IG_EQ.update({x: v for x, v in lee(os.path.join(ref, 'equipos-instagram.json'), {}).items() if not x.startswith('_')})
    ij, pb = herramientas_bot(a.bot)
    fotos = fotos_por_jornada(a.bot)
    ig = instagram(a.bot)
    yt = lee(os.path.join(DATOS, 'youtube.json'), [])
    # Directos nuevos que ha visto el bot en el canal (web_bot.py los apunta en bot/youtube-web.json)
    vistos = {v['id'] for v in yt}
    nuevos = [v for v in lee(os.path.join(a.bot, 'bot', 'youtube-web.json'), []) if v['id'] not in vistos]
    if nuevos:
        yt = sorted(yt + nuevos, key=lambda v: (v.get('temporada', 5), v['jornada'], v['sede'], v['titulo']))
        escribe(os.path.join(DATOS, 'youtube.json'), yt)
    versiones = lee(os.path.join(DATOS, 'versiones.json'), [])
    avisos = []
    if not fotos:
        avisos.append('sin fotos de Facebook')

    # ---- temporada (clasificación y cifras actuales) ----
    clas = {NOMBRE_LIGA.get(l, l.title()): [{'pos': t['position'], 'equipo': nombre_equipo(t['team_name']), 'escudo': t.get('shield_url'),
              'pj': t['played'], 'g': t['won'], 'e': t['drawn'], 'p': t['lost'], 'gf': t['goals_for'], 'gc': t['goals_against'],
              'pts': t['points']} for t in tabla] for l, tabla in k['clasificaciones'].items()}
    gol = [{'jugador': f"{g['player__first_name']} {g['player__last_name']}".strip(), 'equipo': nombre_equipo(g['team__name']),
            'goles': g.get('goals') or g.get('total_goals')} for g in k['goleadores'][:10]]
    r = k['resumen']
    escribe(os.path.join(DATOS, 'temporada.json'), {'fuente': f'Klasifica, {fecha_k}', 'jugadores': r['players_teams']['players'],
            'equipos': r['players_teams']['teams'], 'partidos_jugados': r['matches']['played'], 'clasificaciones': clas, 'goleadores': gol,
            'premios': premios_temporada(k, pb, PR, ij)})
    escribe(os.path.join(DATOS, 'equipos.json'), {'fuente': f'Klasifica, {fecha_k}', 'equipos': equipos(k, PR)})

    # ---- jornadas ----
    # Ligas que empiezan más tarde (presi, 21/12/2026: Liga Oro mañanas arranca en enero, su jornada 1 cae con la jornada 10 de
    # las demás): cada liga se desplaza para caer en la página de su fecha y guarda su propio número de jornada.
    desfase = desfases(k['partidos'])
    rondas = {}
    for m in k['partidos']:
        rondas.setdefault(m['round'] + desfase.get(m['group_name'], 0), []).append(m)
    cambios = []
    for n, ms in sorted(rondas.items()):
        jugados = [m for m in ms if m['status'] == 'played']
        if not jugados:
            continue
        fecha = min(m['date'] for m in jugados)[:10]
        ligas = {}
        for m in sorted(ms, key=lambda m: m['date']):
            if m['status'] not in ('played', 'cancelled'):
                continue
            l = ligas.setdefault(NOMBRE_LIGA.get(m['group_name'], m['group_name'].title()),
                                 {'sede': SEDE_WEB.get(m['venue']['name']), 'partidos': [], '_k': m['group_name']})
            if desfase.get(m['group_name']):
                l['jornada'] = m['round']
            l['partidos'].append({'local': nombre_equipo(m['home_team']['name']), 'visitante': nombre_equipo(m['away_team']['name']),
                                  'escudo_l': m['home_team'].get('shield_url'), 'escudo_v': m['away_team'].get('shield_url'),
                                  'gl': m['home_goals'], 'gv': m['away_goals'], 'hora': m['date'][11:16],
                                  'estado': 'jugado' if m['status'] == 'played' else 'aplazado', 'mvp': nombre_mvp(m) or None})
        for nombre, l in ligas.items():
            l['cronica'] = cronica(nombre, l['partidos'])
            l['ideal'] = ideal_de(ij, k, l.pop('_k'), l.get('jornada') or n)
        fj = fotos.get(n, {})
        fotos_web = {}
        for sede, al in fj.items():
            rutas = []
            for i, f in enumerate(al['mejores']):
                dest = os.path.join(FOTOS_WEB, f't{a.temporada}-j{n:02d}', f'{sede}-{i + 1}.jpg')
                copia_foto(a.bot, f, dest)
                rutas.append(os.path.relpath(dest, os.path.join(RAIZ, 'public')).replace('\\', '/'))
            fotos_web[sede] = {'album': al['album'], 'n': al['n'], 'fotos': rutas}
        fin = (dt.date.fromisoformat(fecha) + dt.timedelta(days=6)).isoformat()
        j = {'temporada': a.temporada, 'jornada': n, 'fecha': fecha, 'ligas': ligas, 'fotos': fotos_web,
             'instagram': [p for p in ig if fecha <= p['fecha'] <= fin][:6],
             'youtube': [v for v in yt if v.get('jornada') == n and v.get('temporada', a.temporada) == a.temporada]}
        # (Antes salía aquí el «jugador de la jornada» de Klasifica, que sólo existe para la última jornada: por eso se veía
        # siempre el mismo. Ahora cada partido lleva su MVP y cada liga su 7 ideal de esa jornada.)
        p = os.path.join(DATOS, 'jornadas', f't{a.temporada}-j{n:02d}.json')
        ant = lee(p, {})
        h = huella(j)
        j['version'] = ant.get('version', 0) + (1 if ant.get('huella') != h else 0)
        j['huella'] = h
        j['actualizada'] = ant.get('actualizada') if ant.get('huella') == h else dt.date.today().isoformat()
        if ant.get('huella') != h:
            que = []
            if not ant:
                que.append('página nueva')
            else:
                base = lambda x: {'res': sorted((p['local'], p['gl'], p['gv']) for l in x['ligas'].values() for p in l['partidos'] if p['estado'] == 'jugado')}
                if base(j) != base(ant):
                    que.append('resultados')
                if [p.get('mvp') for l in j['ligas'].values() for p in l['partidos']] != [p.get('mvp') for l in ant['ligas'].values() for p in l['partidos']] \
                        or {n2: l.get('ideal') and [x['nombre'] for x in l['ideal']['jugadores']] for n2, l in j['ligas'].items()} != \
                        {n2: l.get('ideal') and [x['nombre'] for x in l['ideal']['jugadores']] for n2, l in ant['ligas'].items()}:
                    que.append('MVP y 7 ideal')
                if {k2: v['n'] // ESCALON_FOTOS for k2, v in j['fotos'].items()} != {k2: v['n'] // ESCALON_FOTOS for k2, v in ant.get('fotos', {}).items()}:
                    que.append(f"fotos ({sum(v['n'] for v in j['fotos'].values())})")
                if len(j['youtube']) != len(ant.get('youtube', [])):
                    que.append('vídeo de YouTube')
                if len(j['instagram']) != len(ant.get('instagram', [])):
                    que.append('Instagram')
            cambios.append(f"J{n} v{j['version']}: {', '.join(que) or 'datos'}")
        escribe(p, j)
    # Reseñas de Google (google_bot.py --resenas las apunta en el bot): versión nueva si cambia la nota, si llegan a 5 o cada 5 más
    g = lee(os.path.join(a.bot, 'bot', 'google-resenas.json'), {})
    ga = lee(os.path.join(DATOS, 'google.json'), {})
    if g and (g['nota'], g['total']) != (ga.get('nota'), ga.get('total')):
        escribe(os.path.join(DATOS, 'google.json'), g)
        if g['total'] >= 5 and (g['nota'] != ga.get('nota') or g['total'] // 5 != ga.get('total', 0) // 5):
            cambios.append(f"Reseñas de Google: {str(g['nota']).replace('.', ',')} ({g['total']})")
    if cambios:
        versiones.append({'fecha': dt.datetime.now().isoformat(timespec='minutes'), 'cambios': cambios, 'fuente': f'Klasifica {fecha_k}'})
        escribe(os.path.join(DATOS, 'versiones.json'), versiones)
    for x in avisos:
        print('AVISO:', x)
    if not SIMULA:
        from portadas_ig import portadas  # portadas de Instagram que falten (no cambia la versión)
        portadas(a.bot)
    print('VERSION: ' + ' · '.join(cambios) if cambios else 'SIN CAMBIOS')


if __name__ == '__main__':
    main()
