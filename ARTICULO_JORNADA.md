# Artículo de jornada — lo que el bot necesita saber

Recopilado el 21/12/2026 a partir del código que funciona hoy (`generador/sincronizar.py`, `generador/construir.py`,
`generador/actualizar.py`) y del bot (`skill-liga-pava/scripts/bot_telegram.py`). Si algo de aquí contradice al código,
manda el código y este documento se corrige.

Presi, 19/12/2026: «la web deberia actualizarse cuando se suban las fotos, lo mismo que youtube... que haga versiones
digamos significativas».

---

## 1. Qué es el artículo

Una página por jornada: `public/jornadas/t<T>-jornada-<N>/` (p. ej. `/jornadas/t5-jornada-9/`). Sale del fichero
`datos/jornadas/t<T>-j<NN>.json`, que escribe `sincronizar.py`. **Nadie edita ese JSON a mano**: se regenera entero.

Contenido de la página, de arriba abajo:

| Bloque | De dónde sale |
|---|---|
| Cabecera «Temporada 5 · Jornada N» + fecha | `fecha` = el primer partido jugado de esa ronda |
| Cifras: goles (y media por partido), fotos (y en cuántas sedes), partidos (y en cuántas ligas) | resultados + `fotos[*].n` |
| Partido con más goles | resultados |
| Figuras de la jornada: la mejor Nota Pava de cada liga | `ligas[*].ideal.jugadores` |
| Pestaña por liga: partido revelación, resultados con escudo, hora y MVP, y 7 ideal | resultados + `mvp` + `ideal` |
| Galería: pestaña por sede, 4 fotos y botón «Las N fotos en Facebook» | `fotos` |
| «Revive la jornada»: directos de YouTube y enlaces a Twitch de cada sede | `youtube` |
| «Lo mejor de la jornada»: publicaciones de Instagram integradas | `instagram` |
| Pie: «Versión V · actualizada el …» y botones a la jornada anterior y la siguiente | `version`, `actualizada` |
| Datos estructurados para Google: SportsEvent + un VideoObject por vídeo | todo lo anterior |

Cuando ese domingo hay ligas en jornadas distintas (la Liga Oro Domingo Mañana empieza en enero y su jornada 1 cae con la
jornada 10 de las demás), la página es la de esa **fecha**. Cada liga muestra su propio número («· J1»).

## 2. Fuentes: quién las llena y cuándo

Todas son locales. **La sincronización de la web nunca llama a la API de Klasifica.**

| Fuente | Fichero | La llena | Cuándo | ¿Obligatoria? |
|---|---|---|---|---|
| Klasifica: resultados, clasificación, goleadores, MVP | `liga-pava-posts/datos-klasifica/<AAAA-MM-DD>.json` | el bot (`klasifica.py`) | una vez al día, y se refresca si tiene más de 60 min cuando se pide | **Sí**: sin ella, aborta |
| Fotos de Facebook | `liga-pava-posts/fotos/facebook/indice.json` + `rasgos.json` (nitidez, caras) | el bot (`facebook_al_dia` → `facebook.py --ultimos 2`) | cada 6 h; avisa por Telegram si hay un álbum nuevo | No |
| Instagram | `liga-pava-posts/datos-instagram/medios.json` | el bot (`instagram.py`, vía `ig_informe`) | cuando el bot usa el informe y tiene más de 24 h | No |
| YouTube | `laligapava-web-nueva/datos/youtube.json` | **a mano** (ver §7) | cuando sale el directo | No |
| Posiciones del 7 ideal | `liga-pava-posts/bot/posiciones-klasifica.json` | caché del bot | — | No |
| Marca de los equipos e Instagram | `skill-liga-pava/reference/equipos-klasifica.json`, `equipos-instagram.json` | a mano | — | No |

Formato de una entrada de `youtube.json`:

```json
{"temporada": 5, "jornada": 9, "id": "EuBKIAzYMhM", "url": "https://www.youtube.com/watch?v=EuBKIAzYMhM",
 "sede": "Constantí Miranda", "titulo": "Directo Constantí Miranda"}
```

Con varias partes de una misma sede, una entrada por parte («Directo La Pava Stadium · parte 1»…).

## 3. Datos de la jornada (`datos/jornadas/t5-j09.json`)

```text
temporada, jornada, fecha (AAAA-MM-DD)
ligas.<nombre de liga>:
    sede                 la-pava-stadium | constanti-miranda
    jornada              (solo si la liga va desfasada) su número propio
    partidos[]           local, visitante, escudo_l, escudo_v, gl, gv, hora, estado (jugado|aplazado), mvp
    cronica              texto generado de los datos (§4)
    ideal                formacion, fuente, jugadores[7] {pos, nombre, equipo, nota, detalle, mvp}
fotos.<sede>:            album (URL de Facebook), n (nº de fotos), fotos[4] (rutas en public/fotos/t5-j09/)
instagram[]              url, fecha, titulo (1.ª línea del copy, 120 car.)
youtube[]                como en youtube.json
version, huella, actualizada
```

