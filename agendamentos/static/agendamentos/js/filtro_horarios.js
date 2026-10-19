(function($) {
   'use strict';
   $(document).ready(function() {
      const $turnoField = $('#id_turno');
      const $horarioField = $('#id_horario');

      function filtrar() {
         const valor = $turnoField.val(); 
         if (!valor) return;

         // Converte 'MATUTINO' em 'Matutino' para bater com o label do optgroup
         const labelAlvo = valor.charAt(0).toUpperCase() + valor.slice(1).toLowerCase();
         
         // 1. Esconde e aplica transição suave
         $horarioField.find('optgroup, option').hide().css('opacity', 0);
         
         // 2. Mostra o grupo correto
         const $grupoAtivo = $horarioField.find(`optgroup[label="${labelAlvo}"]`);
         $grupoAtivo.show().css('opacity', 1);
         $grupoAtivo.find('option').show().css('opacity', 1);

         // 3. Mantém a opção vazia visível (opcional, já que queremos o padrão)
         $horarioField.find('option[value=""]').show();

         // 4. LÓGICA DE SELEÇÃO PADRÃO APLICADA AQUI:
         const valorAtual = $horarioField.val();
         const ehValidoNoGrupo = $grupoAtivo.find(`option[value="${valorAtual}"]`).length > 0;

         // Se o valor atual for inválido para o turno OU se estiver vazio (os tracinhos)
         if (!ehValidoNoGrupo || valorAtual === "") {
            // Pega o valor da primeira opção real dentro do grupo ativo
            const primeiroHorarioValido = $grupoAtivo.find('option').first().val();
            if (primeiroHorarioValido) {
               $horarioField.val(primeiroHorarioValido);
            }
         }
      }

      // Feedback visual ao mudar o turno
      $turnoField.on('change', function() {
         $horarioField.css('transform', 'scale(1.02)');
         setTimeout(() => $horarioField.css('transform', 'scale(1)'), 200);
         filtrar();
      });

      // Executa ao carregar a página
      filtrar();
   });
})(django.jQuery || jQuery);