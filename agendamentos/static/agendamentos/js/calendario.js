// Calendário mensal das reservas. Todo o texto vindo do servidor entra via
// textContent, nunca como HTML.
(function () {
   'use strict';

   var dados = JSON.parse(document.getElementById('agendamentos-dados').textContent);
   var MESES = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
      'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];

   var hoje = new Date();
   var mes = hoje.getMonth();
   var ano = hoje.getFullYear();
   var selecionada = null;

   var corpo = document.getElementById('corpo-calendario');
   var detalhes = document.getElementById('detalhes-dia');

   function chave(a, m, d) {
      return a + '-' + String(m + 1).padStart(2, '0') + '-' + String(d).padStart(2, '0');
   }

   function el(tag, classe, texto) {
      var e = document.createElement(tag);
      if (classe) e.className = classe;
      if (texto !== undefined) e.textContent = texto;
      return e;
   }

   function atualizarTotais() {
      var prefixo = ano + '-' + String(mes + 1).padStart(2, '0') + '-';
      var total = 0, doMes = 0;
      Object.keys(dados).forEach(function (k) {
         total += dados[k].length;
         if (k.indexOf(prefixo) === 0) doMes += dados[k].length;
      });
      document.getElementById('total-geral').textContent = total;
      document.getElementById('total-mes').textContent = doMes;
      document.getElementById('total-hoje').textContent = (dados[chave(hoje.getFullYear(), hoje.getMonth(), hoje.getDate())] || []).length;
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
      td.setAttribute('aria-label', dia + ' de ' + MESES[mes] + ', ' + itens.length + ' reserva(s)');
      if (dia === hoje.getDate() && mes === hoje.getMonth() && ano === hoje.getFullYear()) td.classList.add('hoje');
      if (itens.length) td.classList.add('tem-itens');

      td.appendChild(el('div', 'dia', String(dia)));
      itens.slice(0, 2).forEach(function (item) {
         var span = el('span', 'item', item.horario.slice(0, 5) + ' ' + item.turma);
         span.title = item.horario + ' · ' + item.turma + ' · ' + item.ambiente;
         td.appendChild(span);
      });
      if (itens.length > 2) td.appendChild(el('span', 'item mais', '+' + (itens.length - 2) + ' mais'));

      function abrir() { mostrarDetalhes(k, dia, td); }
      td.addEventListener('click', abrir);
      td.addEventListener('keydown', function (e) {
         if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); abrir(); }
      });
      return td;
   }

   function mostrarDetalhes(k, dia, td) {
      if (selecionada) selecionada.classList.remove('selecionado');
      selecionada = td;
      td.classList.add('selecionado');

      document.getElementById('detalhes-titulo').textContent = dia + ' de ' + MESES[mes] + ' de ' + ano;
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
      desenhar(); fecharDetalhes();
   });
   document.getElementById('mes-proximo').addEventListener('click', function () {
      if (++mes > 11) { mes = 0; ano++; }
      desenhar(); fecharDetalhes();
   });
   document.getElementById('fechar-detalhes').addEventListener('click', fecharDetalhes);

   desenhar();
})();
