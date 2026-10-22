// Página Reservas: "Editar" abre a reserva numa janela aqui mesmo, em vez de ir para outra página.
// O formulário vem pronto do servidor (?parcial=1). Salvou: recarrega a lista. Deu erro: a janela
// mostra os campos com o problema. Se algo falhar, segue o link e abre a página de edição.
(function () {
   'use strict';
   var modal = document.getElementById('modal-editar');
   var caixa = modal && modal.querySelector('[data-conteudo-editar]');
   var L = window.ReservasLogica;
   if (!caixa || !window.FormAgendamento || !L) return;

   function mostrar(html) {
      caixa.innerHTML = html;
      var form = caixa.querySelector('form[data-form-editar]');
      if (!form) return;
      window.FormAgendamento.iniciar(form);
      form.addEventListener('submit', enviar);
   }

   function erroNaJanela(texto) {
      var aviso = caixa.querySelector('[data-erro-janela]');
      if (!aviso) { window.alert(texto); return; }
      aviso.querySelector('.mensagem-texto').textContent = texto;
      aviso.hidden = false;
   }

   function abrir(link) {
      var destino = link.href;
      fetch(L.comParametro(destino, window.location.href, 'parcial', '1'), { credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
         .then(function (r) {
            if (r.headers.get('X-Janela-Editar') !== '1') throw new Error('sem janela');
            return r.text();
         })
         .then(function (html) {
            mostrar(html);
            window.Agenda.abrirModal(modal);
         })
         .catch(function () { window.location.href = destino; });
   }

   function enviar(evento) {
      evento.preventDefault();
      var form = evento.target;
      var botao = form.querySelector('[type=submit]');
      if (botao) botao.disabled = true;
      fetch(form.action, {
         method: 'POST', body: new FormData(form), credentials: 'same-origin',
         headers: { 'X-Requested-With': 'XMLHttpRequest' },
      })
         .then(function (r) {
            var janela = r.headers.get('X-Janela-Editar');
            if (L.respostaDaJanela(janela, null) === 'mostrar-erros') {
               return r.text().then(function (html) { mostrar(html); });  // erro nos campos
            }
            return r.json().then(function (dados) {
               if (L.respostaDaJanela(janela, dados) === 'recarregar') { window.location.reload(); return; }
               erroNaJanela(dados.erro || 'Não foi possível salvar.');
            });
         })
         .catch(function () { erroNaJanela('Não foi possível salvar agora. Tente de novo.'); })
         .finally(function () { if (botao) botao.disabled = false; });
   }

   document.addEventListener('click', function (evento) {
      var link = evento.target.closest('a[data-editar-na-pagina]');
      if (!link || evento.ctrlKey || evento.metaKey || evento.shiftKey) return;  // Ctrl+clique abre em outra aba
      evento.preventDefault();
      abrir(link);
   });

   // Fechou a janela: some com o formulário (a próxima edição carrega de novo)
   modal.addEventListener('modal-fechado', function () { caixa.innerHTML = ''; });
})();
