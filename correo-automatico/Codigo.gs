/**
 * @OnlyCurrentDoc
 * Formulario «¿Quieres saber más?» de laligapava.com. Se pega en una hoja de cálculo de laligapava@gmail.com
 * (Extensiones > Apps Script) y se publica como aplicación web. Ver LEEME.md.
 * 1) apunta a la persona en la hoja  2) avisa a la liga  3) le manda la información, si ha dejado correo.
 */
var WEB = 'https://www.laligapava.com';
var INTERES = { equipo: 'Inscribir un equipo', jugador: 'Jugar, no tiene equipo', septiembre: 'Ligas de septiembre', otra: 'Otra consulta' };
var CANAL = { whatsapp: 'WhatsApp', llamada: 'Llamada', correo: 'Correo' };
var FRANJA = { manana: 'por la mañana', tarde: 'por la tarde', noche: 'a partir de las 20 h' };
var CABECERA = ['Fecha', 'Nombre', 'Le interesa', 'Prefiere', 'Cuándo', 'Teléfono', 'Correo', 'Mensaje', 'Info enviada', 'Contestado'];
var RESERVA = 15; // correos del día que se guardan para los avisos a la liga (Gmail permite 100 al día)

function doPost(ev) {
  var d;
  try { d = lee((ev && ev.parameter) || {}); } catch (x) { return responde({ ok: false, error: String(x.message || x) }); }
  if (d.robot) return responde({ ok: true, correo: false });
  var clave = 'f' + Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.MD5, d.telefono + '|' + d.correo + '|' + d.interes));
  var lock = LockService.getScriptLock(), hoja, fila;
  lock.waitLock(20000);
  try {
    var cache = CacheService.getScriptCache();
    if (cache.get(clave)) return responde({ ok: true, correo: !!d.correo }); // doble clic o repetido en 10 minutos
    hoja = laHoja();
    hoja.appendRow([new Date(), t(d.nombre), INTERES[d.interes], CANAL[d.canal], FRANJA[d.franja] || '', t(d.telefono), t(d.correo), t(d.mensaje), 'No', '']);
    fila = hoja.getLastRow();
    hoja.getRange(fila, 10).insertCheckboxes();
    cache.put(clave, '1', 600);
  } finally { lock.releaseLock(); }
  // La persona ya está apuntada: si un correo falla, no se pierde.
  try { avisa(d, hoja); } catch (x) { console.error('aviso: ' + x); }
  var enviado = false;
  try { enviado = contesta(d); if (enviado) hoja.getRange(fila, 9).setValue('Sí'); } catch (x) { console.error('respuesta: ' + x); }
  return responde({ ok: true, correo: enviado });
}

function doGet() { return responde({ ok: true, formulario: 'La Liga Pava' }); }

function lee(p) {
  var c = function (k, n) { return String(p[k] || '').replace(/[\u0000-\u001f\u007f]+/g, ' ').trim().slice(0, n); };
  var d = { nombre: c('nombre', 60), interes: c('interes', 20), canal: c('canal', 20), franja: c('franja', 20), telefono: c('telefono', 20), correo: c('correo', 120), mensaje: c('mensaje', 600) };
  d.robot = !!c('web', 50);
  if (!INTERES.hasOwnProperty(d.interes) || !CANAL.hasOwnProperty(d.canal)) throw new Error('faltan datos');
  if (!FRANJA.hasOwnProperty(d.franja) || d.canal !== 'llamada') d.franja = '';
  if (!d.nombre || c('privacidad', 5) !== 'si') throw new Error('faltan datos');
  if (d.canal === 'correo') d.telefono = '';
  var n = d.telefono.replace(/\D/g, '');
  if (d.canal !== 'correo' && (n.length < 9 || n.length > 15)) throw new Error('teléfono');
  if (d.canal === 'correo' && !d.correo) throw new Error('correo');
  if (d.correo && !/^[^\s@,;<>"]+@[^\s@,;<>"]+\.[a-zA-Z]{2,}$/.test(d.correo)) throw new Error('correo');
  return d;
}

