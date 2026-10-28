// Regras de data e horário usadas pelas telas (sem depender da página),
// para poderem ser testadas também fora do navegador (node --test).
(function (raiz, fabrica) {
   'use strict';
   if (typeof module === 'object' && module.exports) module.exports = fabrica();
   else raiz.Regras = fabrica();
})(typeof self !== 'undefined' ? self : this, function () {
   'use strict';

   function doisDigitos(n) { return String(n).padStart(2, '0'); }

   // 'AAAA-MM-DD' de um dia (mês começa em 0, como no Date do JavaScript)
   function chaveDia(ano, mes, dia) {
      return ano + '-' + doisDigitos(mes + 1) + '-' + doisDigitos(dia);
   }

   // 'AAAA-MM' do mês
   function chaveMes(ano, mes) {
      return ano + '-' + doisDigitos(mes + 1);
   }

   // Por que a escola está fechada no dia, ou null.
   // fechados: dias da semana sem aula (0 = domingo); semAula: {AAAA-MM-DD: descrição}
   function motivoFechado(ano, mes, dia, fechados, semAula) {
      var chave = chaveDia(ano, mes, dia);
      if (semAula && semAula[chave]) return semAula[chave];
      if (fechados && fechados.indexOf(new Date(ano, mes, dia).getDay()) !== -1) return 'Fechado';
      return null;
   }

   // Hoje, o horário já não aceita reserva? Fecha quando a aula começa (bloquearAoIniciar) ou
   // quando faltam minutosAntesDoFim (15) para terminar. relogio = {hoje: 'AAAA-MM-DD', minutos, ...}
   // do servidor no carregamento; minutosPassados = quanto tempo a página ficou aberta.
   function horarioEncerrado(item, dataEscolhida, relogio, minutosPassados) {
      if (!relogio || dataEscolhida !== relogio.hoje) return false;
      var agora = relogio.minutos + Math.floor(minutosPassados || 0);
      var limite;
      if (relogio.bloquearAoIniciar && item.inicio !== undefined) {
         limite = item.inicio;
      } else {
         limite = item.fim - (relogio.minutosAntesDoFim || 0);
         if (item.inicio !== undefined) limite = Math.max(limite, item.inicio);
      }
      return limite <= agora;
   }

   return {
      chaveDia: chaveDia,
      chaveMes: chaveMes,
      motivoFechado: motivoFechado,
      horarioEncerrado: horarioEncerrado,
   };
});
