"""La nota de Google en la web, sola. Presi, 02/01/2027: «La valoración de Google no se actualiza en la web? Podría ser automáticamente».

    python generador/resenas_web.py 4,9 7            → la apunta, construye y publica en www.laligapava.com si ha cambiado
    python generador/resenas_web.py 4,9 7 --simula   → solo dice qué haría

Lo lanza cada día la tarea google-fotos-pava. Solo publica la nota: si al construir cambiara algo más, lo deja todo como estaba y avisa.
Lo demás (jornadas, fotos, vídeos) sigue saliendo con el botón «Publicar» de Telegram.
"""
import datetime as dt
import json
import os
import re
import sys

from actualizar import Fallo, RAIZ, corre

WEB = os.path.join(RAIZ, 'datos', 'google.json')
BOT = os.path.normpath(os.path.join(RAIZ, '..', '..', 'bot telegram', 'liga-pava-posts', 'bot', 'google-resenas.json'))
# únicos ficheros que puede tocar un cambio de nota
PERMITIDOS = {'datos/google.json', 'public/index.html', 'public/sitemap.xml'}
INSIGNIA = re.compile(r'<a class="g-res".*?</a>', re.S)
PORTADA = os.path.join(RAIZ, 'public', 'index.html')


def escribe(p, d):
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def portada():
    with open(PORTADA, encoding='utf-8') as f:
        return f.read()


def main():
    a = [x for x in sys.argv[1:] if x != '--simula']
    if len(a) != 2 or not re.fullmatch(r'[1-5]([.,]\d)?', a[0]) or not a[1].isdigit():
        sys.exit(__doc__)
    nota, total = float(a[0].replace(',', '.')), int(a[1])
    with open(WEB, encoding='utf-8') as f:
        ant = json.load(f)
    if nota > 5 or total < 5 or total < ant['total'] - 3 or abs(nota - ant['nota']) > 0.5:
        raise Fallo(f"{nota} ({total}) no cuadra con lo anterior, {ant['nota']} ({ant['total']}): que lo mire Claude")
    if (nota, total) == (ant['nota'], ant['total']):
        return print('SIN CAMBIOS')
    print(f"CAMBIA: {ant['nota']} ({ant['total']}) → {nota} ({total})")
    if '--simula' in sys.argv:
        return
    if corre('git', 'status', '--porcelain'):
        raise Fallo('hay cambios sin guardar en la carpeta de la web; se reintenta mañana')
    d = {'nota': nota, 'total': total, 'fecha': dt.date.today().isoformat()}
    vieja = portada()
    try:
        escribe(WEB, d)
        corre(sys.executable, '-X', 'utf8', os.path.join('generador', 'construir.py'))
        tocados = set(corre('git', '-c', 'core.quotepath=off', 'diff', '--name-only').splitlines()) | set(corre('git', 'ls-files', '-o', '--exclude-standard').splitlines())
        if tocados - PERMITIDOS:
            raise Fallo('cambiaría algo más que la nota: ' + ', '.join(sorted(tocados - PERMITIDOS)[:6]))
        nueva = portada()
        if INSIGNIA.sub('', vieja) != INSIGNIA.sub('', nueva) or f'{nota:.1f}'.replace('.', ',') + ' de 5' not in nueva:
            raise Fallo('la portada cambia en algo más que la nota')
        corre('git', 'add', *sorted(tocados))
        corre('git', 'commit', '-m', f'Web: reseñas de Google {nota} ({total})')
    except Fallo:
        if corre('git', 'status', '--porcelain'):
            corre('git', 'stash', 'push', '-u', '-m', 'resenas_web.py: intento fallido')
        raise
    escribe(BOT, d)   # mismo dato en el bot, para que no lo proponga otra vez
    corre('git', 'push')
    corre(sys.executable, os.path.join('generador', 'publicar_oficial.py'), '--rama', 'main')
    print('PUBLICADO', corre('git', 'rev-parse', '--short', 'HEAD'))


if __name__ == '__main__':
    try:
        main()
    except Fallo as ex:
        sys.exit(f'ABORTO: {ex}')
