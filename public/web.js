// La Liga Pava · interacciones mínimas. Sin JS la web se lee entera: las pestañas muestran todos los paneles.
(function () {
  document.querySelectorAll('[data-tabs]').forEach(function (g) {
    var bs = g.querySelectorAll('[role=tab]');
    function abre(id) {
      bs.forEach(function (b) {
        var on = b.getAttribute('aria-controls') === id;
        b.setAttribute('aria-selected', on);
        document.getElementById(b.getAttribute('aria-controls')).hidden = !on;
      });
    }
    bs.forEach(function (b) { b.addEventListener('click', function () { abre(b.getAttribute('aria-controls')); }); });
    abre(bs[0].getAttribute('aria-controls'));
  });
  // Precio por split / temporada completa (sin JS se ve por split; la temporada también está en el HTML)
  document.querySelectorAll('[data-modo]').forEach(function (g) {
    g.querySelectorAll('[data-ver]').forEach(function (b) {
      b.addEventListener('click', function () {
        var t = b.getAttribute('data-ver') === 'temp';
        g.querySelectorAll('[data-ver]').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
        document.querySelectorAll('[data-split]').forEach(function (x) { x.hidden = t; });
        document.querySelectorAll('[data-temp]').forEach(function (x) { x.hidden = !t; });
      });
    });
  });
  var h = document.querySelector('.hamb'), m = document.querySelector('.menu');
  if (h) h.addEventListener('click', function () { var a = m.classList.toggle('abierto'); h.setAttribute('aria-expanded', a); });
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('visto'); io.unobserve(e.target); } }); }, { rootMargin: '0px 0px -8% 0px' });
    document.querySelectorAll('.reveal').forEach(function (el) { io.observe(el); });
  } else document.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('visto'); });
})();
