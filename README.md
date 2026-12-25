# La Liga Pava · fuente de la web oficial

Web estática generada a partir de datos, pensada para buscadores e IAs: una página por pregunta, todo el texto en el HTML,
datos estructurados schema.org, `sitemap.xml` con fechas y `llms.txt`.

- `datos/liga.json`: los datos oficiales (precios, sedes, competiciones, gala…). **Un dato, un sitio**: se cambia aquí.
- `datos/temporada.json`, `datos/jornadas/*.json`, `datos/versiones.json`: los escribe `generador/sincronizar.py` con lo que ya tiene el bot (Klasifica, álbumes de Facebook, Instagram, `datos/youtube.json`).
- `generador/construir.py`: genera `public/` (lo que sirve Vercel).
- `generador/actualizar.py`: sincroniza + construye y hace commit sólo si hay una versión significativa (resultados nuevos, álbum de fotos nuevo o +50 fotos, vídeo, publicación). `--publicar` hace el push.
- `estilo/`: CSS y JS (tokens de la web actual: naranja #F26B1F, oro #E9B94A, Anton/Archivo/JetBrains Mono).

```
python generador/actualizar.py --bot "D:/CLAUDE CEREBRO/bot telegram/liga-pava-posts"
```

Pendiente de confirmar (no se publica hasta entonces): ver `pendiente` en `datos/liga.json`.

Artículo de jornada (qué datos usa, cuándo cambia de versión, qué páginas toca y qué falta): [ARTICULO_JORNADA.md](ARTICULO_JORNADA.md)

## Web oficial (desde el 25/12/2026)
Presi, 25/12/2026: «la web la puedes cambiar ya a la oficial de github pero guarda una copia de seguridad de la que hay ahora... y que esté todo optimizado para IA».
- Se publica en https://www.laligapava.com (repositorio `laligapava/laligapava.github.io`, servido por Vercel) con `python generador/publicar_oficial.py --rama main`. El push a este repositorio NO cambia la web oficial.
- Web anterior: rama `copia-web-anterior-2026-12-25` y etiqueta `web-anterior-2026-12-25` en ese repositorio, y `copias-seguridad/` en el disco.
- `../auditoria.py public https://www.laligapava.com` revisa enlaces, títulos, canónicas, datos estructurados y sitemap.

## Borrador: página para equipos de Barcelona (25/12/2026)
Presi: «Prepárala y así luego veo si la publicamos». `LIGA_BORRADOR=1 python generador/construir.py` la construye en `../borrador-web/`, fuera de `public/`. Para publicarla, con su sí: `pagina_barcelona.publicada` a `true` en `datos/liga.json`, construir y `publicar_oficial.py --rama main`.
