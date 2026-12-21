# La Liga Pava · web nueva (temporal)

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
