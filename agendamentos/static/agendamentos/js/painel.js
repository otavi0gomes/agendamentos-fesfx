// Painel para a TV: recarrega a cada minuto (pega reservas novas e a mudança de dia) e entra em tela cheia.
(function () {
   'use strict';
   setInterval(function () { window.location.reload(); }, 60000);
   // Na TV, o horário de agora fica à vista (a manhã que já passou não ocupa a tela da tarde)
   var agora = document.querySelector('.painel-agora');
   if (agora) agora.scrollIntoView({ block: 'center' });
   // "Voltar": sai da tela cheia antes de ir para a Agenda
   var sair = document.querySelector('[data-sair-painel]');
   if (sair) sair.addEventListener('click', function () {
      if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen();
   });
   var botao = document.querySelector('[data-tela-cheia]');
   if (botao && document.documentElement.requestFullscreen) {
      botao.addEventListener('click', function () {
         if (document.fullscreenElement) document.exitFullscreen();
         else document.documentElement.requestFullscreen();
      });
      document.addEventListener('fullscreenchange', function () {
         botao.textContent = document.fullscreenElement ? 'Sair da tela cheia' : 'Tela cheia';
      });
   } else if (botao) {
      botao.hidden = true;
   }
})();
