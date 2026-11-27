// Painel para a TV: recarrega a cada minuto (pega reservas novas e a mudança de dia), entra em tela cheia,
// mostra quanto da aula de agora já passou e esconde os botões quando o mouse fica parado.
(function () {
   'use strict';
   setInterval(function () { window.location.reload(); }, 60000);
   // Altura do topo (preso na tela): os nomes dos ambientes ficam presos logo abaixo dele
   var topo = document.querySelector('.painel-topo');
   function medirTopo() {
      if (topo) document.documentElement.style.setProperty('--tv-topo-altura', topo.offsetHeight + 'px');
   }
   medirTopo();
   window.addEventListener('resize', medirTopo);
   if (document.fonts && document.fonts.ready) document.fonts.ready.then(medirTopo);

   // Na TV, o horário de agora fica à vista (a manhã que já passou não ocupa a tela da tarde)
   var agora = document.querySelector('.painel-agora');
   if (agora) agora.scrollIntoView({ block: 'center' });

   // Barra do horário de agora: de 0 (começou) a 100 (acabou)
   var momento = document.querySelector('[data-momento]');
   var barra = momento && momento.querySelector('.painel-progresso');
   function minutos(texto) {
      var partes = (texto || '').split(':');
      return Number(partes[0]) * 60 + Number(partes[1]);
   }
   function atualizarBarra() {
      if (!barra || barra.hidden) return;
      var data = new Date();
      var agoraMin = data.getHours() * 60 + data.getMinutes() + data.getSeconds() / 60;
      var inicio = minutos(momento.dataset.inicio), fim = minutos(momento.dataset.fim);
      var parte = fim > inicio ? (agoraMin - inicio) / (fim - inicio) : 0;
      barra.value = Math.round(Math.max(0, Math.min(1, parte)) * 100);
   }
   atualizarBarra();
   setInterval(atualizarBarra, 15000);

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

   // Botões escondidos com o mouse parado (na TV ninguém mexe); voltam ao mexer ou tocar
   var espera = null;
   function mostrarBotoes() {
      document.body.classList.remove('painel-quieto');
      clearTimeout(espera);
      espera = setTimeout(function () { document.body.classList.add('painel-quieto'); }, 4000);
   }
   ['mousemove', 'keydown', 'touchstart'].forEach(function (evento) {
      document.addEventListener(evento, mostrarBotoes, { passive: true });
   });
   mostrarBotoes();
})();
