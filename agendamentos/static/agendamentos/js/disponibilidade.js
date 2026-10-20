// Disponibilidade: trocar a data ou o ambiente já atualiza a grade.
(function () {
   'use strict';
   document.querySelectorAll('[data-enviar-ao-mudar]').forEach(function (campo) {
      campo.addEventListener('change', function () {
         if (campo.form) campo.form.submit();
      });
   });
})();
