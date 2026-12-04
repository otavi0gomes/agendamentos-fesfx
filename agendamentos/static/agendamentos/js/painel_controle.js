// Painel de controle (chamados das salas): busca o resumo, a tabela e o card das reservas para aprovação
// de novo e troca na página, sem recarregar. Chamado novo ganha destaque e o aviso "Chegou 1 chamado novo".
// O som, a notificação do computador e o número do menu ficam com chamados_alerta.js, que roda em todas
// as páginas e consulta o sistema a cada 20 segundos; logo depois de cada consulta dele, o painel
// atualiza a lista (um pedido de cada vez). Com a aba escondida, o painel não busca.
(function () {
   'use strict';
   var caixa = document.querySelector('[data-painel-ao-vivo]');
   if (!caixa) return;
   var aviso = document.querySelector('[data-aviso-novo]');
   var INTERVALO = 20000;
   var naoVistos = 0;

   function linhas(raiz) {
      return Array.prototype.slice.call(raiz.querySelectorAll('[data-chamado]'));
   }
   function numeroDa(linha) {
      return parseInt(linha.getAttribute('data-chamado'), 10) || 0;
   }
   function abertos(raiz) {
      var resumo = raiz.querySelector('[data-abertos]');
      return resumo ? parseInt(resumo.getAttribute('data-abertos'), 10) || 0 : 0;
   }

   var maiorVisto = linhas(caixa).map(numeroDa).reduce(function (a, b) { return Math.max(a, b); }, 0);
   var abertosAntes = abertos(caixa);

   function situacaoDaConexao(texto) {
      var rodape = caixa.querySelector('.painel-atualizado');
      if (rodape) rodape.textContent = texto;
   }

   function atualizar() {
      if (document.visibilityState === 'hidden') return;
      fetch(caixa.getAttribute('data-url') + window.location.search, {
         headers: { 'X-Painel-Parcial': '1' }, credentials: 'same-origin',
      }).then(function (resposta) {
         // Sessão expirada: a resposta é a página de entrar, que não pode ir para dentro do painel
         if (!resposta.ok || resposta.redirected) throw new Error(resposta.redirected ? 'sessao' : 'erro');
         return resposta.text();
      }).then(function (html) {
         var nova = document.createElement('div');
         // HTML do próprio sistema (o Django já escapou os textos digitados)
         nova.innerHTML = html;
         var novas = linhas(nova).filter(function (linha) { return numeroDa(linha) > maiorVisto; });
         var abertosAgora = abertos(nova);
         // O card das reservas para aprovação fica acima dos chamados: vem na mesma resposta e é trocado lá
         var pedidosNovos = nova.querySelector('[data-bloco-pedidos]');
         var pedidosNaPagina = document.querySelector('[data-bloco-pedidos]');
         if (pedidosNovos) {
            pedidosNovos.parentNode.removeChild(pedidosNovos);
            if (pedidosNaPagina) pedidosNaPagina.parentNode.replaceChild(pedidosNovos, pedidosNaPagina);
         }
         caixa.innerHTML = nova.innerHTML;
         if (window.empilharTabelas) window.empilharTabelas(caixa);  // no celular, a lista volta a ser cartões
         novas.forEach(function (linha) {
            var naPagina = caixa.querySelector('[data-chamado="' + numeroDa(linha) + '"]');
            if (naPagina) naPagina.classList.add('linha-nova');
            maiorVisto = Math.max(maiorVisto, numeroDa(linha));
         });
         var chegaram = Math.max(novas.length, abertosAgora - abertosAntes);
         abertosAntes = abertosAgora;
         if (chegaram > 0 && aviso) {
            naoVistos += chegaram;
            aviso.textContent = naoVistos === 1 ? 'Chegou 1 chamado novo.' : 'Chegaram ' + naoVistos + ' chamados novos.';
            aviso.hidden = false;
         }
      }).catch(function (erro) {
         situacaoDaConexao(erro && erro.message === 'sessao'
            ? 'Sua sessão terminou: recarregue a página para continuar acompanhando.'
            : 'Sem conexão com o sistema. Tentando de novo em instantes…');
      });
   }

   document.addEventListener('chamados:verificados', atualizar);
   // Sem o aviso global na página (não deveria acontecer), o painel busca sozinho
   if (!document.querySelector('script[src*="chamados_alerta.js"]')) {
      setInterval(atualizar, INTERVALO);
      document.addEventListener('visibilitychange', function () {
         if (document.visibilityState === 'visible') atualizar();
      });
   }
   if (aviso) {
      aviso.addEventListener('click', function () {
         aviso.hidden = true;
         naoVistos = 0;
      });
   }
})();