Nombres de liga uniformes (presi, 20/12/2026): Superliga Domingo Mañana · Superliga Domingo Tarde · Liga Oro Domingo
Tarde · Liga Oro Domingo Mañana. Los equipos salen con su nombre de marca, no con el de Klasifica.

## 4. Qué se calcula (nada se inventa)

- **Crónica de cada liga**: goles totales de la liga, el resultado más contundente (si gana por 3 o más) y el más
  ajustado (empate o victoria por la mínima). Solo con el dato.
- **MVP de cada partido**: el de Klasifica, partido a partido. Antes salía siempre el mismo jugador, porque Klasifica
  solo da el «jugador de la jornada» de la última. Presi, 19/12/2026: «la jornada no se actualiza el mvp».
- **7 ideal de cada liga**: la Nota Pava del bot (`ideal_jornada.calcula`, sin conexión). Cuenta goles, resultado,
  portería, tarjetas y MVP. **Nunca se mezclan ligas** en títulos individuales (cliente, 26/10/2026).
- **Partido clave / revelación**: el que más mueve la tabla o decide un campeonato. Solo se usan puntos, nunca
  desempates. En la portada es uno de toda la jornada; en el artículo, uno por liga (presi, 20/12/2026).
- **Fotos de la web**: las 4 más nítidas de cada sede, horizontales y con gente. Se copian a 1280 px en JPEG 82, **sin
  recortar** (caras enteras).
- **Instagram**: las publicaciones de los 7 días desde la fecha de la jornada, como mucho 6.
- **Jornadas de liga** (para «Así va la carrera»): 2 × (equipos − 1). Mañanas, con 8 equipos, 14; tardes, con 10, 18.
  Presi, 21/12/2026: «las ligas de mañanas al ser 8 equipos, son de 14 jornadas, de tarde son 18». La copa no cuenta.

## 5. Cuándo hay versión nueva (versión significativa)

Cada jornada guarda una **huella**. Si cambia, sube `version`, se apunta en `datos/versiones.json` y la última línea
de `sincronizar.py` es `VERSION: J9 v6: fotos (1029) · …`. Si no cambia nada, la última línea es `SIN CAMBIOS`.

| Cambia | Etiqueta en la versión |
|---|---|
| La jornada aparece por primera vez | `página nueva` |
| Un resultado (marcador o partido jugado) | `resultados` |
| Un MVP o el 7 ideal | `MVP y 7 ideal` |
| El álbum de fotos aparece o cruza un múltiplo de 50 | `fotos (N)` |
| Un vídeo de YouTube más o menos | `vídeo de YouTube` |
| Una publicación de Instagram más o menos | `Instagram` |

Lo que **no** crea versión: una foto suelta de más (por debajo de 50), likes y comentarios.

También se descarta una descarga de Klasifica que traiga equipos repetidos o un equipo en dos ligas. Pasó el 19/12/2026,
mientras se montaban los grupos de enero. Se usa entonces la anterior que esté entera.

## 6. Qué más cambia en la web con una versión

Una jornada nueva o actualizada no solo toca su página. `construir.py` rehace las 55 páginas, y con los datos de la
jornada cambian:

| Página | Qué cambia |
|---|---|
| Portada `/` | «Lo último de la liga»: la tarjeta de la **última jornada** (goles, partido clave, MVP de cada liga y nº de fotos). También «Así van los premios», con jornada X de N y las que faltan |
| `/jornadas/` | La tarjeta de la jornada (partidos · goles · fotos) y las pestañas Clasificación, Premios y Balón de Oro |
| `/sedes/<sede>/` | «Lo último en este campo»: las 4 fotos de la última jornada con fotos de esa sede |
| `/gala/` | «Así va la carrera»: rankings y la línea de jornada |
| `/equipos/` y `/equipos/<slug>/` | Datos de temporada de cada equipo (`datos/equipos.json`) |
| `sitemap.xml` | Fecha de la jornada y sus fotos |
| `llms.txt` / `llms-full.txt` | Resumen de la última jornada |
| Pie de todas las páginas | «Actualizado el …» |

Además, `sincronizar.py` reescribe `datos/temporada.json` en cada pasada: clasificación, goleadores y premios en juego
(pichichi, zamora, MVP, fair play y Balón de Oro, por liga). **Nunca se publica «al límite»**, es decir, a una amarilla de
la sanción.

