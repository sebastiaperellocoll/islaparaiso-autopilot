// 1) Reduce el texto si no cabe.  2) Da al dibujo el sitio que sobra (o lo quita si sobra poco).
(function () {
  const $ = s => document.querySelector(s);

  // Escala a la vez los [data-fit] de `raiz` hasta que `cabe()` sea verdad.
  function encoger(raiz, cabe) {
    const els = Array.from(raiz.querySelectorAll('[data-fit]'));
    if (cabe()) return true;
    const base = els.map(e => parseFloat(getComputedStyle(e).fontSize));
    const pon = k => els.forEach((e, i) => { e.style.fontSize = (base[i] * k) + 'px'; });
    let lo = 0.5, hi = 1, ok = lo;
    for (let i = 0; i < 16; i++) {
      const m = (lo + hi) / 2;
      pon(m);
      if (cabe()) { ok = m; lo = m; } else { hi = m; }
    }
    pon(ok);
    return cabe();
  }
  const ancho = raiz => Array.from(raiz.querySelectorAll('[data-fit]')).every(e => e.scrollWidth <= e.clientWidth + 1);

  function ajustar() {
    const main = $('.main'), texto = $('.texto'), caja = $('.caja-dibujo'), real = $('.realidad');
    let ok = true;
    const min = caja ? parseFloat(caja.dataset.min) : 0, max = caja ? parseFloat(caja.dataset.max) : 0;
    const aire = 34;
    // El texto debe dejar al dibujo su alto mínimo
    ok = encoger(main, () => texto.offsetHeight <= main.clientHeight - (min ? min + aire : 0) + 1 && ancho(main)) && ok;
    if (real) {
      const d = real.querySelector('.dentro');
      ok = encoger(real, () => d.offsetHeight + 46 <= real.clientHeight && ancho(real)) && ok;
    }
    if (caja) {
      const svg = caja.querySelector('svg'), hueco = main.clientHeight - texto.offsetHeight - aire;
      const tope = caja.clientWidth * 420 / 900;
      const h = Math.min(hueco, max, tope);
      if (h < 130 && !min) {
        caja.remove();
        document.body.classList.add('sin-dibujo');
      } else {
        svg.style.setProperty('--alto', h + 'px');
        // Trazo algo más fino cuando el dibujo es pequeño, pero nunca hilo
        const k = h / 420, grosor = Math.max(4.2, 6 * Math.min(1, .55 + .45 * k)) / k;
        svg.querySelectorAll('.l').forEach(e => { if (!e.getAttribute('stroke-width')) e.style.strokeWidth = grosor; });
        if (real) caja.style.bottom = (document.documentElement.clientHeight - real.getBoundingClientRect().top) + 'px';
      }
    }
    return ok;
  }

  // Con vídeo de fondo, el oscurecido empieza justo encima del texto (sea alto o bajo)
  function velo() {
    if (!document.body.classList.contains('bg-video')) return;
    const p = $('.texto').firstElementChild, h = document.documentElement.clientHeight;
    const t = Math.max(30, Math.min(64, p.getBoundingClientRect().top / h * 100));
    document.body.style.setProperty('--texto', t.toFixed(1) + '%');
  }

  function listo() {
    let ok = true;
    try { ok = ajustar(); velo(); } catch (e) { ok = false; console.error(e); }
    document.body.setAttribute('data-overflow', ok ? '0' : '1');
    document.body.setAttribute('data-ready', '1');
  }
  document.fonts.ready.then(() => requestAnimationFrame(listo));
})();
