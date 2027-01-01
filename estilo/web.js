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

  // Carga diferida: Instagram (iframes con data-src) al acercarse a la pantalla
  var dif = document.querySelectorAll('iframe[data-src]');
  function abre(f) { if (!f.src) f.src = f.getAttribute('data-src'); }
  if ('IntersectionObserver' in window) {
    var od = new IntersectionObserver(function (es) { es.forEach(function (x) { if (x.isIntersecting) { abre(x.target); od.unobserve(x.target); } }); }, { rootMargin: '400px' });
    dif.forEach(function (f) { od.observe(f); });
  } else dif.forEach(abre);
  // Mapa de sedes: MapLibre + estilo oscuro vectorial de CARTO (sin clave, como TikiTaka) con tinte naranja (presi, 19/12/2026).
  var mapas = document.querySelectorAll('[data-mapa]');
  function cargaML(cb) {
    if (window.maplibregl) return cb();
    if (window._mlCola) return window._mlCola.push(cb);
    window._mlCola = [cb];
    var css = document.createElement('link'); css.rel = 'stylesheet'; css.href = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css';
    css.integrity = 'sha384-MinO0mNliZ3vwppuPOUnGa+iq619pfMhLVUXfC4LHwSCvF9H+6P/KO4Q7qBOYV5V'; css.crossOrigin = 'anonymous';
    document.head.appendChild(css);
    var js = document.createElement('script'); js.src = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js';
    js.integrity = 'sha384-SYKAG6cglRMN0RVvhNeBY0r3FYKNOJtznwA0v7B5Vp9tr31xAHsZC0DqkQ/pZDmj'; js.crossOrigin = 'anonymous';
    js.onload = function () { window._mlCola.forEach(function (f) { f(); }); };
    document.head.appendChild(js);
  }
  function montaMapa(el) {
    var ss = JSON.parse(el.getAttribute('data-mapa')), caja = el.closest('.mapa-caja');
    var foco = ss.filter(function (s) { return s.f; })[0] || (ss.length === 1 ? ss[0] : null);
    var m = new maplibregl.Map({ container: el, style: 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json',
      center: foco ? [foco.ln, foco.la] : [ss[0].ln, ss[0].la], zoom: foco ? 13 : 11, cooperativeGestures: true, attributionControl: false });
    // Presi, 20/12/2026: el «x»/«i» del crédito se veía raro: crédito fijo, pequeño y discreto (OpenStreetMap y CARTO lo exigen).
    var cr = document.createElement('div'); cr.className = 'mapa-credito';
    cr.innerHTML = '© <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a> · © <a href="https://carto.com/attributions" rel="noopener">CARTO</a>';
    el.appendChild(cr);
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-left');
    m.addControl(new maplibregl.FullscreenControl({ container: el }), 'top-right');
    ss.forEach(function (s) {
      var d = document.createElement('a'); d.className = 'pin-pava' + (s.id ? ' s-' + s.id : ''); d.href = s.u; d.innerHTML = '<i></i><b></b>'; d.querySelector('b').textContent = s.n;
      new maplibregl.Marker({ element: d, anchor: 'left', offset: [-9, 0] }).setLngLat([s.ln, s.la]).addTo(m);
    });
    if (!foco && ss.length > 1) {
      var bb = new maplibregl.LngLatBounds(); ss.forEach(function (s) { bb.extend([s.ln, s.la]); });
      m.fitBounds(bb, { padding: { top: 70, bottom: 70, left: 60, right: 180 }, maxZoom: 14, duration: 0 });
    }
    caja.querySelectorAll('.mapa-lista button').forEach(function (b) {
      b.addEventListener('click', function () {
        caja.querySelectorAll('.mapa-lista button').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
        var s = ss[+b.getAttribute('data-i')]; m.flyTo({ center: [s.ln, s.la], zoom: 15, speed: 1.4 });
      });
    });
  }
  if (mapas.length) {
    var om = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
      es.forEach(function (x) { if (x.isIntersecting) { om.unobserve(x.target); cargaML(function () { montaMapa(x.target); }); } });
    }, { rootMargin: '300px' }) : null;
    mapas.forEach(function (el) { if (om) om.observe(el); else cargaML(function () { montaMapa(el); }); });
  }
  // Precios: un split / toda la temporada
  document.querySelectorAll('[data-precios]').forEach(function (c) {
    c.querySelectorAll('[data-periodo]').forEach(function (b) {
      b.addEventListener('click', function () {
        var p = b.getAttribute('data-periodo');
        c.querySelectorAll('[data-periodo]').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
        c.querySelectorAll('[data-p-split]').forEach(function (x) { x.textContent = x.getAttribute('data-p-' + p); });
      });
    });
  });
  // Horario semanal de la sede: filtro por competición
  // Balón de Oro: nominados + 20 en cola; filtro por puesto; buscador con la posición de cualquiera.
  document.querySelectorAll('[data-balon]').forEach(function (c) {
    var f = 'nom', inp = c.querySelector('[data-bo-q]'), vacio = c.querySelector('.bo-vacio'), ol = c.querySelector('.bo-ol');
    var todos = Array.prototype.slice.call(ol.children), ORDEN = ['goalkeeper', 'defender', 'midfielder', 'forward'];
    var NOM = { goalkeeper: 'Porteros', defender: 'Defensas', midfielder: 'Medios', forward: 'Delanteros' };
    function pinta() {
      var q = (inp && inp.value || '').trim().toLowerCase(), ver = [];
      todos.forEach(function (li) { li.hidden = true; li.removeAttribute('data-grupo'); });
      if (q) ver = todos.filter(function (li) { return li.getAttribute('data-q').indexOf(q) >= 0; }).slice(0, 30);
      else if (f === 'nom') ORDEN.forEach(function (p) {
        todos.filter(function (li) { return li.getAttribute('data-nom') === '1' && li.getAttribute('data-pos') === p; })
          .forEach(function (li, i) { if (i === 0) li.setAttribute('data-grupo', NOM[p]); ver.push(li); });
      });
      else ver = todos.filter(function (li) { return li.getAttribute('data-pos') === f; }).slice(0, 10);
      c.classList.toggle('bo-busqueda', !!q);
      ver.forEach(function (li) { li.hidden = false; ol.appendChild(li); });
      if (vacio) vacio.hidden = ver.length > 0;
      c.querySelectorAll('[data-bo]').forEach(function (b) { b.setAttribute('aria-pressed', !q && b.getAttribute('data-bo') === f); });
    }
    c.querySelectorAll('[data-bo]').forEach(function (b) { b.addEventListener('click', function () { f = b.getAttribute('data-bo'); if (inp) inp.value = ''; pinta(); }); });
    if (inp) inp.addEventListener('input', pinta);
    pinta();
  });
  // Filtros de color: franja (data-ft) y sede (data-fs), combinables; pulsar otra vez quita el filtro.
  document.querySelectorAll('.leyenda').forEach(function (ley) {
    var zona = ley.parentElement, ft = '', fs = '';
    function aplica() {
      ley.querySelectorAll('[data-ft]').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-ft') === ft); });
      ley.querySelectorAll('[data-fs]').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-fs') === fs); });
      zona.querySelectorAll('[data-t]').forEach(function (x) {
        var ok = (!ft || x.getAttribute('data-t') === ft) && (!fs || x.getAttribute('data-s') === fs);
        x.classList.toggle('fuera', !ok);
      });
      ley.classList.toggle('activa', !!(ft || fs));
    }
    ley.querySelectorAll('[data-ft]').forEach(function (b) { b.addEventListener('click', function () { var v = b.getAttribute('data-ft'); ft = ft === v ? '' : v; aplica(); }); });
    ley.querySelectorAll('[data-fs]').forEach(function (b) { b.addEventListener('click', function () { var v = b.getAttribute('data-fs'); fs = fs === v ? '' : v; aplica(); }); });
  });
  document.querySelectorAll('[data-horario]').forEach(function (c) {
    c.querySelectorAll('[data-f]').forEach(function (b) {
      b.addEventListener('click', function () {
        var f = b.getAttribute('data-f');
        c.querySelectorAll('[data-f]').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
        c.querySelectorAll('.hs-liga').forEach(function (x) { x.hidden = !!f && x.getAttribute('data-comp') !== f; });
        c.querySelectorAll('.hs-dia').forEach(function (d) { d.classList.toggle('vacio', !d.querySelector('.hs-liga:not([hidden])')); });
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
  // Preguntas frecuentes: el separador de un tema se esconde si no le queda ninguna pregunta a la vista
  function temasVacios() {
    document.querySelectorAll('.faq-tema').forEach(function (t) { t.hidden = !t.querySelector('.faq-it:not([hidden])'); });
  }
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
      temasVacios();
    });
  });
  // Etiquetas de las preguntas frecuentes
  document.querySelectorAll('[data-temas-faq]').forEach(function (c) {
    c.querySelectorAll('[data-tema]').forEach(function (b) {
      b.addEventListener('click', function () {
        var k = b.getAttribute('data-tema'), inp = document.querySelector('[data-buscar=".faq-it"]');
        if (inp) inp.value = '';
        c.querySelectorAll('[data-tema]').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
        document.querySelectorAll('.faq-it').forEach(function (d) { d.hidden = !!k && (' ' + d.getAttribute('data-temas') + ' ').indexOf(' ' + k + ' ') < 0; d.open = false; });
        var nada = document.querySelector('.sin-res'); if (nada) nada.hidden = true;
        temasVacios();
      });
    });
  });
  if (location.hash) { var dh = document.getElementById(location.hash.slice(1)); if (dh && dh.tagName === 'DETAILS') dh.open = true; }

  var h = document.querySelector('.hamb'), m = document.querySelector('.menu');
  // Menú móvil: entra barriendo desde la derecha y empuja la página; al abrirse, «Menú» pasa a ser la X (presi, 29/12/2026)
  if (h && m) {
    var raiz = document.documentElement, resto = document.querySelectorAll('.marca, main, .barra, .pie');
    var menu = function (a, seco) {
      raiz.classList.toggle('menu-mov', !seco);
      raiz.classList.toggle('menu-on', a);
      m.classList.toggle('abierto', a);
      h.setAttribute('aria-expanded', a); h.setAttribute('aria-label', a ? 'Cerrar menú' : 'Menú');
      resto.forEach(function (x) { x.inert = a; });
    };
    h.addEventListener('click', function () { menu(!m.classList.contains('abierto')); });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && m.classList.contains('abierto')) { menu(false); h.focus(); } });
    window.addEventListener('pageshow', function (ev) { if (ev.persisted) menu(false, true); });
    window.matchMedia('(max-width:900px)').addEventListener('change', function () { menu(false, true); });
  }
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('visto'); io.unobserve(e.target); } }); }, { rootMargin: '0px 0px 60px 0px' });
    document.querySelectorAll('.reveal').forEach(function (el) { io.observe(el); });
  } else document.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('visto'); });
})();

