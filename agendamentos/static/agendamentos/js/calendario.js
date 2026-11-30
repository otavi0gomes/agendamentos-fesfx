// Agenda, Semana e Mês (o antigo Calendário): as reservas de cada dia. Clicar num dia abre o Dia
// da Agenda (a grade), onde se reserva. Todo o texto vindo do servidor entra via textContent, nunca como HTML.
// Semana: cada dia em mini grade (horários × ambientes, com a lotação) ou em lista enxuta (troca Grade · Lista).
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
   // Mini grade da semana: linhas, colunas e a ocupação de cada mês (de todos; os detalhes já vêm filtrados)
   var grade = inicial.grade || { horarios: [], ambientes: [] };
   var ocupacaoPorMes = {};
   ocupacaoPorMes[inicial.mes] = inicial.ocupacao || {};
   var TURNOS = { 'Matutino': 'Manhã', 'Vespertino': 'Tarde', 'Noturno': 'Noite' };
   var modoSemana = 'grade';
   try { if (localStorage.getItem('semana_modo') === 'lista') modoSemana = 'lista'; } catch (e) { /* sem armazenamento: Grade */ }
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
            ocupacaoPorMes[json.mes] = json.ocupacao || {};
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
         Array.prototype.forEach.call(cabecalho.cells, function (th, i) {
            th.textContent = DIAS[i];
            // Dia da semana em que a escola não abre (ex.: domingo): coluna estreita
            th.classList.toggle('coluna-fds', fechados.indexOf(i) >= 0);
         });
         tabela.classList.toggle('semana-lista', modoSemana === 'lista');
         var linha = el('tr');
         dias.forEach(function (d, i) {
            var td = celula(d.getFullYear(), d.getMonth(), d.getDate(), true);
            if (fechados.indexOf(i) >= 0) td.classList.add('fds');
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

      var dataDoDia = new Date(a, m, dia);
      var inicioDeHoje = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate());
      if (dataDoDia < inicioDeHoje) td.classList.add('passou');

      td.appendChild(el('div', 'dia', String(dia)));
      if (fechado) {
         var aviso = el('span', 'item item-fechado', fechado);
         aviso.title = fechado;
         td.appendChild(aviso);
      }
      if (completo && modoSemana === 'grade') {
         // Semana em mini grade: a ocupação de todos, com a lotação no topo
         if (!fechado) {
            var mini = miniGrade(a, m, k);
            td.appendChild(mini.no);
            td.setAttribute('aria-label', td.getAttribute('aria-label') + ', ' + mini.ocupados + ' de ' + mini.total + ' horários ocupados');
         }
      } else if (completo) {
         // Semana em lista enxuta: uma reserva por linha, o ambiente abreviado com a cor dele
         itens.slice(0, 8).forEach(function (item) { td.appendChild(itemDaLista(item)); });
         if (itens.length > 8) td.appendChild(el('span', 'item mais', '+' + (itens.length - 8) + ' mais'));
         if (!itens.length && !fechado) td.appendChild(el('span', 'item-vazio', 'Sem reservas'));
      } else {
         itens.slice(0, 2).forEach(function (item) {
            var span = el('span', 'item', item.horario.slice(0, 5) + ' ' + item.turma);
            span.title = item.horario + ' · ' + item.turma + ' · ' + item.ambiente + ' · ' + item.aula + ' · ' + item.professor;
            td.appendChild(span);
         });
         if (itens.length > 2) td.appendChild(el('span', 'item mais', '+' + (itens.length - 2) + ' mais'));
      }

      // O quadro do dia abre o Dia da Agenda nessa data
      function abrir() { window.location.href = tabela.dataset.dia + '?data=' + k; }
      td.addEventListener('click', abrir);
      td.addEventListener('keydown', function (e) {
         if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); abrir(); }
      });
      return td;
   }

   function indiceDoAmbiente(id) {
      for (var i = 0; i < grade.ambientes.length; i++) if (grade.ambientes[i].id === id) return i;
      return -1;
   }

   // Lista enxuta: "07:50 84 · LAB", com a bolinha da cor do ambiente e a cor do estado
   function itemDaLista(item) {
      var i = indiceDoAmbiente(item.ambiente_id);
      var amb = i >= 0 ? grade.ambientes[i] : { sigla: item.ambiente.slice(0, 3).toUpperCase() };
      var span = el('span', 'item item-compacto item-' + (item.estado || 'ocupado'));
      span.appendChild(el('span', 'ponto-ambiente cor-ambiente-' + ((i >= 0 ? i : 0) % 6)));
      span.appendChild(document.createTextNode(item.horario.slice(0, 5) + ' ' + item.turma + ' · ' + amb.sigla));
      span.title = item.horario + ' · ' + item.turma + ' · ' + item.ambiente + ' · ' + item.aula + ' · ' + item.professor;
      return span;
   }

   // Mini grade de um dia: linhas = horários (por turno), colunas = ambientes; devolve o nó e a lotação
   function miniGrade(a, m, k) {
      var doDia = (ocupacaoPorMes[chaveMes(a, m)] || {})[k] || [];
      var porCelula = {};
      doDia.forEach(function (r) { porCelula[r[0] + '-' + r[1]] = r; });
      var total = grade.horarios.length * grade.ambientes.length, ocupados = 0;

      var caixa = el('div', 'mini-dia');
      var topo = el('div', 'mini-lotacao');
      var barra = el('span', 'mini-barra');
      var preenchido = el('i');
      barra.appendChild(preenchido);
      var numero = el('span', 'mini-numero');
      topo.appendChild(numero);
      topo.appendChild(barra);
      caixa.appendChild(topo);

      var tabelaMini = el('div', 'mini-grade');
      tabelaMini.setAttribute('aria-hidden', 'true');  // o resumo vai no aria-label do dia
      tabelaMini.style.setProperty('--mini-colunas', grade.ambientes.length);
      tabelaMini.appendChild(el('span', 'mini-canto'));
      grade.ambientes.forEach(function (amb) {
         var cab = el('span', 'mini-ambiente', amb.sigla);
         cab.title = amb.nome;
         tabelaMini.appendChild(cab);
      });
      var turno = null;
      grade.horarios.forEach(function (h) {
         if (h.turno !== turno) {
            turno = h.turno;
            tabelaMini.appendChild(el('span', 'mini-turno', TURNOS[turno] || turno));
         }
         tabelaMini.appendChild(el('span', 'mini-hora', h.inicio));
         grade.ambientes.forEach(function (amb) {
            var r = porCelula[amb.id + '-' + h.id];
            var quadro = el('span', 'mini-celula mini-' + (r ? r[2] : 'livre'));
            quadro.title = r ? r[3] : h.inicio + ' · ' + amb.nome + ' · Livre';
            if (r && r[4]) quadro.textContent = r[4];  // a turma, para quem vê os dados
            if (r) ocupados++;
            tabelaMini.appendChild(quadro);
         });
      });
      caixa.appendChild(tabelaMini);
      var parte = total ? ocupados / total : 0;
      numero.textContent = ocupados + '/' + total;
      numero.title = Math.round(parte * 100) + '% dos horários ocupados';
      preenchido.style.setProperty('width', Math.round(parte * 100) + '%');
      if (parte >= 0.8) barra.classList.add('mini-barra-cheia');
      return { no: caixa, ocupados: ocupados, total: total };
   }

   // Grade · Lista (só na semana): a escolha fica guardada neste navegador
   var opcoes = document.querySelector('[data-modo-semana]');
   function marcarModo() {
      if (!opcoes) return;
      opcoes.querySelectorAll('[data-modo]').forEach(function (b) {
         var ativo = b.dataset.modo === modoSemana;
         b.classList.toggle('ativo', ativo);
         b.setAttribute('aria-pressed', ativo ? 'true' : 'false');
      });
      document.querySelectorAll('[data-so-grade]').forEach(function (li) { li.hidden = modoSemana !== 'grade'; });
   }
   if (opcoes) {
      opcoes.addEventListener('click', function (e) {
         var b = e.target.closest('[data-modo]');
         if (!b) return;
         modoSemana = b.dataset.modo;
         try { localStorage.setItem('semana_modo', modoSemana); } catch (erro) { /* só não fica guardado */ }
         marcarModo();
         desenhar();
      });
      marcarModo();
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
