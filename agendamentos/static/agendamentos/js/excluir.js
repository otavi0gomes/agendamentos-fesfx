// Exclusão de reserva: exclui na hora, e o aviso no rodapé traz "Desfazer" por alguns minutos.
// Na série, abre a janela para perguntar se as reservas seguintes vão junto.
// Sem JavaScript, o botão cai na página de confirmação.
(function () {
   'use strict';
   var modal = document.getElementById('modal-excluir');
   var form = document.getElementById('form-excluir');
   if (!modal || !form) return;

   document.addEventListener('click', function (evento) {
      var botao = evento.target.closest('[data-excluir]');
      if (!botao) return;
      // Clicou dentro da janela de edição: ela fecha antes (a exclusão tem a janela dela, na série)
      var janela = botao.closest('.modal.aberto');
      if (janela && janela !== modal) window.Agenda.fecharModal(janela);
      form.action = botao.dataset.url;
      modal.querySelector('[data-excluir-descricao]').textContent = botao.dataset.descricao;
      var serie = modal.querySelector('[data-excluir-serie]');
      serie.hidden = !botao.dataset.serie;
      serie.querySelector('input').checked = false;
      if (!botao.dataset.serie) {
         // Uma reserva só: sem janela de confirmação (dá para desfazer pelo aviso)
         botao.classList.add('carregando');
         form.requestSubmit ? form.requestSubmit() : form.submit();
         return;
      }
      window.Agenda.abrirModal(modal);
   });
})();
