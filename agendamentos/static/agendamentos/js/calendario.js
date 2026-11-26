// Agenda, Semana e Mês (o antigo Calendário): as reservas de cada dia. Clicar num dia abre o Dia
// da Agenda (a grade), onde se reserva. Todo o texto vindo do servidor entra via textContent, nunca como HTML.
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
   var pedido = 0;
   var carregando = {};

   var tabela = document.getElementById('calendario');
   var corpo = document.getElementById('corpo-calendario');
   var cabecalho = tabela.tHead.rows[0];
   // Semana ou mês: vem do servidor (o seletor Dia · Semana · Mês são links)
   var visao = tabela.dataset.periodo === 'semana' ? 'semana' : 'mes';

   var chave = Regras.chaveDia;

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
      url.searchParams.set('periodo', visao);
      history.replaceState(null, '', url);
      // ... e trocar entre Meus/Todos ou entre Semana/Mês continua no mesmo mês
      document.querySelectorAll('.seletor[aria-label="Agendamentos exibidos"] a, a[data-manter-mes]').forEach(function (a) {
         var destino = new URL(a.href);
         destino.searchParams.set('mes', chaveMes(ano, mes));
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

   function desenhar() {
      document.getElementById('mes-anterior').setAttribute('aria-label', visao === 'semana' ? 'Semana anterior' : 'Mês anterior');
      document.getElementById('mes-proximo').setAttribute('aria-label', visao === 'semana' ? 'Próxima semana' : 'Próximo mês');
      corpo.innerHTML = '';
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
      td.setAttribute('role', 'link');
      // Domingo, feriado ou recesso: o motivo aparece no dia (ex.: "Tiradentes")
      var fechado = Regras.motivoFechado(a, m, dia, fechados, semAulaDe(a, m));
      td.setAttribute('aria-label', 'Abrir o dia ' + dia + ' de ' + MESES[m].toLowerCase() + ': ' + itens.length +
         (itens.length === 1 ? ' reserva' : ' reservas') + (fechado ? ', fechado: ' + fechado : ''));
      td.title = 'Ver a grade deste dia';
      if (dia === hoje.getDate() && m === hoje.getMonth() && a === hoje.getFullYear()) td.classList.add('hoje');
      if (itens.length) td.classList.add('tem-itens');
      if (fechado) td.classList.add('fechado');

      td.appendChild(el('div', 'dia', String(dia)));
      if (fechado) {
         var aviso = el('span', 'item item-fechado', fechado);
         aviso.title = fechado;
         td.appendChild(aviso);
      }
      var mostrar = completo ? itens : itens.slice(0, 2);
      mostrar.forEach(function (item) {
         var texto = item.horario.slice(0, 5) + ' ' + item.turma + (completo ? ' · ' + item.ambiente : '');
         var span = el('span', 'item', texto);
         span.title = item.horario + ' · ' + item.turma + ' · ' + item.ambiente + ' · ' + item.aula + ' · ' + item.professor;
         td.appendChild(span);
      });
      if (!completo && itens.length > 2) td.appendChild(el('span', 'item mais', '+' + (itens.length - 2) + ' mais'));
      if (completo && !itens.length && !fechado) td.appendChild(el('span', 'item-vazio', 'Sem reservas'));

      // O quadro do dia abre o Dia da Agenda nessa data
      function abrir() { window.location.href = tabela.dataset.dia + '?data=' + k; }
      td.addEventListener('click', abrir);
      td.addEventListener('keydown', function (e) {
         if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); abrir(); }
      });
      return td;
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
      }
      carregar();
   }

   document.getElementById('mes-anterior').addEventListener('click', function () { andar(-1); });
   document.getElementById('mes-proximo').addEventListener('click', function () { andar(1); });

   carregar();
})();
