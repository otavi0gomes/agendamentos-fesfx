// Escolha das turmas do professor (primeiro acesso e Meu perfil → Minhas turmas):
// a barra de baixo mostra quantas turmas estão marcadas e avisa quando falta marcar alguma.
(function () {
   'use strict';
   document.querySelectorAll('[data-escolha-turmas]').forEach(function (form) {
      var contagem = form.querySelector('[data-contagem-turmas]');
      if (!contagem) return;
      function atualizar() {
         var total = form.querySelectorAll('input[name="turmas"]:checked').length;
         contagem.textContent = total === 0 ? 'Nenhuma turma marcada'
            : total === 1 ? '1 turma marcada' : total + ' turmas marcadas';
         contagem.classList.toggle('texto-perigo', total === 0);
      }
      // "todas" do segmento marca as caixas por script (sem evento "change" em cada uma)
      form.addEventListener('change', function () { window.requestAnimationFrame(atualizar); });
      atualizar();
   });
})();
