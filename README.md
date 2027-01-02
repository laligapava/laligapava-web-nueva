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

## Página para equipos de Barcelona (publicada el 25/12/2026)
Aprobada por el presi el 25/12/2026 (citas en `pagina_barcelona` de `datos/liga.json`). Para quitarla: `publicada` a `false` y borrar `public/liga-futbol-7-barcelona/`. `LIGA_BORRADOR=1` construye en `../borrador-web/` las páginas sin aprobar.

## Auditoría SEO 02/01/2027
Presi: «Instala las de seo y úsalo para la web pues y de paso audita lo que haya». Skills `seo-audit` y `ai-seo` (coreyhaines31/marketingskills, MIT) instaladas en `~/.claude/skills`.
- Base Search Console 25–30/12: 31 clics, 789 impresiones, posición 12,3; 57 indexadas, 8 no. «futbol 7 sant boi» 14,9; «f7 sant boi» 24,0; «futbol 7 barcelona» 48,6.
- Google 02/01: «liga futbol 7 castelldefels» 1.º; «baix llobregat» 1.º; «sant boi» 2.º (1.º la web del estadio, con su propia liga); «femenina barcelona» 2.º; «barcelona» no sale en la primera página.
- PUBLICADO 02/01/2027 (presi: «Publica los arreglos»): supratítulo con la búsqueda dentro del h1 (ligas, sedes, precios), descripción de Jornadas sin cortar, medidas en las fotos de Pava Media. Copias `*.antes-seo0201.*`.
- Pendiente del presi: enlaces desde la web del Constantí Miranda, Sports La Pava, Klasifica y Wayposs.

## Nota de Google automática (02/01/2027)
Presi: «La valoración de Google no se actualiza en la web? Podría ser automáticamente». La tarea diaria `google-fotos-pava` (21:30, Chrome del presi) lee nota y total y lanza `generador/resenas_web.py NOTA TOTAL`, que publica solo si cambia y solo esa insignia. El resto de la web sigue con el botón de Telegram.