## 7. El flujo

```text
1. El bot ya mantiene las fuentes (§2).
2. web_bot.py (bucle del bot) ve datos, fotos o vídeos nuevos y, con la jornada cerrada, lanza
   python generador/actualizar.py --bot "D:/CLAUDE CEREBRO/bot telegram/liga-pava-posts" --simula   (no toca ningún fichero)
3. Si hay VERSION, el bot pregunta al presi por Telegram: «✅ Publicar en la web» / «Ahora no». También en ➕ Más → 🌐 Actualizar la web.
4. Solo con el botón: actualizar.py … --oficial = sincronizar → construir → commit → push → publicar_oficial.py (www.laligapava.com).
   Si hay cambios a medias en esta carpeta, aborta: al editar la web, deja siempre el commit hecho.
```

Vista previa: https://laligapava.github.io/laligapava-web-nueva/ (marcada noindex). Si el despliegue de Pages falla,
se relanza con `gh workflow run vista-previa.yml`, porque «rerun --failed» falla por artefactos duplicados.

**Reglas que el bot no puede saltarse**

- Nada se publica sin el «sí» del presi. En la web definitiva (`laligapava.github.io`), solo con su aprobación expresa.
- La sincronización no llama a Klasifica. Usa la última descarga del bot.
- Fotos enteras, sin recortar ni tapar caras. Datos de reconocimiento facial, solo en local.
- No se inventan reseñas, cifras, cuentas de Instagram ni crónicas: todo sale del dato.

## 8. Lo que falta hoy

| Falta | Efecto | Propuesta |
|---|---|---|
| Instagram se refresca solo cuando el bot usa el informe | Una publicación nueva puede tardar hasta un día en salir | Refrescar `medios.json` en la misma pasada de `actualizar.py` |
| Copa Pava (Oro y Plata) sin cuadrante | La copa no tiene línea de progreso | El presi lo deja de momento (21/12/2026) |

Hecho el 29/12/2026 (presi: «ve preparando el bot para cuando haya jornada de sincronice con la web»): el bot lanza la sincronización y
apunta los directos nuevos en `bot/youtube-web.json`, que `sincronizar.py` añade a `datos/youtube.json`.

**Segundo split.** En Klasifica es otra fase («Segunda vuelta») del mismo grupo. `klasifica.py` guarda la tabla de la fase que ya ha
empezado (`_fase_tabla`). Un equipo que cambia de liga sale en la liga de su último partido del calendario; si aún no está en ninguna
tabla, conserva su última ficha. Una liga que empieza en enero no tiene campeón de invierno.

## Portadas de Instagram (24/12/2026)

La crónica ya no incrusta el reproductor de Instagram: enseña portadas propias, iguales (4:5), redondeadas y centradas, que abren la
publicación. Presi, 21/12/2026: «la posicion más armónica de los post de instagram en las cronicas de la jornada como hace
mipequeñafabrica, fijate que las pone redondeadas y sin esos acabados que sobresalen».

- `generador/portadas_ig.py` baja las que faltan a `public/assets/ig/<código>.jpg` y apunta el tipo en `datos/instagram-portadas.json`.
  `sincronizar.py` lo lanza al final. Solo lectura; si falla, la web se construye igual y esa publicación no sale.
- `pos` en `instagram-portadas.json`: encuadre vertical a mano (0 arriba, 100 abajo; por defecto 45) si el recorte de un reel corta una cara.

## Equipos: siempre a Klasifica (29/12/2026)

Presi: «me gustaría que todo el apartado de equipos se elimine y que todo aquello que redireccionaba a equipos se redireccione bien a
klasifica». Klasifica es patrocinador y no quiere perder visitas: no volver a crear fichas de equipo en la web. `enlace_eq()` y `url_eq()`
(construir.py) llevan a `klasifica.app/team/ID`; el listado es `/?tab=teams` (`/teams` da 404). Las direcciones antiguas redirigen (`publicar_oficial.py`).

## Reseñas de Google en la portada (presi, 29/12/2026)

«cuando tengamos reseñas podriamos dejar el logo de las valoraciones encima del landing (…) ahi se cambiaria a cada domingo en directo + las valoraciones de google y que puedan clicar para verlas».

- La tarea de Claude `google-fotos-pava` lee la nota → `google_bot.py --resenas` → `bot/google-resenas.json` → `sincronizar.py` → `datos/google.json`.
- La insignia sale sola con 5 reseñas o más (`RESENAS_MIN` en construir.py). «Vuelve el 10 de enero» cambia solo ese día (`data-desde`).
- Sin `aggregateRating`: Google no admite que una web marque las estrellas de su propio negocio.
