// Exclusão de reserva: sempre abre a janela de confirmação com os dados da reserva.
// Na série, a janela também pergunta se as reservas seguintes vão junto.
// Depois de excluir, a mensagem ainda traz "Desfazer" por alguns minutos.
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
      modal.querySelector('[data-excluir-descricao]').textContent = botao.dataset.descricao;
      var serie = modal.querySelector('[data-excluir-serie]');
      serie.hidden = !botao.dataset.serie;
      serie.querySelector('input').checked = false;
      window.Agenda.abrirModal(modal);
   });
})();
