"""Un paso para el bot (o para Claude): sincroniza, construye y, si hay VERSIÓN SIGNIFICATIVA, la deja en un commit.

    python generador/actualizar.py --bot "D:/CLAUDE CEREBRO/bot telegram/liga-pava-posts"            → commit local, no publica
    python generador/actualizar.py --bot ... --publicar                                               → además hace git push

Nada sale fuera sin --publicar: el bot sólo lo pasa cuando el presi aprueba la versión en Telegram.
Última línea impresa: «VERSION: …» / «SIN CAMBIOS» (la de sincronizar.py) y, si publica, «PUBLICADO <commit>».
"""
import argparse
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def corre(*args):
    r = subprocess.run(args, cwd=RAIZ, capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        sys.exit(f'ABORTO: {" ".join(args[:3])}…\n{r.stdout}\n{r.stderr}')
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bot', required=True)
    ap.add_argument('--publicar', action='store_true')
    a = ap.parse_args()
    sal = corre(sys.executable, os.path.join('generador', 'sincronizar.py'), '--bot', a.bot)
    print(sal)
    corre(sys.executable, os.path.join('generador', 'construir.py'))
    ultima = sal.splitlines()[-1]
    if ultima.startswith('VERSION'):
        corre('git', 'add', '-A')
        corre('git', 'commit', '-m', ultima.replace('VERSION: ', 'Web: '))
    if a.publicar:
        corre('git', 'push')
        print('PUBLICADO', corre('git', 'rev-parse', '--short', 'HEAD'))


if __name__ == '__main__':
    main()
