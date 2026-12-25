"""Copia public/ al repositorio de la web oficial (laligapava/laligapava.github.io, la sirve Vercel en www.laligapava.com).
Presi, 25/12/2026: «la web la puedes cambiar ya a la oficial de github pero guarda una copia de seguridad de la que hay ahora».
Uso: python generador/publicar_oficial.py --rama prueba   (vista previa) · python generador/publicar_oficial.py --rama main
Copia de la web anterior: rama copia-web-anterior-2026-12-25 y etiqueta web-anterior-2026-12-25 en ese repositorio."""
import argparse, json, os, shutil, subprocess, sys
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PUB = os.path.join(AQUI, 'public'); DES = os.path.join(os.path.dirname(AQUI), 'web-actual')
FUERA = {'privacidad-cookies.html'}   # con cleanUrls chocaría con /privacidad-cookies/
UN_ANO = [{'key': 'Cache-Control', 'value': 'public, max-age=31536000, immutable'}]
VERCEL = {'cleanUrls': True, 'trailingSlash': True, 'headers': [
    {'source': '/(.*)', 'headers': [{'key': 'X-Content-Type-Options', 'value': 'nosniff'}, {'key': 'Referrer-Policy', 'value': 'strict-origin-when-cross-origin'}]},
    {'source': '/assets/(.*)', 'headers': [{'key': 'Cache-Control', 'value': 'public, max-age=604800, stale-while-revalidate=2592000'}]},
    {'source': '/fotos/(.*)', 'headers': UN_ANO}, {'source': '/web.(css|js)', 'headers': UN_ANO}]}
def git(*a): return subprocess.run(['git', '-C', DES, *a], check=True, capture_output=True, text=True, encoding='utf-8').stdout.strip()
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--rama', required=True); a = ap.parse_args()
    if git('status', '--porcelain'): sys.exit('ABORTO: hay cambios sin guardar en ' + DES)
    git('fetch', 'origin'); git('checkout', '-q', '-B', a.rama, 'origin/main')
    for f in os.listdir(DES):
        if f != '.git': p = os.path.join(DES, f); shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    shutil.copytree(PUB, DES, dirs_exist_ok=True, ignore=lambda d, fs: [f for f in fs if f in FUERA and os.path.samefile(d, PUB)])
    json.dump(VERCEL, open(os.path.join(DES, 'vercel.json'), 'w'), indent=1); open(os.path.join(DES, '.nojekyll'), 'w').close()
    git('add', '-A')
    if not git('status', '--porcelain'): return print('Sin cambios')
    git('commit', '-q', '-m', 'Web de La Liga Pava actualizada desde laligapava-web-nueva\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>'); print(git('push', 'origin', a.rama) or 'subido', git('rev-parse', '--short', 'HEAD'))
if __name__ == '__main__': main()