function contesta(d) {
  if (!d.correo || MailApp.getRemainingDailyQuota() <= RESERVA) return false;
  var m = JSON.parse(UrlFetchApp.fetch(WEB + '/correos.json').getContentText('UTF-8'))[d.interes];
  // un nombre con enlaces o símbolos no se copia en el correo: nadie puede usarlo para mandar publicidad en nuestro nombre
  var nombre = /^[\p{L}\p{M} .'’-]{1,40}$/u.test(d.nombre) && !/\.\S/.test(d.nombre) ? d.nombre.split(' ')[0] : '';
  var sigue = d.canal === 'whatsapp' ? 'Te escribimos pronto por WhatsApp, como nos has pedido.'
    : d.canal === 'llamada' ? 'Te llamamos pronto' + (d.franja ? ' ' + FRANJA[d.franja] : '') + ', como nos has pedido.'
      : 'Si te queda alguna duda, contesta a este correo.';
  var h = m.html.split('Hola, <b>{{NOMBRE}}</b>:').join(nombre ? 'Hola, <b>' + esc(nombre) + '</b>:' : 'Hola:').split('{{CONTESTA}}').join(sigue);
  MailApp.sendEmail({ to: d.correo, subject: m.asunto, htmlBody: h, body: plano(h), name: 'La Liga Pava' });
  return true;
}

function avisa(d, hoja) {
  var n = d.telefono.replace(/\D/g, ''), b = [], f = function (k, v) { return v ? '<p style="margin:0 0 8px"><b>' + k + ':</b> ' + esc(v) + '</p>' : ''; };
  if (n.length === 9) n = '34' + n;
  var hola = 'Hola, ' + d.nombre + '. Somos La Liga Pava, nos has escrito por la web.';
  if (d.canal === 'whatsapp') b.push(['Contestar por WhatsApp', 'https://wa.me/' + n + '?text=' + encodeURIComponent(hola)]);
  if (d.canal === 'llamada') b.push(['Llamar', 'tel:+' + n]);
  b.push(['Abrir la hoja', hoja.getParent().getUrl()]);
  var h = '<div style="font-family:Arial,sans-serif;font-size:16px;color:#131317">' + f('Nombre', d.nombre) + f('Le interesa', INTERES[d.interes]) + f('Prefiere', CANAL[d.canal] + (d.franja ? ', ' + FRANJA[d.franja] : ''))
    + f('Teléfono', d.telefono) + f('Correo', d.correo) + f('Mensaje', d.mensaje) + '<p style="margin-top:18px">'
    + b.map(function (x) { return '<a href="' + esc(x[1]) + '" style="display:inline-block;margin:0 8px 8px 0;padding:12px 20px;border-radius:999px;background:#F26B1F;color:#fff;text-decoration:none;font-weight:bold">' + x[0] + '</a>'; }).join('') + '</p></div>';
  var o = { to: Session.getEffectiveUser().getEmail(), subject: 'Web: ' + d.nombre + ' · ' + INTERES[d.interes] + ' · ' + CANAL[d.canal], htmlBody: h, body: plano(h), name: 'Web La Liga Pava' };
  if (d.correo) o.replyTo = d.correo;
  MailApp.sendEmail(o);
}

function laHoja() {
  var h = SpreadsheetApp.getActiveSpreadsheet().getSheets()[0];
  if (!h.getLastRow()) { h.appendRow(CABECERA); h.setFrozenRows(1); h.getRange(1, 1, 1, CABECERA.length).setFontWeight('bold'); }
  return h;
}
/** Se ejecuta una vez a mano: pide el permiso y prepara la hoja. */
function preparar() { laHoja(); UrlFetchApp.fetch(WEB + '/'); console.log('Listo. Correos que quedan hoy: ' + MailApp.getRemainingDailyQuota() + ' · ' + Session.getEffectiveUser().getEmail()); }

function t(s) { return /^[=+\-@']/.test(s) ? "'" + s : s; } // que la hoja no lo lea como una fórmula
function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
function plano(h) { return h.replace(/<a [^>]*href="([^"]+)"[^>]*>([^<]*)<\/a>/g, '$2: $1 ').replace(/<br>|<\/(p|h2|li|td|div)>/g, '\n').replace(/<[^>]+>/g, '').replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&#x27;/g, "'").replace(/&amp;/g, '&').replace(/\n\s*\n+/g, '\n\n').trim(); }
function responde(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
