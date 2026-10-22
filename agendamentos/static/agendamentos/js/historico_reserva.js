// Clicar no número de uma reserva (#245) abre a janela com o resumo e o histórico dela.
// Se algo falhar (ou com Ctrl+clique), o link abre a página "Reserva #245".
(function () {
   'use strict';
   var modal = document.getElementById('modal-historico-reserva');
   var caixa = modal && modal.querySelector('[data-conteudo-historico]');
   if (!caixa || !window.Agenda) return;

   document.addEventListener('click', function (evento) {
      var link = evento.target.closest('a[data-historico-reserva]');
      if (!link || evento.ctrlKey || evento.metaKey || evento.shiftKey) return;
      evento.preventDefault();
      evento.stopPropagation();
      var endereco = new URL(link.href, window.location.href);
      endereco.searchParams.set('parcial', '1');
      fetch(endereco, { credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
         .then(function (r) {
            if (r.headers.get('X-Janela-Historico') !== '1') throw new Error('sem janela');
            return r.text();
         })
         .then(function (html) {
            caixa.innerHTML = html;
            window.Agenda.abrirModal(modal);
         })
         .catch(function () { window.location.href = link.href; });
   });
   modal.addEventListener('modal-fechado', function () { caixa.innerHTML = ''; });
})();
