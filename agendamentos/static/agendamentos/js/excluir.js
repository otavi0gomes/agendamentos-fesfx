// Exclusão de reserva. Reserva simples sai na hora (a mensagem traz "Desfazer");
// reserva de uma série abre a janela para escolher se leva as outras junto.
// Sem JavaScript, o botão cai na página de confirmação.
(function () {
   'use strict';
   var modal = document.getElementById('modal-excluir');
   var form = document.getElementById('form-excluir');
   if (!modal || !form) return;

   document.addEventListener('click', function (evento) {
      var botao = evento.target.closest('[data-excluir]');
      if (!botao) return;
      form.action = botao.dataset.url;
      var serie = modal.querySelector('[data-excluir-serie]');
      serie.querySelector('input').checked = false;
      if (!botao.dataset.serie) {
         serie.hidden = true;
         form.submit();
         return;
      }
      modal.querySelector('[data-excluir-descricao]').textContent = botao.dataset.descricao;
      serie.hidden = false;
      window.Agenda.abrirModal(modal);
   });
})();
