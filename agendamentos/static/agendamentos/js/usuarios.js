// Tela de grupos: filtra a lista de caixas de seleção (membros) pelo texto digitado.
(function () {
   'use strict';
   document.querySelectorAll('[data-filtrar-caixas]').forEach(function (campo) {
      var lista = document.getElementById(campo.dataset.filtrarCaixas);
      if (!lista) return;
      var normalizar = function (texto) {
         return texto.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
      };
      campo.addEventListener('input', function () {
         var termo = normalizar(campo.value.trim());
         lista.querySelectorAll('label').forEach(function (rotulo) {
            rotulo.hidden = termo !== '' && normalizar(rotulo.textContent).indexOf(termo) === -1;
         });
      });
   });
})();
