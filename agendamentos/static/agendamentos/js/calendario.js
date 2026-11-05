// Calendário das reservas, em visão de mês ou de semana. Todo o texto vindo do servidor
// entra via textContent, nunca como HTML.
(function () {
   'use strict';

   // A página traz só o mês exibido; os outros meses vêm da API e ficam guardados
   var inicial = JSON.parse(document.getElementById('agendamentos-dados').textContent);
   var MESES = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
      'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];
   var DIAS = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];

   var hoje = new Date();
   var ano = Number(inicial.mes.slice(0, 4));
   var mes = Number(inicial.mes.slice(5, 7)) - 1;
   var porMes = {};
   porMes[inicial.mes] = inicial.dias;
   var semAulaPorMes = {};
   semAulaPorMes[inicial.mes] = inicial.sem_aula || {};
   var fechados = inicial.fechados || [];  // dias da semana sem aula (0 = domingo)
   var reservar = inicial.reservar;         // {hoje, ate}: datas em que a pessoa pode reservar (ou null)
   var modalReserva = document.getElementById('modal-novo');
   var formReserva = modalReserva && modalReserva.querySelector('form[data-form-agendamento]');
   var selecionada = null;
   var pedido = 0;
   var carregando = {};

   var tabela = document.getElementById('calendario');
   var corpo = document.getElementById('corpo-calendario');
   var detalhes = document.getElementById('detalhes-dia');
   var cabecalho = tabela.tHead.rows[0];

   var chave = Regras.chaveDia;

   // Visão: mês (padrão) ou semana. Fica no endereço e é lembrada neste navegador.
   var endereco = new URL(window.location.href);
   var visao = endereco.searchParams.get('visao');
   if (visao !== 'mes' && visao !== 'semana') {
      try { visao = localStorage.getItem('calendario-visao'); } catch (e) { visao = null; }
   }
   if (visao !== 'semana') visao = 'mes';
   // A semana começa no domingo da semana de hoje (ou do 1º dia do mês aberto, se for outro mês)
   var inicioSemana = (function () {
      var base = (ano === hoje.getFullYear() && mes === hoje.getMonth()) ? new Date(hoje) : new Date(ano, mes, 1);
      base.setHours(0, 0, 0, 0);
      base.setDate(base.getDate() - base.getDay());
      return base;
   })();

   function chaveMes(a, m) { return Regras.chaveMes(a, m); }
   function dadosDe(a, m) { return porMes[chaveMes(a, m)] || {}; }
   function semAulaDe(a, m) { return semAulaPorMes[chaveMes(a, m)] || {}; }

   function diasDaSemana() {
      var lista = [];
      for (var i = 0; i < 7; i++) {
         var d = new Date(inicioSemana);
         d.setDate(inicioSemana.getDate() + i);
         lista.push(d);
      }
      return lista;
   }

   // Busca um mês na API (uma vez só); devolve uma promessa
   function buscarMes(k) {
      if (porMes[k]) return Promise.resolve();
      if (carregando[k]) return carregando[k];
      var api = new URL(tabela.dataset.api, window.location.href);
      api.searchParams.set('mes', k);
      if (tabela.dataset.todos) api.searchParams.set('todos', tabela.dataset.todos);
      carregando[k] = fetch(api, { headers: { 'Accept': 'application/json' }, credentials: 'same-origin' })
         .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
         .then(function (json) {
            porMes[json.mes] = json.dias;
            semAulaPorMes[json.mes] = json.sem_aula || {};
         })
         .finally(function () { delete carregando[k]; });
      return carregando[k];
   }

   function atualizarEndereco() {
      var url = new URL(window.location.href);
      url.searchParams.set('mes', chaveMes(ano, mes));
      url.searchParams.set('visao', visao);
      history.replaceState(null, '', url);
      // ... e trocar entre Meus/Todos continua no mesmo mês e na mesma visão
      document.querySelectorAll('a.seletor-opcao').forEach(function (a) {
         var destino = new URL(a.href);
         destino.searchParams.set('mes', chaveMes(ano, mes));
         destino.searchParams.set('visao', visao);
         a.href = destino;
      });
   }

   function carregar() {
      atualizarEndereco();
      var meses = visao === 'semana'
         ? diasDaSemana().map(function (d) { return chaveMes(d.getFullYear(), d.getMonth()); })
         : [chaveMes(ano, mes)];
      meses = meses.filter(function (k, i) { return meses.indexOf(k) === i; });
      var faltam = meses.filter(function (k) { return !porMes[k]; });
      if (!faltam.length) { desenhar(); return; }

      var meu = ++pedido;
      desenhar();
      tabela.setAttribute('aria-busy', 'true');
      Promise.all(faltam.map(buscarMes))
         .then(function () { if (meu === pedido) desenhar(); })
         .catch(function () { if (meu === pedido) document.getElementById('total-mes').textContent = '—'; })
         .finally(function () { if (meu === pedido) tabela.setAttribute('aria-busy', 'false'); });
   }

   function el(tag, classe, texto) {
      var e = document.createElement(tag);
      if (classe) e.className = classe;
      if (texto !== undefined) e.textContent = texto;
      return e;
   }

   function mostrarVisao() {
      document.querySelectorAll('[data-visao-calendario]').forEach(function (b) {
         var ativo = b.dataset.visaoCalendario === visao;
         b.classList.toggle('ativo', ativo);
         b.setAttribute('aria-pressed', ativo ? 'true' : 'false');
      });
      tabela.classList.toggle('calendario-semana', visao === 'semana');
      document.getElementById('mes-anterior').setAttribute('aria-label', visao === 'semana' ? 'Semana anterior' : 'Mês anterior');
      document.getElementById('mes-proximo').setAttribute('aria-label', visao === 'semana' ? 'Próxima semana' : 'Próximo mês');
      document.getElementById('rotulo-periodo').textContent = visao === 'semana' ? 'Na semana exibida' : 'No mês exibido';
   }

   function desenhar() {
      mostrarVisao();
      corpo.innerHTML = '';
      selecionada = null;
      var total = 0;

      if (visao === 'semana') {
         var dias = diasDaSemana();
         var primeiro = dias[0], ultimo = dias[6];
         document.getElementById('mes-atual').textContent = primeiro.getMonth() === ultimo.getMonth()
            ? primeiro.getDate() + ' a ' + ultimo.getDate() + ' de ' + MESES[ultimo.getMonth()].toLowerCase() + ' de ' + ultimo.getFullYear()
            : primeiro.getDate() + ' de ' + MESES[primeiro.getMonth()].toLowerCase() + ' a ' + ultimo.getDate() + ' de ' +
              MESES[ultimo.getMonth()].toLowerCase() + ' de ' + ultimo.getFullYear();
         Array.prototype.forEach.call(cabecalho.cells, function (th, i) { th.textContent = DIAS[i]; });
         var linha = el('tr');
         dias.forEach(function (d, i) {
            var td = celula(d.getFullYear(), d.getMonth(), d.getDate(), true);
            // Na semana o dia leva o mês (dd/mm); no celular, também o dia da semana (o cabeçalho some)
            var rotulo = td.querySelector('.dia');
            rotulo.textContent = String(d.getDate()).padStart(2, '0') + '/' + String(d.getMonth() + 1).padStart(2, '0');
            rotulo.dataset.semana = DIAS[i] + ', ';
            linha.appendChild(td);
            total += (dadosDe(d.getFullYear(), d.getMonth())[chave(d.getFullYear(), d.getMonth(), d.getDate())] || []).length;
         });
         corpo.appendChild(linha);
      } else {
         document.getElementById('mes-atual').textContent = MESES[mes] + ' de ' + ano;
         Array.prototype.forEach.call(cabecalho.cells, function (th, i) { th.textContent = DIAS[i]; });
         var primeiroDia = new Date(ano, mes, 1).getDay();
         var diasNoMes = new Date(ano, mes + 1, 0).getDate();
         var dia = 1;
         for (var semana = 0; semana < 6 && dia <= diasNoMes; semana++) {
            var tr = el('tr');
            for (var diaSemana = 0; diaSemana < 7; diaSemana++) {
               if ((semana === 0 && diaSemana < primeiroDia) || dia > diasNoMes) {
                  tr.appendChild(el('td', 'fora'));
                  continue;
               }
               tr.appendChild(celula(ano, mes, dia, false));
               dia++;
            }
            corpo.appendChild(tr);
         }
         var doMes = dadosDe(ano, mes);
         Object.keys(doMes).forEach(function (k) { total += doMes[k].length; });
      }
      document.getElementById('total-mes').textContent = total;
   }

   // completo: na semana aparecem todas as reservas do dia; no mês, duas e "+N mais"
   function celula(a, m, dia, completo) {
      var k = chave(a, m, dia);
      var itens = dadosDe(a, m)[k] || [];
      var td = el('td');
      td.tabIndex = 0;
      td.setAttribute('role', 'button');
      // Domingo, feriado ou recesso: o motivo aparece no dia (ex.: "Tiradentes")
      var fechado = Regras.motivoFechado(a, m, dia, fechados, semAulaDe(a, m));
      td.setAttribute('aria-label', dia + ' de ' + MESES[m].toLowerCase() + ', ' + itens.length + (itens.length === 1 ? ' reserva' : ' reservas') +
         (fechado ? ', fechado: ' + fechado : ''));
      if (dia === hoje.getDate() && m === hoje.getMonth() && a === hoje.getFullYear()) td.classList.add('hoje');
      if (itens.length) td.classList.add('tem-itens');
      if (fechado) td.classList.add('fechado');

      // Dia em que dá para reservar: o quadro inteiro abre a nova reserva; as reservas
      // listadas nele (e o "+N mais") abrem os detalhes. Nos outros dias, o quadro abre os detalhes.
      var reservavel = podeReservarEm(k, fechado);
      function verDetalhes() { mostrarDetalhes(a, m, dia, td); }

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
         botaoItem.addEventListener('click', function (evento) { evento.stopPropagation(); verDetalhes(); });
         botaoItem.addEventListener('keydown', function (evento) { evento.stopPropagation(); });
         return botaoItem;
      }
      var mostrar = completo ? itens : itens.slice(0, 2);
      mostrar.forEach(function (item) {
         var texto = item.horario.slice(0, 5) + ' ' + item.turma + (completo ? ' · ' + item.ambiente : '');
         td.appendChild(itemDoDia('item', texto, item.horario + ' · ' + item.turma + ' · ' + item.ambiente));
      });
      if (!completo && itens.length > 2) td.appendChild(itemDoDia('item mais', '+' + (itens.length - 2) + ' mais'));
      if (completo && !itens.length && !fechado) td.appendChild(el('span', 'item-vazio', 'Sem reservas'));

      if (reservavel) {
         td.classList.add('reservavel');
         td.title = 'Reservar neste dia';
         td.setAttribute('aria-label', 'Reservar em ' + dia + ' de ' + MESES[m].toLowerCase() + ' (' + itens.length + (itens.length === 1 ? ' reserva' : ' reservas') + ' no dia)');
         // O "+" só indica: quem recebe o clique é o quadro do dia
         var sinal = el('span', 'reservar-dia', '+');
         sinal.setAttribute('aria-hidden', 'true');
         td.appendChild(sinal);
      }

      function abrir() { if (reservavel) abrirReserva(k); else verDetalhes(); }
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

   function mostrarDetalhes(a, m, dia, td) {
      var k = chave(a, m, dia);
      if (selecionada) selecionada.classList.remove('selecionado');
      selecionada = td;
      td.classList.add('selecionado');

      document.getElementById('detalhes-titulo').textContent = dia + ' de ' + MESES[m].toLowerCase() + ' de ' + a;
      var lista = document.getElementById('detalhes-lista');
      lista.innerHTML = '';
      var itens = dadosDe(a, m)[k] || [];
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
      if (podeReservarEm(k, Regras.motivoFechado(a, m, dia, fechados, semAulaDe(a, m)))) {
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

   function andar(sentido) {
      if (visao === 'semana') {
         inicioSemana.setDate(inicioSemana.getDate() + 7 * sentido);
         // O "mês" do endereço acompanha a semana (o do sábado, que fecha a semana)
         var fim = new Date(inicioSemana); fim.setDate(fim.getDate() + 6);
         ano = fim.getFullYear(); mes = fim.getMonth();
      } else {
         mes += sentido;
         if (mes < 0) { mes = 11; ano--; }
         if (mes > 11) { mes = 0; ano++; }
         // Ao voltar para a semana, ela começa no mês aberto
         var base = (ano === hoje.getFullYear() && mes === hoje.getMonth()) ? new Date(hoje) : new Date(ano, mes, 1);
         base.setHours(0, 0, 0, 0);
         base.setDate(base.getDate() - base.getDay());
         inicioSemana = base;
      }
      fecharDetalhes();
      carregar();
   }

   document.getElementById('mes-anterior').addEventListener('click', function () { andar(-1); });
   document.getElementById('mes-proximo').addEventListener('click', function () { andar(1); });
   document.getElementById('fechar-detalhes').addEventListener('click', fecharDetalhes);
   document.querySelectorAll('[data-visao-calendario]').forEach(function (botao) {
      botao.addEventListener('click', function () {
         if (visao === botao.dataset.visaoCalendario) return;
         visao = botao.dataset.visaoCalendario;
         try { localStorage.setItem('calendario-visao', visao); } catch (e) { /* navegação privada */ }
         fecharDetalhes();
         carregar();
      });
   });

   carregar();
})();
