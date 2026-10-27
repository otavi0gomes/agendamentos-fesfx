// Calendário mensal das reservas. Todo o texto vindo do servidor entra via
// textContent, nunca como HTML.
(function () {
   'use strict';

   // A página traz só o mês exibido; os outros meses vêm da API e ficam guardados
   var inicial = JSON.parse(document.getElementById('agendamentos-dados').textContent);
   var MESES = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
      'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];

   var hoje = new Date();
   var ano = Number(inicial.mes.slice(0, 4));
   var mes = Number(inicial.mes.slice(5, 7)) - 1;
   var porMes = {};
   porMes[inicial.mes] = inicial.dias;
   var semAulaPorMes = {};
   semAulaPorMes[inicial.mes] = inicial.sem_aula || {};
   var dados = inicial.dias;
   var semAula = semAulaPorMes[inicial.mes];
   var fechados = inicial.fechados || [];  // dias da semana sem aula (0 = domingo)
   var reservar = inicial.reservar;         // {hoje, ate}: datas em que a pessoa pode reservar (ou null)
   var modalReserva = document.getElementById('modal-novo');
   var formReserva = modalReserva && modalReserva.querySelector('form[data-form-agendamento]');
   var selecionada = null;
   var pedido = 0;

   var tabela = document.getElementById('calendario');
   var corpo = document.getElementById('corpo-calendario');
   var detalhes = document.getElementById('detalhes-dia');

   var chave = Regras.chaveDia;

   function chaveMes() {
      return Regras.chaveMes(ano, mes);
   }

   function carregar() {
      var k = chaveMes();
      // O mês aparece no endereço para recarregar a página no mesmo lugar
      var url = new URL(window.location.href);
      url.searchParams.set('mes', k);
      history.replaceState(null, '', url);
      // ... e trocar entre Meus/Todos continua no mesmo mês
      document.querySelectorAll('.seletor-opcao').forEach(function (a) {
         var destino = new URL(a.href);
         destino.searchParams.set('mes', k);
         a.href = destino;
      });

      if (porMes[k]) { dados = porMes[k]; semAula = semAulaPorMes[k] || {}; desenhar(); return; }

      var meu = ++pedido;
      var api = new URL(tabela.dataset.api, window.location.href);
      api.searchParams.set('mes', k);
      if (tabela.dataset.todos) api.searchParams.set('todos', tabela.dataset.todos);
      dados = {};
      semAula = {};
      desenhar();
      tabela.setAttribute('aria-busy', 'true');
      fetch(api, { headers: { 'Accept': 'application/json' }, credentials: 'same-origin' })
         .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
         .then(function (json) {
            porMes[json.mes] = json.dias;
            semAulaPorMes[json.mes] = json.sem_aula || {};
            // Se a pessoa já trocou de mês de novo, esta resposta ficou velha
            if (meu === pedido) { dados = json.dias; semAula = semAulaPorMes[json.mes]; desenhar(); }
         })
         .catch(function () {
            if (meu === pedido) document.getElementById('total-mes').textContent = '—';
         })
         .finally(function () {
            if (meu === pedido) tabela.setAttribute('aria-busy', 'false');
         });
   }

   function el(tag, classe, texto) {
      var e = document.createElement(tag);
      if (classe) e.className = classe;
      if (texto !== undefined) e.textContent = texto;
      return e;
   }

   // "Hoje" e "Total" vêm prontos do servidor; aqui só o total do mês exibido
   function atualizarTotais() {
      var doMes = 0;
      Object.keys(dados).forEach(function (k) { doMes += dados[k].length; });
      document.getElementById('total-mes').textContent = doMes;
   }

   function desenhar() {
      document.getElementById('mes-atual').textContent = MESES[mes] + ' de ' + ano;
      corpo.innerHTML = '';
      selecionada = null;

      var primeiroDia = new Date(ano, mes, 1).getDay();
      var diasNoMes = new Date(ano, mes + 1, 0).getDate();
      var dia = 1;

      for (var semana = 0; semana < 6 && dia <= diasNoMes; semana++) {
         var linha = el('tr');
         for (var diaSemana = 0; diaSemana < 7; diaSemana++) {
            if ((semana === 0 && diaSemana < primeiroDia) || dia > diasNoMes) {
               linha.appendChild(el('td', 'fora'));
               continue;
            }
            linha.appendChild(celula(dia));
            dia++;
         }
         corpo.appendChild(linha);
      }
      atualizarTotais();
   }

   function celula(dia) {
      var k = chave(ano, mes, dia);
      var itens = dados[k] || [];
      var td = el('td');
      td.tabIndex = 0;
      td.setAttribute('role', 'button');
      // Domingo, feriado ou recesso: o motivo aparece no dia (ex.: "Tiradentes")
      var fechado = Regras.motivoFechado(ano, mes, dia, fechados, semAula);
      td.setAttribute('aria-label', dia + ' de ' + MESES[mes].toLowerCase() + ', ' + itens.length + ' reserva(s)' +
         (fechado ? ', fechado: ' + fechado : ''));
      if (dia === hoje.getDate() && mes === hoje.getMonth() && ano === hoje.getFullYear()) td.classList.add('hoje');
      if (itens.length) td.classList.add('tem-itens');
      if (fechado) td.classList.add('fechado');

      // Dia em que dá para reservar: o quadro inteiro abre a nova reserva; as reservas
      // listadas nele (e o "+N mais") abrem os detalhes. Nos outros dias, o quadro abre os detalhes.
      var reservavel = podeReservarEm(k, fechado);
      function detalhes() { mostrarDetalhes(k, dia, td); }

      td.appendChild(el('div', 'dia', String(dia)));
      if (fechado) {
         var aviso = el('span', 'item item-fechado', fechado);
         aviso.title = fechado;
         td.appendChild(aviso);
      }
      function itemDoDia(classe, texto, titulo) {
         if (!reservavel) {
            var span = el('span', classe, texto);
            if (titulo) span.title = titulo;
            return span;
         }
         var botaoItem = el('button', classe + ' item-botao', texto);
         botaoItem.type = 'button';
         botaoItem.title = (titulo ? titulo + ' — ' : '') + 'ver as reservas do dia';
         botaoItem.addEventListener('click', function (evento) { evento.stopPropagation(); detalhes(); });
         botaoItem.addEventListener('keydown', function (evento) { evento.stopPropagation(); });
         return botaoItem;
      }
      itens.slice(0, 2).forEach(function (item) {
         td.appendChild(itemDoDia('item', item.horario.slice(0, 5) + ' ' + item.turma,
            item.horario + ' · ' + item.turma + ' · ' + item.ambiente));
      });
      if (itens.length > 2) td.appendChild(itemDoDia('item mais', '+' + (itens.length - 2) + ' mais'));

      if (reservavel) {
         td.classList.add('reservavel');
         td.title = 'Reservar neste dia';
         td.setAttribute('aria-label', 'Reservar em ' + dia + ' de ' + MESES[mes].toLowerCase() + ' (' + itens.length + ' reserva(s) no dia)');
         // O "+" só indica: quem recebe o clique é o quadro do dia
         var sinal = el('span', 'reservar-dia', '+');
         sinal.setAttribute('aria-hidden', 'true');
         td.appendChild(sinal);
      }

      function abrir() { if (reservavel) abrirReserva(k); else detalhes(); }
      td.addEventListener('click', abrir);
      td.addEventListener('keydown', function (e) {
         if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); abrir(); }
      });
      return td;
   }

   // Dá para reservar nesse dia? (de hoje até o limite de antecedência, e a escola aberta)
   function podeReservarEm(k, fechado) {
      if (!reservar || !formReserva || fechado) return false;
      return k >= reservar.hoje && (!reservar.ate || k <= reservar.ate);
   }

   function abrirReserva(k) {
      formReserva.reset();
      var campoData = formReserva.querySelector('[name=data]');
      campoData.value = k;
      // Começa no primeiro horário do dia (o redesenho pula os ocupados e, hoje, os que já passaram)
      var campoHorario = formReserva.querySelector('[name=horario]');
      if (campoHorario && campoHorario.options.length) campoHorario.selectedIndex = 0;
      // A troca de data busca os horários ocupados e apaga os que já passaram hoje
      campoData.dispatchEvent(new Event('change'));
      window.Agenda.abrirModal(modalReserva);
   }

   function mostrarDetalhes(k, dia, td) {
      if (selecionada) selecionada.classList.remove('selecionado');
      selecionada = td;
      td.classList.add('selecionado');

      document.getElementById('detalhes-titulo').textContent = dia + ' de ' + MESES[mes].toLowerCase() + ' de ' + ano;
      var lista = document.getElementById('detalhes-lista');
      lista.innerHTML = '';
      var itens = dados[k] || [];
      if (!itens.length) {
         lista.appendChild(el('p', 'texto-suave', 'Nenhuma reserva neste dia.'));
      }
      itens.forEach(function (item) {
         var cartao = el('article', 'agendamento');
         var topo = el('div', 'agendamento-topo');
         topo.appendChild(el('span', 'agendamento-data', item.horario));
         topo.appendChild(el('span', 'etiqueta', item.turno));
         cartao.appendChild(topo);
         cartao.appendChild(el('div', 'agendamento-titulo', item.aula));
         var dl = el('dl', 'agendamento-dados');
         [['Ambiente', item.ambiente], ['Turma', item.turma], ['Professor', item.professor]].forEach(function (par) {
            dl.appendChild(el('dt', '', par[0]));
            dl.appendChild(el('dd', '', par[1]));
         });
         cartao.appendChild(dl);
         lista.appendChild(cartao);
      });
      if (podeReservarEm(k, Regras.motivoFechado(ano, mes, dia, fechados, semAula))) {
         var reservarAqui = el('button', 'botao botao-primario botao-pequeno mt', '+ Reservar neste dia');
         reservarAqui.type = 'button';
         reservarAqui.addEventListener('click', function () { abrirReserva(k); });
         lista.appendChild(reservarAqui);
      }
      detalhes.hidden = false;
      detalhes.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
   }

   function fecharDetalhes() {
      detalhes.hidden = true;
      if (selecionada) selecionada.classList.remove('selecionado');
      selecionada = null;
   }

   document.getElementById('mes-anterior').addEventListener('click', function () {
      if (--mes < 0) { mes = 11; ano--; }
      fecharDetalhes(); carregar();
   });
   document.getElementById('mes-proximo').addEventListener('click', function () {
      if (++mes > 11) { mes = 0; ano++; }
      fecharDetalhes(); carregar();
   });
   document.getElementById('fechar-detalhes').addEventListener('click', fecharDetalhes);

   desenhar();
})();
