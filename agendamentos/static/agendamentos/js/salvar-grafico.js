// "Download" em cada gráfico (Relatórios e Relatórios → Chamados): baixa o gráfico em PNG, com fundo (o desenho original é
// transparente), o título do bloco em cima e o período do filtro embaixo, no tema que estiver na tela.
(function () {
   'use strict';

   function cor(variavel, padrao) {
      return getComputedStyle(document.documentElement).getPropertyValue(variavel).trim() || padrao;
   }

   function salvar(botao) {
      var canvas = document.getElementById(botao.getAttribute('data-salvar-grafico'));
      if (!canvas) return;
      var bloco = botao.closest('.grafico-bloco, .grafico-bloco-cartao');
      var cabecalho = bloco && bloco.querySelector('h3, h2');
      var titulo = cabecalho ? cabecalho.textContent.replace(/\s+/g, ' ').trim() : '';
      var rodape = (document.querySelector('[data-periodo-graficos]') || {}).textContent || '';
      var escala = window.devicePixelRatio || 1;
      var margem = 24 * escala, alturaTitulo = titulo ? 34 * escala : 0, alturaRodape = rodape ? 26 * escala : 0;

      var imagem = document.createElement('canvas');
      imagem.width = canvas.width + 2 * margem;
      imagem.height = canvas.height + 2 * margem + alturaTitulo + alturaRodape;
      var ctx = imagem.getContext('2d');
      ctx.fillStyle = cor('--superficie', '#ffffff');
      ctx.fillRect(0, 0, imagem.width, imagem.height);
      var fonte = getComputedStyle(document.body).fontFamily;
      if (titulo) {
         ctx.fillStyle = cor('--texto', '#15233a');
         ctx.font = '600 ' + (17 * escala) + 'px ' + fonte;
         ctx.textBaseline = 'top';
         ctx.fillText(titulo, margem, margem);
      }
      ctx.drawImage(canvas, margem, margem + alturaTitulo);
      if (rodape) {
         ctx.fillStyle = cor('--texto-suave', '#5b6b82');
         ctx.font = (12 * escala) + 'px ' + fonte;
         ctx.textBaseline = 'bottom';
         ctx.fillText(rodape.replace(/\s+/g, ' ').trim(), margem, imagem.height - margem / 2);
      }

      imagem.toBlob(function (arquivo) {
         if (!arquivo) return;
         var link = document.createElement('a');
         link.href = URL.createObjectURL(arquivo);
         link.download = (botao.getAttribute('data-arquivo') || 'grafico') + '.png';
         document.body.appendChild(link);
         link.click();
         link.remove();
         setTimeout(function () { URL.revokeObjectURL(link.href); }, 1000);
      }, 'image/png');
   }

   document.addEventListener('click', function (evento) {
      var botao = evento.target.closest('[data-salvar-grafico]');
      if (botao) salvar(botao);
   });
})();
