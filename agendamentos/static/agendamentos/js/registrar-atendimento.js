// Registrar atendimento: sugestões de problema e de solução conforme o equipamento escolhido (botões com ícone)
// e os atalhos de horário ("Agora", "Há 15 min"...). Um toque numa sugestão acrescenta a frase no campo
// (dá para tocar em mais de uma e escrever junto).
(function () {
   'use strict';

   // Atalhos de horário: preenchem "Quando foi" com a hora de agora menos os minutos do botão
   document.querySelectorAll('[data-quando-para]').forEach(function (grupo) {
      var campo = document.getElementById(grupo.getAttribute('data-quando-para'));
      if (!campo) return;
      grupo.addEventListener('click', function (evento) {
         var botao = evento.target.closest('[data-minutos]');
         if (!botao) return;
         var d = new Date(Date.now() - Number(botao.getAttribute('data-minutos')) * 60000);
         function dois(n) { return String(n).padStart(2, '0'); }
         campo.value = d.getFullYear() + '-' + dois(d.getMonth() + 1) + '-' + dois(d.getDate()) + 'T' + dois(d.getHours()) + ':' + dois(d.getMinutes());
         campo.dispatchEvent(new Event('change', { bubbles: true }));
      });
   });

   var fonte = document.getElementById('sugestoes-atendimento');
   var opcoes = document.querySelectorAll('input[name="tipo"]');
   if (!fonte || !opcoes.length) return;
   var dados = JSON.parse(fonte.textContent);
   var grupos = document.querySelectorAll('[data-sugestoes]');

   function tipoEscolhido() {
      var marcado = document.querySelector('input[name="tipo"]:checked');
      return marcado ? marcado.value : '';
   }

   function acrescentar(campo, frase) {
      var atual = campo.value.trim();
      if (atual.toLowerCase().indexOf(frase.toLowerCase()) !== -1) return;
      if (!atual) {
         campo.value = frase;
      } else {
         campo.value = atual + (/[.!?;]$/.test(atual) ? ' ' : '. ') + frase;
      }
      campo.dispatchEvent(new Event('input', { bubbles: true }));
   }

   function desenhar() {
      var tipo = tipoEscolhido();
      grupos.forEach(function (grupo) {
         var campo = document.getElementById(grupo.getAttribute('data-campo'));
         var frases = tipo ? (dados[grupo.getAttribute('data-sugestoes')] || {})[tipo] || [] : [];
         grupo.textContent = '';
         grupo.hidden = !frases.length || !campo;
         frases.forEach(function (frase) {
            var botao = document.createElement('button');
            botao.type = 'button';
            botao.className = 'sugestao';
            botao.textContent = frase;
            botao.addEventListener('click', function () {
               acrescentar(campo, frase);
               campo.focus();
            });
            grupo.appendChild(botao);
         });
      });
   }

   opcoes.forEach(function (opcao) { opcao.addEventListener('change', desenhar); });
   desenhar();
})();
