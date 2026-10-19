// Formulário de agendamento: mostra só os horários do turno escolhido e
// desabilita os que já estão reservados no ambiente e data selecionados.
(function () {
   'use strict';

   function iniciar(form) {
      var turno = form.querySelector('[name=turno]');
      var horario = form.querySelector('[name=horario]');
      var data = form.querySelector('[name=data]');
      var ambiente = form.querySelector('[name=ambiente]');
      var dadosHorarios = document.getElementById(form.dataset.horarios);
      if (!turno || !horario || !dadosHorarios) return;

      var horariosPorTurno = JSON.parse(dadosHorarios.textContent);
      var urlOcupados = form.dataset.urlOcupados;
      var ignorar = form.dataset.ignorar || '';
      var ocupados = [];
      var pedidoAtual = 0;

      function desenharHorarios() {
         var selecionado = horario.value;
         var lista = horariosPorTurno[turno.value] || [];
         horario.innerHTML = '';
         lista.forEach(function (item) {
            var opcao = document.createElement('option');
            opcao.value = item.id;
            var ocupado = ocupados.indexOf(item.id) !== -1;
            opcao.textContent = item.rotulo + (ocupado ? ' (reservado)' : '');
            opcao.disabled = ocupado;
            horario.appendChild(opcao);
         });
         var manter = Array.prototype.find.call(horario.options, function (o) {
            return o.value === selecionado && !o.disabled;
         });
         var primeiroLivre = Array.prototype.find.call(horario.options, function (o) { return !o.disabled; });
         horario.value = manter ? selecionado : (primeiroLivre ? primeiroLivre.value : '');
      }

      function buscarOcupados() {
         if (!urlOcupados || !data || !ambiente || !data.value || !ambiente.value) {
            ocupados = [];
            desenharHorarios();
            return;
         }
         var pedido = ++pedidoAtual;
         var params = new URLSearchParams({ data: data.value, ambiente: ambiente.value, ignorar: ignorar });
         fetch(urlOcupados + '?' + params.toString(), { headers: { 'Accept': 'application/json' } })
            .then(function (resposta) { return resposta.ok ? resposta.json() : { ocupados: [] }; })
            .then(function (dados) {
               if (pedido !== pedidoAtual) return; // chegou uma resposta mais nova
               ocupados = dados.ocupados || [];
               desenharHorarios();
            })
            .catch(function () { ocupados = []; desenharHorarios(); });
      }

      turno.addEventListener('change', desenharHorarios);
      if (data) data.addEventListener('change', buscarOcupados);
      if (ambiente) ambiente.addEventListener('change', buscarOcupados);

      // Campos de repetição só aparecem quando há recorrência
      var recorrencia = form.querySelector('[name=recorrencia]');
      var blocoRepeticao = form.querySelector('[data-repeticao]');
      var pularFimDeSemana = form.querySelector('[data-pular-fim-de-semana]');
      function atualizarRecorrencia() {
         if (!recorrencia || !blocoRepeticao) return;
         blocoRepeticao.hidden = recorrencia.value === 'NENHUMA';
         if (pularFimDeSemana) pularFimDeSemana.hidden = recorrencia.value !== 'DIARIA';
      }
      if (recorrencia) recorrencia.addEventListener('change', atualizarRecorrencia);
      atualizarRecorrencia();

      desenharHorarios();
      buscarOcupados();
   }

   document.querySelectorAll('form[data-form-agendamento]').forEach(iniciar);
})();
