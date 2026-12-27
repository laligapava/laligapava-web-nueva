"""Copia public/ al repositorio de la web oficial (laligapava/laligapava.github.io, la sirve Vercel en www.laligapava.com).
Presi, 25/12/2026: «la web la puedes cambiar ya a la oficial de github pero guarda una copia de seguridad de la que hay ahora».
Uso: python generador/publicar_oficial.py --rama prueba   (vista previa) · python generador/publicar_oficial.py --rama main
Copia de la web anterior: rama copia-web-anterior-2026-12-25 y etiqueta web-anterior-2026-12-25 en ese repositorio."""
import argparse, json, os, shutil, subprocess, sys
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PUB = os.path.join(AQUI, 'public'); DES = os.path.join(os.path.dirname(AQUI), 'web-actual')
FUERA = {'privacidad-cookies.html'}   # la sustituye la redirección a /privacidad-cookies/
RAIZ = os.path.join(AQUI, 'raiz')   # archivos que van tal cual a la raíz (verificación de Google Search Console, presi 25/12/2026). No borrar: Google la vuelve a comprobar
# sin cleanUrls, para que el .html de Google responda 200 en su dirección exacta; las .html antiguas se redirigen una a una
UN_ANO = [{'key': 'Cache-Control', 'value': 'public, max-age=31536000, immutable'}]
VERCEL = {'trailingSlash': True, 'redirects': [{'source': o, 'destination': d, 'permanent': True} for o, d in (('/index.html', '/'), ('/pava-media.html', '/pava-media/'), ('/privacidad-cookies.html', '/privacidad-cookies/'),
    # presi, 28/12/2026: Competiciones pasa a Ligas y Eventos a Copas. No quitar: Google y los enlaces antiguos dependen de estas
    ('/competiciones/', '/ligas/'), ('/competiciones/futbol-7/', '/ligas/futbol-7/'), ('/competiciones/futbol-7-femenino/', '/ligas/futbol-7-femenino/'),
    ('/competiciones/futbol-5/', '/ligas/futbol-5/'), ('/eventos/', '/copas/'))], 'headers': [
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
    shutil.copytree(RAIZ, DES, dirs_exist_ok=True)
    json.dump(VERCEL, open(os.path.join(DES, 'vercel.json'), 'w'), indent=1); open(os.path.join(DES, '.nojekyll'), 'w').close()
    git('add', '-A')
    if not git('status', '--porcelain'): return print('Sin cambios')
    git('commit', '-q', '-m', 'Web de La Liga Pava actualizada desde laligapava-web-nueva\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>'); print(git('push', 'origin', a.rama) or 'subido', git('rev-parse', '--short', 'HEAD'))
if __name__ == '__main__': main()
