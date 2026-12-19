/* La Liga Pava · interacción mínima. Todo el contenido está en el HTML (buscadores e IAs lo leen entero);
   el script solo enseña una pestaña, cambia split/temporada y calcula el precio por jugador. */
(function () {
  document.querySelectorAll('[data-tabs]').forEach(function (t) {
    var bs = t.querySelectorAll(':scope > .tabs [role=tab]');
    function abre(id) {
      bs.forEach(function (b) {
        var on = b.getAttribute('aria-controls') === id;
        b.setAttribute('aria-selected', on);
        document.getElementById(b.getAttribute('aria-controls')).hidden = !on;
      });
    }
    bs.forEach(function (b) { b.addEventListener('click', function () { abre(b.getAttribute('aria-controls')); }); });
    if (bs.length) abre(bs[0].getAttribute('aria-controls'));
  });

  // Calculadora de precio (página de precios)
  var fmt = function (n) { return n.toLocaleString('es-ES') + ' €'; };
  document.querySelectorAll('[data-calc]').forEach(function (c) {
    var turno = c.querySelector('[data-g=turno] [aria-pressed=true]'), modo = 'split';
    var r = c.querySelector('input[type=range]');
    function pinta() {
      var precio = +turno.getAttribute('data-' + modo), max = +turno.getAttribute('data-fichas');
      r.max = max; if (+r.value > max) r.value = max;
      var n = +r.value;
      c.querySelector('[data-o=n]').textContent = n;
      c.querySelector('[data-o=total]').textContent = fmt(precio);
      c.querySelector('[data-o=unidad]').textContent = modo === 'split' ? 'por equipo y split' : 'por equipo, temporada completa';
      c.querySelector('[data-o=pp]').textContent = fmt(Math.ceil(precio / n));
      c.querySelector('[data-o=fichas]').textContent = max;
      // Partidos garantizados (presi, 19/12/2026): 8 por split de mañana y fútbol 5, 10 de tarde
      var pj = +turno.getAttribute(modo === 'split' ? 'data-psplit' : 'data-ptemp');
      c.querySelector('[data-o=partidos]').textContent = pj;
      c.querySelector('[data-o=ppart]').textContent = fmt(Math.round(precio / pj));
    }
    c.querySelectorAll('[data-g] button').forEach(function (b) {
      b.addEventListener('click', function () {
        b.parentNode.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
        if (b.parentNode.getAttribute('data-g') === 'turno') turno = b; else modo = b.getAttribute('data-ver');
        pinta();
      });
    });
    r.addEventListener('input', pinta);
    pinta();
  });

  // Mapa de sedes: Leaflet + OpenStreetMap, se descarga solo cuando el mapa entra en pantalla
  var mapas = document.querySelectorAll('[data-mapa]');
  function carga(cb) {
    if (window.L) return cb();
    var css = document.createElement('link'); css.rel = 'stylesheet'; css.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
    css.integrity = 'sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY='; css.crossOrigin = ''; document.head.appendChild(css);
    var js = document.createElement('script'); js.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
    js.integrity = 'sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo='; js.crossOrigin = ''; js.onload = cb; document.head.appendChild(js);
  }
  function pinta_mapa(el) {
    var d = JSON.parse(el.getAttribute('data-mapa')); el.innerHTML = '';
    var m = L.map(el, { scrollWheelZoom: false, attributionControl: true });
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(m);
    var icono = L.divIcon({ className: '', html: '<div class="pin"></div>', iconSize: [22, 22], iconAnchor: [11, 22], popupAnchor: [0, -24] });
    var ms = d.map(function (s) {
      return L.marker([s.lat, s.lng], { icon: icono, title: s.n }).addTo(m)
        .bindPopup('<b>' + s.n + '</b><br>' + s.c + ' · ' + s.k + '<br><a href="' + s.v + '">Ver la sede</a> · <a href="' + s.m + '" rel="noopener">Cómo llegar</a>');
    });
    if (d.length > 1) m.fitBounds(L.latLngBounds(d.map(function (s) { return [s.lat, s.lng]; })), { padding: [50, 50] });
    else m.setView([d[0].lat, d[0].lng], 15);
    m.on('click', function () { m.scrollWheelZoom.enable(); });
    var lista = el.parentNode.querySelector('.mapa-lista');
    if (lista) lista.querySelectorAll('button').forEach(function (b) {
      b.addEventListener('click', function () {
        var i = +b.getAttribute('data-i');
        lista.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
        m.flyTo([d[i].lat, d[i].lng], 15, { duration: .8 }); ms[i].openPopup();
      });
    });
  }
  if (mapas.length) {
    var abre_mapas = function () { carga(function () { mapas.forEach(pinta_mapa); }); };
    if ('IntersectionObserver' in window) {
      var om = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { om.disconnect(); abre_mapas(); } }, { rootMargin: '300px' });
      mapas.forEach(function (x) { om.observe(x); });
    } else abre_mapas();
  }

  var h = document.querySelector('.hamb'), m = document.querySelector('.menu');
  if (h) h.addEventListener('click', function () { var a = m.classList.toggle('abierto'); h.setAttribute('aria-expanded', a); });
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('visto'); io.unobserve(e.target); } }); }, { rootMargin: '0px 0px -8% 0px' });
    document.querySelectorAll('.reveal').forEach(function (el) { io.observe(el); });
  } else document.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('visto'); });
})();
