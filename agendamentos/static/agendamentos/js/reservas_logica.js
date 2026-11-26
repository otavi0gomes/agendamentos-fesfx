// Lógica da página Reservas sem depender da página ("Carregar mais", ações em lote, atalhos e
// janela de edição), para poder ser testada fora do navegador (node --test tests_js/reservas.test.js).
(function (raiz, fabrica) {
   'use strict';
   if (typeof module === 'object' && module.exports) module.exports = fabrica();
   else raiz.ReservasLogica = fabrica();
})(typeof self !== 'undefined' ? self : this, function () {
   'use strict';

   // Endereço com um parâmetro a mais (ex.: parcial=lista), mantendo os que já existem
   function comParametro(endereco, base, nome, valor) {
      var url = new URL(endereco, base);
      url.searchParams.set(nome, valor);
      return url.pathname + url.search;
   }

   // "Carregar mais": cada dia novo entra na lista; o dia que já está na tela recebe os itens novos
   function planoDeJuncao(diasNaTela, diasNovos) {
      return diasNovos.map(function (dia) {
         return { dia: dia, acao: diasNaTela.indexOf(dia) === -1 ? 'acrescentar' : 'juntar' };
      });
   }

   // Ações em lote: cada caixa marcada vale uma reserva, ou a série inteira ("12,13,14")
   function totalReservas(valores) {
      return valores.reduce(function (soma, valor) {
         return soma + String(valor).split(',').filter(function (n) { return n.trim() !== ''; }).length;
      }, 0);
   }

   function textoContagem(total) {
      return total + (total === 1 ? ' reserva marcada' : ' reservas marcadas');
   }

   function textoConfirmacao(acao, total, nome) {
      var reservas = total + (total === 1 ? ' reserva' : ' reservas');
      if (acao === 'excluir') {
         return 'Cancelar o horário de ' + reservas + '? Os professores recebem um aviso, e dá para desfazer por alguns minutos.';
      }
      return 'Passar ' + reservas + ' para ' + nome + '? As que já aconteceram ficam como estão.';
   }

   // Atalhos: "/" vai para a busca e "N" abre a nova reserva, mas não enquanto se digita ou com janela aberta
   function acaoDoAtalho(tecla) {
      if (tecla.ctrl || tecla.meta || tecla.alt || tecla.digitando || tecla.modalAberto) return null;
      if (tecla.key === '/') return 'busca';
      if (tecla.key === 'n' || tecla.key === 'N') return 'nova';
      return null;
   }

   // Janela de edição: o que fazer com a resposta do servidor ao salvar
   function respostaDaJanela(cabecalhoJanela, dados) {
      if (cabecalhoJanela === '1') return 'mostrar-erros';   // voltou o formulário com os campos marcados
      if (dados && dados.ok) return 'recarregar';           // salvou
      return 'erro';                                        // recusado (ex.: modo "Ver como")
   }

   return {
      comParametro: comParametro,
      planoDeJuncao: planoDeJuncao,
      totalReservas: totalReservas,
      textoContagem: textoContagem,
      textoConfirmacao: textoConfirmacao,
      acaoDoAtalho: acaoDoAtalho,
      respostaDaJanela: respostaDaJanela,
   };
});
