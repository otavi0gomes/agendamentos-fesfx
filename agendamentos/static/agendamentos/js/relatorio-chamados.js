// Gráficos de Relatórios → Chamados, redesenhados quando o tema muda.
(function () {
   'use strict';
   if (!window.Chart) return;
   var fonte = document.getElementById('graficos-chamados');
   if (!fonte) return;

   var dados = JSON.parse(fonte.textContent);
   var graficos = [];
   // Cores fixas para o que tem significado: tipo de incidente, situação e a etiqueta de cada segmento
   var CORES_INCIDENTE = { 'Usuário': '#2f6fd6', 'Técnico': '#d98a1c', 'Manutenção': '#7552d1', 'Sem classificar': '#a0aec0' };
   var CORES_SITUACAO = {
      'Aberto': '#c53030', 'Em atendimento': '#d98a1c', 'Aguardando': '#c9a700',
      'Resolvido': '#1f9d74', 'Fechado sem resolver': '#718096',
   };
   var CORES_SEGMENTO = {
      azul: '#2f6fd6', rosa: '#c94b6d', verde: '#4f8a2b', laranja: '#d98a1c',
      roxo: '#7552d1', amarelo: '#c9a700', vermelho: '#c53030', cinza: '#718096',
   };

   function cor(variavel) {
      return getComputedStyle(document.documentElement).getPropertyValue(variavel).trim();
   }

   function desenhar() {
      graficos.forEach(function (g) { g.destroy(); });
      graficos = [];

      var primaria = cor('--cor-primaria');
      var borda = cor('--borda');
      Chart.defaults.color = cor('--texto-suave');
      Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
      var eixoValores = { beginAtZero: true, ticks: { precision: 0 }, grid: { color: borda } };
      var eixoNomes = { grid: { display: false } };

      function barras(id, serie, horizontal, corDasBarras) {
         var canvas = document.getElementById(id);
         if (!canvas || !serie) return;
         graficos.push(new Chart(canvas, {
            type: 'bar',
            data: { labels: serie.rotulos, datasets: [{ label: 'Chamados', data: serie.valores, backgroundColor: corDasBarras || primaria, borderRadius: 6, maxBarThickness: 40 }] },
            options: {
               indexAxis: horizontal ? 'y' : 'x',
               maintainAspectRatio: false,
               plugins: { legend: { display: false } },
               scales: horizontal ? { x: eixoValores, y: eixoNomes } : { x: eixoNomes, y: eixoValores },
            },
         }));
      }

      function rosca(id, serie, cores) {
         var canvas = document.getElementById(id);
         if (!canvas || !serie) return;
         graficos.push(new Chart(canvas, {
            type: 'doughnut',
            data: {
               labels: serie.rotulos,
               datasets: [{
                  data: serie.valores,
                  backgroundColor: serie.rotulos.map(cores),
                  borderColor: cor('--superficie'),
                  borderWidth: 3,
               }],
            },
            options: { maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'bottom' } } },
         }));
      }

      barras('grafico-tempo', dados.tempo, false);
      barras('grafico-equipamento', dados.equipamento, true);
      // Salas: um gráfico por segmento, nas cores da etiqueta do segmento
      (dados.salas_por_segmento || []).forEach(function (grupo) {
         barras(grupo.id, grupo, true, CORES_SEGMENTO[grupo.cor] || primaria);
      });
      barras('grafico-atendente', dados.atendente, true);
      rosca('grafico-segmento', dados.segmento, function (rotulo, i) { return CORES_SEGMENTO[dados.segmento.cores[i]] || primaria; });
      rosca('grafico-situacao', dados.situacao, function (rotulo) { return CORES_SITUACAO[rotulo] || primaria; });
      rosca('grafico-incidente', dados.incidente, function (rotulo) { return CORES_INCIDENTE[rotulo] || primaria; });
   }

   desenhar();
   document.addEventListener('tema-alterado', desenhar);
})();
