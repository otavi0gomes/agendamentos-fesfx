// Disponibilidade: trocar a data ou o ambiente já atualiza a grade, e clicar em
// "Livre" abre a janela de nova reserva aqui mesmo, já preenchida.
(function () {
   'use strict';
   document.querySelectorAll('[data-enviar-ao-mudar]').forEach(function (campo) {
      campo.addEventListener('change', function () {
         if (campo.form) campo.form.submit();
      });
   });

   var modal = document.getElementById('modal-novo');
   var form = modal && modal.querySelector('form[data-form-agendamento]');
   if (!form || !window.Agenda) return;

   function preencher(nome, valor) {
      var campo = form.querySelector('[name=' + nome + ']');
      if (campo) campo.value = valor;
      return campo;
   }

   document.addEventListener('click', function (evento) {
      var link = evento.target.closest('[data-reservar]');
      if (!link) return;
      // Sem a janela (ou com Ctrl/clique do meio para nova aba), o link leva para a Agenda como antes
      if (evento.ctrlKey || evento.metaKey || evento.shiftKey || evento.button !== 0) return;
      evento.preventDefault();
      form.reset();
      preencher('horario', link.dataset.horario);
      preencher('ambiente', link.dataset.ambiente);
      var data = preencher('data', link.dataset.data);
      // A mudança de data/ambiente busca os horários ocupados e redesenha a lista,
      // mantendo o horário clicado
      if (data) data.dispatchEvent(new Event('change'));
      window.Agenda.abrirModal(modal);
   });
})();