// « · »: si no cabe en una línea, frase principal arriba y la continuación debajo, sin punto suelto (presi, 20/12/2026)
(function () {
  function ajusta() {
    document.querySelectorAll('.ey-t, .ey-p:first-child').forEach(function () {});
    var cajas = new Set();
    document.querySelectorAll('.ey-sep').forEach(function (s) { cajas.add(s.parentElement); });
    cajas.forEach(function (c) {
      c.classList.remove('apila');
      var ps = c.querySelectorAll(':scope > .ey-p'); if (!ps.length) return;
      var lh = parseFloat(getComputedStyle(c).lineHeight) || parseFloat(getComputedStyle(c).fontSize) * 1.3;
      var r0 = ps[0].getBoundingClientRect(); if (!r0.width) return;
      var roto = false;
      ps.forEach(function (p) { var r = p.getBoundingClientRect(); if (r.top > r0.top + 2 || r.height > lh * 1.5) roto = true; });
      if (roto) c.classList.add('apila');
    });
  }
  window.addEventListener('load', ajusta);
  window.addEventListener('resize', ajusta);
  document.addEventListener('click', function () { setTimeout(ajusta, 30); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(ajusta);
  ajusta();
})();

// Cabecera de jornada: las cifras cuentan hasta su valor al entrar en pantalla (presi, 20/12/2026)
(function () {
  var ns = document.querySelectorAll('[data-cuenta]');
  if (!ns.length || !('IntersectionObserver' in window) || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches)) return;
  function cuenta(el) {
    var fin = +el.getAttribute('data-cuenta'), t0 = null, d = 1100;
    function paso(t) { if (!t0) t0 = t; var k = Math.min(1, (t - t0) / d); el.textContent = Math.round(fin * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(paso); }
    requestAnimationFrame(paso);
  }
  var io = new IntersectionObserver(function (es) { es.forEach(function (x) { if (x.isIntersecting) { cuenta(x.target); io.unobserve(x.target); } }); });
  ns.forEach(function (n) { n.textContent = '0'; io.observe(n); });
})();
// Comparativa: enseñar todas las mejoras (presi, 20/12/2026)
document.querySelectorAll('[data-vs] .vs-ver').forEach(function (b) {
  b.addEventListener('click', function () {
    var c = b.closest('[data-vs]'), on = c.classList.toggle('abierta');
    b.setAttribute('aria-expanded', on); b.textContent = b.getAttribute(on ? 'data-menos' : 'data-mas');
  });
});
// Horario semanal por nivel (presi, 20/12/2026)
document.querySelectorAll('[data-hw]').forEach(function (c) {
  c.querySelectorAll('[data-fn]').forEach(function (b) {
    b.addEventListener('click', function () {
      var f = b.getAttribute('data-fn'), tot = 0;
      c.querySelectorAll('[data-fn]').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
      c.querySelectorAll('.hw-dia').forEach(function (d) {
        var n = 0;
        d.querySelectorAll('.hw-c').forEach(function (k) { var v = !f || k.getAttribute('data-n') === f; k.hidden = !v; if (v) n++; });
        d.hidden = !n; tot += n;
        d.querySelector('[data-hw-dn]').textContent = n + (n === 1 ? ' liga' : ' ligas');
      });
      var t = c.querySelector('[data-hw-n]'); if (t) t.textContent = tot + (tot === 1 ? ' liga' : ' ligas');
    });
  });
});

/* Gala · carrusel exterior / sala por dentro */
document.querySelectorAll('.lg-car').forEach(function(c){
  var p=c.querySelector('.lg-pista'),b=c.querySelector('.lg-sig');
  function act(){var i=Math.round(p.scrollLeft/p.clientWidth);c.classList.toggle('fin',i>=p.children.length-1)}
  p.addEventListener('scroll',act,{passive:true});
  if(b)b.addEventListener('click',function(){p.scrollBy({left:p.clientWidth,behavior:'smooth'})});
  var a=c.querySelector('.lg-ant'); if(a)a.addEventListener('click',function(){p.scrollBy({left:-p.clientWidth,behavior:'smooth'})});
  /* PC: arrastrar con el ratón dentro del panel */
  var x0=null,s0=0;
  p.addEventListener('pointerdown',function(ev){if(ev.pointerType!=='mouse')return;x0=ev.clientX;s0=p.scrollLeft;p.classList.add('arr');ev.preventDefault()});
  window.addEventListener('pointermove',function(ev){if(x0===null)return;p.scrollLeft=s0-(ev.clientX-x0)});
  window.addEventListener('pointerup',function(ev){if(x0===null)return;var d=ev.clientX-x0;x0=null;p.classList.remove('arr');var i=Math.round(s0/p.clientWidth)+(d<-40?1:d>40?-1:0);p.scrollTo({left:Math.max(0,i)*p.clientWidth,behavior:'smooth'})});
});

/* Textos con fecha: «vuelve el 10 de enero» pasa solo a «cada domingo en directo» aunque ese día no se publique la web */
document.querySelectorAll('[data-desde]').forEach(function(x){var t=x.querySelectorAll('.ey-p');if(t.length&&new Date()>=new Date(x.dataset.desde+'T00:00'))t[t.length-1].textContent=x.dataset.luego});

/* Zonas que se deslizan de lado: pastilla en la base que acompaña al dedo, como la landing de Klasifica (presi, 29/12/2026) */
document.querySelectorAll('.ev-cols, .igs, .zns, .lg-pista, .mv-fila').forEach(function (z) {
  var hs = Array.from(z.children), caja = document.createElement('div'), pos = [], pend = false;
  if (hs.length < 2) return;
  // al asomar la fila se enseñan y cargan todas sus fichas: así ninguna entra apagada a mitad del gesto
  if (window.IntersectionObserver) new IntersectionObserver(function (es, o) {
    if (!es.some(function (x) { return x.isIntersecting; })) return;
    o.disconnect(); hs.forEach(function (h) { h.classList.add('visto'); h.querySelectorAll('img[loading=lazy]').forEach(function (i) { i.loading = 'eager'; }); });
  }, { rootMargin: '200px 0px' }).observe(z);
  caja.className = 'dz-pts';
  var pts = hs.map(function (h, k) {
    var b = document.createElement('button'), t = h.querySelector('h3, h4, figcaption');
    b.type = 'button'; b.setAttribute('aria-label', 'Ir a ' + (t ? t.textContent.trim() : (k + 1) + ' de ' + hs.length));
    b.appendChild(document.createElement('i'));
    b.addEventListener('click', function () {
      z.scrollTo({ left: pos[k], behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' });
    });
    caja.appendChild(b); return b;
  });
  // etiqueta «Desliza»: se va en cuanto se mueve una vez (presi, 31/12/2026: «etiqueta de deslizamiento sutil en las fichas de móvil»)
  var et = null;
  if (!z.classList.contains('lg-pista')) {
    et = document.createElement('span'); et.className = 'dz-et'; et.textContent = 'Desliza'; et.setAttribute('aria-hidden', 'true'); caja.appendChild(et);
  }
  z.after(caja);
  function pinta() {
    pend = false;
    var x = z.scrollLeft, u = 0, n = hs.length - 1;
    if (et && x > 24) et.classList.add('fuera');
    while (u < n - 1 && x >= pos[u + 1]) u++;
    var tramo = pos[u + 1] - pos[u], v = u + (tramo > 0 ? Math.min(1, Math.max(0, (x - pos[u]) / tramo)) : 0);
    pts.forEach(function (b, k) {
      b.firstChild.style.setProperty('--p', Math.max(0, 1 - Math.abs(v - k)).toFixed(3));
      if (Math.round(v) === k) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current');
    });
  }
  function mide() {
    var max = z.scrollWidth - z.clientWidth;
    caja.hidden = max < 5;
    pos = hs.map(function (h) { return Math.min(max, h.offsetLeft - hs[0].offsetLeft); });
    pinta();
  }
  z.addEventListener('scroll', function () { if (!pend) { pend = true; requestAnimationFrame(pinta); } }, { passive: true });
  if (window.ResizeObserver) new ResizeObserver(mide).observe(z); else window.addEventListener('resize', mide);
  mide();
});

/* Formulario «¿Quieres saber más?» (presi, 01/01/2027): enseña solo lo que toca según cómo quiere que le contestemos. */
(function () {
  var f = document.querySelector('[data-info]'); if (!f) return;
  var hecho = document.querySelector('[data-info-hecho]'), err = f.querySelector('.fo-error'), btn = f.querySelector('[type=submit]');
  function v(n) { var x = f.querySelector('[name=' + n + ']:checked'); return x ? x.value : ''; }
  function pinta() {
    ['interes', 'canal'].forEach(function (k) {
      f.querySelectorAll('[data-si-' + k + ']').forEach(function (c) { c.hidden = c.getAttribute('data-si-' + k).split(' ').indexOf(v(k)) < 0; });
    });
    f.querySelector('[data-tel]').textContent = v('canal') === 'whatsapp' ? 'Tu WhatsApp' : 'Tu teléfono';
    f.querySelector('[data-opcional]').hidden = v('canal') === 'correo';
    f.querySelector('[data-si-tienes]').hidden = v('interes') === 'equipo';
  }
  function falla(t, el) { err.textContent = t; err.hidden = false; if (el) { if (el.type !== 'radio') el.setAttribute('aria-invalid', 'true'); el.focus(); } return false; }
  function revisa() {
    err.hidden = true; f.querySelectorAll('[aria-invalid]').forEach(function (x) { x.removeAttribute('aria-invalid'); });
    var el = f.elements, tel = el.telefono.value.replace(/\D/g, ''), c = v('canal'), mail = el.correo.value.trim();
    if (!v('interes')) return falla('Elige qué te interesa.', el.interes[0]);
    if (!el.nombre.value.trim()) return falla('Nos falta tu nombre.', el.nombre);
    var nj = el.jugadores.value.trim(), eq = v('interes') === 'equipo', se = v('interes') === 'septiembre';
    if (eq && !el.equipo.value.trim()) return falla('Nos falta el nombre del equipo. Vale uno provisional.', el.equipo);
    if ((eq || se && nj) && !(/^\d{1,2}$/.test(nj) && +nj > 0)) return falla('Dinos cuántos jugadores sois, en número.', el.jugadores);
    if (v('interes') === 'otra' && !el.mensaje.value.trim()) return falla('Cuéntanos qué quieres saber.', el.mensaje);
    if (!c) return falla('Elige cómo prefieres que te contestemos.', el.canal[0]);
    if (tel.length < 9 || tel.length > 15) return falla('Revisa el teléfono.', el.telefono);
    if (c === 'correo' && !mail || mail && !/^[^\s@,;<>"]+@[^\s@,;<>"]+\.[a-zA-Z]{2,}$/.test(mail)) return falla('Revisa el correo.', el.correo);
    if (!el.privacidad.checked) return falla('Falta aceptar la política de privacidad.', el.privacidad);
    return true;
  }
  f.addEventListener('change', pinta); pinta();
  f.addEventListener('input', function (ev) { if (ev.target.hasAttribute('aria-invalid')) { ev.target.removeAttribute('aria-invalid'); err.hidden = true; } });
  f.addEventListener('submit', function (ev) {
    ev.preventDefault(); if (btn.disabled || !revisa()) return;
    var c = v('canal'), d = new URLSearchParams(new FormData(f));
    if (v('interes') !== 'equipo' && v('interes') !== 'septiembre') { d.delete('equipo'); d.delete('jugadores'); } if (c !== 'llamada') d.delete('franja'); if (v('interes') !== 'otra') d.delete('mensaje');
    btn.disabled = true; btn.textContent = 'Enviando…';
    fetch(f.action, { method: 'POST', body: d }).then(function (r) { return r.json(); }).then(function (r) {
      if (!r.ok) throw 0;
      hecho.querySelector('[data-hecho-txt]').textContent = (r.correo ? 'Te acabamos de mandar la información al correo. Si no la ves, mira en spam. ' : '')
        + (c === 'whatsapp' ? 'Te escribimos pronto por WhatsApp.' : c === 'llamada' ? 'Te llamamos pronto.' : r.correo ? '' : 'Te contestamos pronto por correo.');
      f.hidden = true; hecho.hidden = false; hecho.focus({ preventScroll: true }); hecho.scrollIntoView({ block: 'center' });
    }).catch(function () {
      btn.disabled = false; btn.textContent = 'Quiero saber más'; falla('No se ha podido enviar. Prueba otra vez o escríbenos por WhatsApp.');
    });
  });
})();
