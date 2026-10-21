// Disponibilidade: trocar a data ou o ambiente já atualiza a grade; clicar em
// "Livre" abre a janela de nova reserva aqui mesmo, já preenchida; no modo
// "Selecionar vários horários", os cliques marcam horários de um mesmo ambiente
// e a reserva sai com todos eles de uma vez.
(function () {
   'use strict';
   document.querySelectorAll('[data-enviar-ao-mudar]').forEach(function (campo) {
      campo.addEventListener('change', function () {
         if (campo.form) campo.form.submit();
      });
   });

   // No celular, a grade com todos os ambientes não cabe: sem um ambiente escolhido,
   // abre direto no que a pessoa mais usa ("Todos os ambientes" continua disponível)
   var navegacao = document.querySelector('[data-ambiente-preferido]');
   var endereco = new URL(window.location.href);
   if (navegacao && !endereco.searchParams.has('ambiente') && window.matchMedia &&
         matchMedia('(max-width: 640px)').matches) {
      endereco.searchParams.set('ambiente', navegacao.dataset.ambientePreferido);
      window.location.replace(endereco);
      return;
   }

   var modal = document.getElementById('modal-novo');
   var form = modal && modal.querySelector('form[data-form-agendamento]');
   if (!form || !window.Agenda) return;

   var botaoModo = document.querySelector('[data-modo-selecao]');
   var dica = document.querySelector('[data-dica-selecao]');
   var barra = document.querySelector('[data-barra-selecao]');
   var resumo = document.querySelector('[data-resumo-selecao]');
   var selecionados = [];  // links "Livre" marcados, todos do mesmo ambiente
   var modoSelecao = false;

   function preencher(nome, valor) {
      var campo = form.querySelector('[name=' + nome + ']');
      if (campo) campo.value = valor;
      return campo;
   }

   function abrirReserva(data, ambiente, horarios) {
      form.reset();
      preencher('ambiente', ambiente);
      var campoData = preencher('data', data);
      form.dispatchEvent(new CustomEvent('preencher-horarios', { detail: { horarios: horarios } }));
      if (!form.querySelector('[data-horarios-extras]')) preencher('horario', horarios[0]);
      // A mudança de data/ambiente busca os horários ocupados e redesenha a lista,
      // mantendo os horários escolhidos
      if (campoData) campoData.dispatchEvent(new Event('change'));
      window.Agenda.abrirModal(modal);
   }

   function atualizarBarra() {
      if (!barra) return;
      barra.hidden = !selecionados.length;
      if (selecionados.length) {
         var horarios = selecionados.map(function (l) { return l.dataset.rotuloHorario; }).join(', ');
         resumo.textContent = selecionados.length + ' horário(s) em ' + selecionados[0].dataset.nomeAmbiente + ': ' + horarios;
      }
   }

   function limparSelecao() {
      selecionados.forEach(function (l) {
         l.classList.remove('celula-selecionada');
         if (modoSelecao) l.setAttribute('aria-pressed', 'false');
      });
      selecionados = [];
      atualizarBarra();
   }

   function alternar(link) {
      // Outro ambiente: recomeça a seleção nele
      if (selecionados.length && selecionados[0].dataset.ambiente !== link.dataset.ambiente) limparSelecao();
      var i = selecionados.indexOf(link);
      if (i === -1) {
         selecionados.push(link);
         link.classList.add('celula-selecionada');
         link.setAttribute('aria-pressed', 'true');
      } else {
         selecionados.splice(i, 1);
         link.classList.remove('celula-selecionada');
         link.setAttribute('aria-pressed', 'false');
      }
      // Em ordem de horário, como na grade
      var todos = Array.prototype.slice.call(document.querySelectorAll('[data-reservar]'));
      selecionados.sort(function (a, b) { return todos.indexOf(a) - todos.indexOf(b); });
      atualizarBarra();
   }

   if (botaoModo) {
      botaoModo.addEventListener('click', function () {
         modoSelecao = !modoSelecao;
         botaoModo.setAttribute('aria-pressed', String(modoSelecao));
         botaoModo.textContent = modoSelecao ? 'Cancelar seleção' : 'Selecionar vários horários';
         if (dica) dica.hidden = !modoSelecao;
         document.querySelectorAll('[data-reservar]').forEach(function (l) {
            if (modoSelecao) { l.setAttribute('role', 'button'); l.setAttribute('aria-pressed', 'false'); }
            else { l.removeAttribute('role'); l.removeAttribute('aria-pressed'); }
         });
         if (!modoSelecao) limparSelecao();
      });
   }
   document.querySelector('[data-limpar-selecao]')?.addEventListener('click', limparSelecao);
   document.querySelector('[data-concluir-selecao]')?.addEventListener('click', function () {
      if (!selecionados.length) return;
      abrirReserva(selecionados[0].dataset.data, selecionados[0].dataset.ambiente,
                   selecionados.map(function (l) { return l.dataset.horario; }));
   });

   // Veio da Agenda pública (?horario=...): abre a reserva desse horário, se ainda estiver livre
   var horarioPedido = endereco.searchParams.get('horario');
   if (horarioPedido) {
      var pedido = document.querySelector('[data-reservar][data-horario="' + horarioPedido + '"]' +
         (endereco.searchParams.get('ambiente') ? '[data-ambiente="' + endereco.searchParams.get('ambiente') + '"]' : ''));
      endereco.searchParams.delete('horario');
      history.replaceState(null, '', endereco);
      if (pedido) abrirReserva(pedido.dataset.data, pedido.dataset.ambiente, [pedido.dataset.horario]);
   }

   document.addEventListener('click', function (evento) {
      var link = evento.target.closest('[data-reservar]');
      if (!link) return;
      // Ctrl/clique do meio abre a Agenda em nova aba, como um link normal
      if (evento.ctrlKey || evento.metaKey || evento.shiftKey || evento.button !== 0) return;
      evento.preventDefault();
      if (modoSelecao) { alternar(link); return; }
      abrirReserva(link.dataset.data, link.dataset.ambiente, [link.dataset.horario]);
   });
})();
