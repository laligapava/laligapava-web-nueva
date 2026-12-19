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

  // Carga diferida: Google Maps, Instagram (iframes con data-src) al acercarse a la pantalla
  var dif = document.querySelectorAll('iframe[data-src]');
  function abre(f) { if (!f.src) f.src = f.getAttribute('data-src'); }
  if ('IntersectionObserver' in window) {
    var od = new IntersectionObserver(function (es) { es.forEach(function (x) { if (x.isIntersecting) { abre(x.target); od.unobserve(x.target); } }); }, { rootMargin: '400px' });
    dif.forEach(function (f) { od.observe(f); });
  } else dif.forEach(abre);
  document.querySelectorAll('.mapa-caja').forEach(function (c) {
    var f = c.querySelector('iframe');
    c.querySelectorAll('.mapa-lista button').forEach(function (b) {
      b.addEventListener('click', function () {
        c.querySelectorAll('.mapa-lista button').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
        f.src = b.getAttribute('data-src');
      });
    });
  });
  // YouTube: miniatura hasta que se pulsa (sin cookies, youtube-nocookie)
  document.querySelectorAll('[data-yt]').forEach(function (b) {
    b.addEventListener('click', function () {
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + b.getAttribute('data-yt') + '?autoplay=1&rel=0';
      f.title = b.getAttribute('aria-label'); f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen'; f.allowFullscreen = true;
      var cont = document.createElement('div'); cont.className = 'yt yt-on'; cont.appendChild(f); b.replaceWith(cont);
    });
  });
  // Buscador de la normativa
  document.querySelectorAll('[data-buscar]').forEach(function (inp) {
    var items = document.querySelectorAll(inp.getAttribute('data-buscar')), nada = document.querySelector('.sin-res');
    var norm = function (t) { return t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); };
    inp.addEventListener('input', function () {
      var q = norm(inp.value.trim()), n = 0;
      items.forEach(function (d) {
        var ok = !q || norm(d.textContent).indexOf(q) > -1;
        d.hidden = !ok; if (ok) n++;
        if (q && ok) d.open = true; else if (!q) d.open = false;
      });
      if (nada) nada.hidden = n > 0;
    });
  });
  if (location.hash) { var dh = document.getElementById(location.hash.slice(1)); if (dh && dh.tagName === 'DETAILS') dh.open = true; }

  var h = document.querySelector('.hamb'), m = document.querySelector('.menu');
  if (h) h.addEventListener('click', function () { var a = m.classList.toggle('abierto'); h.setAttribute('aria-expanded', a); });
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('visto'); io.unobserve(e.target); } }); }, { rootMargin: '0px 0px -8% 0px' });
    document.querySelectorAll('.reveal').forEach(function (el) { io.observe(el); });
  } else document.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('visto'); });
})();
