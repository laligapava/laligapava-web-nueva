"""Un paso para el bot (o para Claude): sincroniza, construye y, si hay VERSIÓN SIGNIFICATIVA, la deja en un commit.

    python generador/actualizar.py --bot "D:/CLAUDE CEREBRO/bot telegram/liga-pava-posts" --simula     → solo dice si habría versión; no toca nada
    python generador/actualizar.py --bot ...                                                          → commit local, no publica
    python generador/actualizar.py --bot ... --oficial                                                → además lo pone en www.laligapava.com

Nada sale fuera sin --oficial: el bot sólo lo pasa cuando el presi toca «Publicar» en Telegram (web_bot.py).
Última línea impresa: «VERSION: …» / «SIN CAMBIOS» y, si publica, «PUBLICADO <commit>».
Si hay cambios a medias en esta carpeta (alguien editando la web) aborta sin tocarlos. Si falla a mitad, lo generado se guarda en un
«git stash» y la carpeta queda como estaba.
"""
import argparse
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'GIT_TERMINAL_PROMPT': '0', 'GCM_INTERACTIVE': 'never'}   # sin ventanas de contraseña
OCULTA = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


class Fallo(Exception):
    pass


def corre(*args):
    r = subprocess.run(args, cwd=RAIZ, capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV, creationflags=OCULTA)
    if r.returncode:
        raise Fallo(f'{" ".join(args[:3])}…\n{r.stdout[-600:]}\n{r.stderr[-600:]}')
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bot', required=True)
    ap.add_argument('--simula', action='store_true')
    ap.add_argument('--oficial', action='store_true')
    a = ap.parse_args()
    sincroniza = [sys.executable, os.path.join('generador', 'sincronizar.py'), '--bot', a.bot]
    if a.simula:
        print(corre(*sincroniza, '--simula'))
        return
    if corre('git', 'status', '--porcelain'):
        raise Fallo('hay cambios sin guardar en la carpeta de la web')
    try:
        sal = corre(*sincroniza)
        corre(sys.executable, os.path.join('generador', 'construir.py'))
        if corre('git', 'status', '--porcelain'):
            corre('git', 'add', '-A')
            corre('git', 'commit', '-m', sal.splitlines()[-1].replace('VERSION: ', 'Web: ').replace('SIN CAMBIOS', 'Web: datos al día'))
    except Fallo:
        if corre('git', 'status', '--porcelain'):
            corre('git', 'stash', 'push', '-u', '-m', 'actualizar.py: intento fallido')
        raise
    print(sal)
    if a.oficial:
        corre('git', 'push')
        corre(sys.executable, os.path.join('generador', 'publicar_oficial.py'), '--rama', 'main')
        print('PUBLICADO', corre('git', 'rev-parse', '--short', 'HEAD'))


if __name__ == '__main__':
    try:
        main()
    except Fallo as ex:
        sys.exit(f'ABORTO: {ex}')
