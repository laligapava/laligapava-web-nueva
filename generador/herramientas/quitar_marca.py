"""Quita la marca de agua «LALIGAPAVA · FÚTBOL 7 EN DIRECTO» de la esquina inferior derecha (presi, 19/12/2026:
«de las fotos intenta que no salga la marca de agua de la liga pava»). No recorta la foto.
La marca tiene tamaño y posición fijos respecto al alto de la foto (medido: de 0,1685·h a 0,0195·h desde la derecha y de
0,0696·h a 0,0374·h desde abajo). Se usa la forma exacta de las letras (plantilla sacada de una foto con césped liso detrás),
así solo se rellenan los píxeles del texto y no se toca a nadie que esté en la esquina.
Uso: python quitar_marca.py plantilla.png entrada.jpg salida.jpg [max_lado]
     python quitar_marca.py --plantilla foto_limpia.jpg plantilla.png"""
import sys
import cv2
import numpy as np

R0, R1, B0, B1 = .1735, .0145, .0746, .0324  # caja con margen, en fracción del alto


def caja(h, w):
    return w - int(R0 * h), h - int(B0 * h), w - int(R1 * h), h - int(B1 * h)


def lee(p, modo=cv2.IMREAD_COLOR):
    return cv2.imdecode(np.fromfile(p, np.uint8), modo)


if sys.argv[1] == '--plantilla':
    im = lee(sys.argv[2]); h, w = im.shape[:2]
    x0, y0, x1, y1 = caja(h, w)
    z = cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    m = ((z[..., 2] > 120) & (z[..., 1] < 80)).astype(np.uint8) * 255
    cv2.imencode('.png', m)[1].tofile(sys.argv[3]); print('plantilla', m.shape, int(m.sum() / 255)); sys.exit()

pl = lee(sys.argv[1], cv2.IMREAD_GRAYSCALE)
ent, sal = sys.argv[2], sys.argv[3]
lado = int(sys.argv[4]) if len(sys.argv) > 4 else 1600
im = lee(ent); h, w = im.shape[:2]
x0, y0, x1, y1 = caja(h, w)
p = cv2.resize(pl, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
p = (p > 60).astype(np.uint8) * 255
p = cv2.dilate(p, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), iterations=2)
mask = np.zeros((h, w), np.uint8); mask[y0:y1, x0:x1] = p
out = cv2.inpaint(im, mask, 7, cv2.INPAINT_TELEA)
# grano del césped alrededor, para que el relleno no quede liso
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
alrededor = cv2.dilate(mask, k, iterations=5) & ~cv2.dilate(mask, k, iterations=1)
ruido = im[alrededor > 0].astype(np.float32)
if len(ruido):
    sd = ruido.std(axis=0) * .5
    g = np.random.default_rng(7).normal(0, 1, (h, w, 1)).astype(np.float32) * sd
    suave = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), 2)[..., None]
    out = np.clip(out.astype(np.float32) + g * suave, 0, 255).astype(np.uint8)
esc = min(1, lado / max(h, w))
if esc < 1:
    out = cv2.resize(out, (round(w * esc), round(h * esc)), interpolation=cv2.INTER_AREA)
cv2.imencode('.jpg', out, [cv2.IMWRITE_JPEG_QUALITY, 84, cv2.IMWRITE_JPEG_OPTIMIZE, 1])[1].tofile(sal)
print(sal, out.shape[1], out.shape[0])
