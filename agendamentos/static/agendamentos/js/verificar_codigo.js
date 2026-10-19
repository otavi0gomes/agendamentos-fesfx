// Tela do código de acesso: libera o botão "Reenviar" quando a espera acaba.
(function () {
   'use strict';
   var form = document.querySelector('[data-reenviar]');
   if (!form) return;
   var botao = form.querySelector('button');
   var restante = parseInt(form.dataset.espera, 10) || 0;
   if (restante <= 0) return;

   var contagem = form.querySelector('[data-contagem]');
   var intervalo = setInterval(function () {
      restante -= 1;
      if (contagem) contagem.textContent = restante;
      if (restante <= 0) {
         clearInterval(intervalo);
         botao.disabled = false;
         botao.textContent = 'Reenviar código';
      }
   }, 1000);
})();
