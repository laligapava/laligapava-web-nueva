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

  var h = document.querySelector('.hamb'), m = document.querySelector('.menu');
  if (h) h.addEventListener('click', function () { var a = m.classList.toggle('abierto'); h.setAttribute('aria-expanded', a); });
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('visto'); io.unobserve(e.target); } }); }, { rootMargin: '0px 0px -8% 0px' });
    document.querySelectorAll('.reveal').forEach(function (el) { io.observe(el); });
  } else document.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('visto'); });
})();
