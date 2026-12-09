// Gráficos da página de relatórios, redesenhados quando o tema muda.
(function () {
   'use strict';
   if (!window.Chart) return;

   var dados = JSON.parse(document.getElementById('graficos-dados').textContent);
   var graficos = [];

   function cor(variavel) {
      return getComputedStyle(document.documentElement).getPropertyValue(variavel).trim();
   }

   function desenhar() {
      graficos.forEach(function (g) { g.destroy(); });
      graficos = [];

      var texto = cor('--texto-suave');
      var borda = cor('--borda');
      var primaria = cor('--cor-primaria');
      Chart.defaults.color = texto;
      Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;

      var eixos = {
         x: { grid: { display: false } },
         y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: borda } },
      };

      function barras(id, serie, horizontal) {
         var canvas = document.getElementById(id);
         if (!canvas) return;
         graficos.push(new Chart(canvas, {
            type: 'bar',
            data: { labels: serie.rotulos, datasets: [{ label: 'Reservas', data: serie.valores, backgroundColor: primaria, borderRadius: 6, maxBarThickness: 48 }] },
            options: {
               indexAxis: horizontal ? 'y' : 'x',
               maintainAspectRatio: false,
               plugins: { legend: { display: false } },
               scales: horizontal ? { x: eixos.y, y: eixos.x } : eixos,
            },
         }));
      }

      barras('grafico-ambiente', dados.ambiente, true);
      barras('grafico-dia', dados.dia_semana, false);

      var coresTurno = { 'Matutino': '#e0a100', 'Vespertino': '#1f9d74', 'Noturno': '#6d55c7' };
      var codigosTurno = { MATUTINO: 'Matutino', VESPERTINO: 'Vespertino', NOTURNO: 'Noturno' };

      // Ao longo do tempo (por dia ou por mês, conforme o período)
      var canvasTempo = document.getElementById('grafico-tempo');
      if (canvasTempo && dados.tempo) {
         graficos.push(new Chart(canvasTempo, {
            type: 'bar',
            data: { labels: dados.tempo.rotulos, datasets: [{ label: 'Reservas', data: dados.tempo.valores, backgroundColor: primaria, borderRadius: 4, maxBarThickness: 36 }] },
            options: { maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: eixos },
         }));
      }

      // Por horário de aula, cada barra com a cor do turno
      var canvasHorario = document.getElementById('grafico-horario');
      if (canvasHorario && dados.horario) {
         graficos.push(new Chart(canvasHorario, {
            type: 'bar',
            data: {
               labels: dados.horario.rotulos,
               datasets: [{
                  label: 'Reservas', data: dados.horario.valores, borderRadius: 6, maxBarThickness: 40,
                  backgroundColor: dados.horario.turnos.map(function (t) { return coresTurno[codigosTurno[t] || t] || primaria; }),
               }],
            },
            options: { maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: eixos },
         }));
      }

      // Uso das aulas que aconteceram: check-in (verde), não utilizadas (vermelho), sem resposta (cinza)
      var canvasUso = document.getElementById('grafico-uso');
      if (canvasUso && dados.uso) {
         graficos.push(new Chart(canvasUso, {
            type: 'doughnut',
            data: {
               labels: dados.uso.rotulos,
               datasets: [{ data: dados.uso.valores, backgroundColor: ['#1f9d74', '#c53030', '#a0aec0'], borderColor: cor('--superficie'), borderWidth: 3 }],
            },
            options: { maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'bottom' } } },
         }));
      }

      var canvasTurno = document.getElementById('grafico-turno');
      if (canvasTurno) {
         graficos.push(new Chart(canvasTurno, {
            type: 'doughnut',
            data: {
               labels: dados.turno.rotulos,
               datasets: [{
                  data: dados.turno.valores,
                  backgroundColor: dados.turno.rotulos.map(function (r) { return coresTurno[r] || primaria; }),
                  borderColor: cor('--superficie'),
                  borderWidth: 3,
               }],
            },
            options: { maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'bottom' } } },
         }));
      }

      // Cada segmento com a cor da sua etiqueta (a mesma escolhida na tela de segmentos)
      var canvasSegmento = document.getElementById('grafico-segmento');
      if (canvasSegmento && dados.segmento) {
         var coresSegmento = {
            azul: '#2f6fd6', rosa: '#c94b6d', verde: '#4f8a2b', laranja: '#d98a1c',
            roxo: '#7552d1', amarelo: '#c9a700', vermelho: '#c53030', cinza: '#718096',
         };
         graficos.push(new Chart(canvasSegmento, {
            type: 'doughnut',
            data: {
               labels: dados.segmento.rotulos,
               datasets: [{
                  data: dados.segmento.valores,
                  backgroundColor: dados.segmento.cores.map(function (c) { return coresSegmento[c] || primaria; }),
                  borderColor: cor('--superficie'),
                  borderWidth: 3,
               }],
            },
            options: { maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'bottom' } } },
         }));
      }
   }

   desenhar();
   document.addEventListener('tema-alterado', desenhar);
})();
