// Carrossel do Início (Tecnologia Educacional e administrador): "Precisa de atenção" e as aulas acontecendo agora.
// Desliza com o dedo (scroll-snap do CSS); as bolinhas (e ← → no teclado) trocam o slide. Troca sozinho a cada 8 segundos,
// parando enquanto o mouse, o dedo ou o foco do teclado estão nele; quem pede menos movimento no sistema não tem troca sozinha.
(function () {
   'use strict';
   var INTERVALO = 8000;
   var menosMovimento = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

   document.querySelectorAll('[data-carrossel]').forEach(function (carrossel) {
      var trilho = carrossel.querySelector('[data-carrossel-trilho]');
      var slides = trilho ? trilho.children : [];
      if (slides.length < 2) return;
      var pontos = carrossel.querySelectorAll('[data-carrossel-ir]');
      var parado = false;
      var relogio = null;

      function atual() {
         return Math.round(trilho.scrollLeft / Math.max(trilho.clientWidth, 1));
      }

      function marcar() {
         var i = atual();
         pontos.forEach(function (ponto, n) {
            if (n === i) ponto.setAttribute('aria-current', 'true');
            else ponto.removeAttribute('aria-current');
         });
      }

      function ir(i) {
         var total = slides.length;
         var destino = ((i % total) + total) % total;
         trilho.scrollTo({ left: slides[destino].offsetLeft - slides[0].offsetLeft });
      }

      function agendar() {
         if (menosMovimento) return;
         clearInterval(relogio);
         relogio = setInterval(function () {
            if (!parado && !document.hidden) ir(atual() + 1);
         }, INTERVALO);
      }

      var esperaMarcar = null;
      trilho.addEventListener('scroll', function () {
         clearTimeout(esperaMarcar);
         esperaMarcar = setTimeout(marcar, 60);
      }, { passive: true });

      // Setas (se houver; no Início saíram em 08/12/2026) e, no teclado, ← e → com o foco numa bolinha
      var anterior = carrossel.querySelector('[data-carrossel-anterior]');
      var proximo = carrossel.querySelector('[data-carrossel-proximo]');
      if (anterior) anterior.addEventListener('click', function () { ir(atual() - 1); agendar(); });
      if (proximo) proximo.addEventListener('click', function () { ir(atual() + 1); agendar(); });
      carrossel.addEventListener('keydown', function (evento) {
         if (!evento.target.matches('[data-carrossel-ir]')) return;
         if (evento.key === 'ArrowLeft' || evento.key === 'ArrowRight') {
            evento.preventDefault();
            var destino = (atual() + (evento.key === 'ArrowRight' ? 1 : -1) + slides.length) % slides.length;
            ir(destino);
            pontos[destino].focus();
            agendar();
         }
      });
      pontos.forEach(function (ponto) {
         ponto.addEventListener('click', function () { ir(Number(ponto.getAttribute('data-carrossel-ir'))); agendar(); });
      });

      // Para enquanto a pessoa está olhando ou mexendo nele
      carrossel.addEventListener('mouseenter', function () { parado = true; });
      carrossel.addEventListener('mouseleave', function () { parado = false; });
      carrossel.addEventListener('focusin', function () { parado = true; });
      carrossel.addEventListener('focusout', function () { parado = false; });
      carrossel.addEventListener('touchstart', function () { parado = true; agendar(); }, { passive: true });
      carrossel.addEventListener('touchend', function () { parado = false; }, { passive: true });

      marcar();
      agendar();
   });
})();
