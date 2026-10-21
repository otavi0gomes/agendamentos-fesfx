// Página Reservas: "Carregar mais", ações em lote (administrador) e atalhos de teclado.
(function () {
   'use strict';

   // ----- Carregar mais: busca a próxima página e junta à lista (o mesmo dia continua no mesmo grupo) -----
   var lista = document.querySelector('[data-lista-reservas]');
   var botaoMais = document.querySelector('[data-carregar-mais]');
   var mostrando = document.querySelector('[data-mostrando]');

   function contarItens() {
      return lista.querySelectorAll('[data-itens] > *').length;
   }

   if (lista && botaoMais) {
      botaoMais.addEventListener('click', function (evento) {
         evento.preventDefault();
         var endereco = new URL(botaoMais.href, window.location.href);
         endereco.searchParams.set('parcial', 'lista');
         botaoMais.setAttribute('aria-busy', 'true');
         botaoMais.textContent = 'Carregando…';
         fetch(endereco, { credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
            .then(function (r) {
               if (r.headers.get('X-Lista-Parcial') !== '1') throw new Error('sem lista');
               return r.text();
            })
            .then(function (html) {
               var pedaco = document.createElement('div');
               pedaco.innerHTML = html;
               pedaco.querySelectorAll('.dia-reservas').forEach(function (dia) {
                  var existente = lista.querySelector('.dia-reservas[data-dia="' + dia.dataset.dia + '"]');
                  if (existente) {
                     // Dia que já estava na lista: os itens novos entram nele
                     var destino = existente.querySelector('[data-itens]');
                     dia.querySelectorAll('[data-itens] > *').forEach(function (item) { destino.appendChild(item); });
                  } else {
                     lista.appendChild(dia);
                  }
               });
               var proxima = pedaco.querySelector('[data-proxima-pagina]');
               var urlProxima = proxima && proxima.dataset.proximaPagina;
               if (mostrando) mostrando.textContent = contarItens();
               if (urlProxima) {
                  var seguinte = new URL(urlProxima, window.location.href);
                  botaoMais.href = seguinte.pathname + seguinte.search;
                  botaoMais.textContent = 'Carregar mais';
                  botaoMais.removeAttribute('aria-busy');
               } else {
                  botaoMais.parentNode.remove();
               }
            })
            .catch(function () { window.location.href = botaoMais.href; });
      });
   }

   // ----- Ações em lote (só o administrador): marcar reservas e excluir ou passar para outro professor -----
   var barra = document.querySelector('[data-barra-lote]');
   var modalLote = document.getElementById('modal-lote');
   if (barra && modalLote) {
      var contagem = barra.querySelector('[data-lote-contagem]');
      var campoAcao = barra.querySelector('[data-lote-acao]');
      var para = barra.querySelector('[name=para]');

      var marcadas = function () {
         return Array.prototype.slice.call(document.querySelectorAll('[data-lote-caixa]:checked'));
      };
      // Uma série agrupada conta todas as reservas dela
      var totalReservas = function () {
         return marcadas().reduce(function (soma, caixa) { return soma + caixa.value.split(',').length; }, 0);
      };
      var atualizar = function () {
         var total = totalReservas();
         barra.hidden = total === 0;
         contagem.textContent = total + (total === 1 ? ' reserva marcada' : ' reservas marcadas');
      };
      document.addEventListener('change', function (evento) {
         if (evento.target.matches('[data-lote-caixa]')) atualizar();
      });
      barra.querySelector('[data-lote-limpar]').addEventListener('click', function () {
         marcadas().forEach(function (caixa) { caixa.checked = false; });
         atualizar();
      });
      barra.querySelectorAll('[data-lote]').forEach(function (botao) {
         botao.addEventListener('click', function () {
            var total = totalReservas();
            var nome = para.options[para.selectedIndex] ? para.options[para.selectedIndex].text : '';
            campoAcao.value = botao.dataset.lote;
            modalLote.querySelector('[data-lote-texto]').textContent = botao.dataset.lote === 'excluir'
               ? 'Excluir ' + total + (total === 1 ? ' reserva? ' : ' reservas? ') + 'Os professores recebem um aviso, e dá para desfazer por alguns minutos.'
               : 'Passar ' + total + (total === 1 ? ' reserva' : ' reservas') + ' para ' + nome + '? As que já aconteceram ficam como estão.';
            window.Agenda.abrirModal(modalLote);
         });
      });
      modalLote.querySelector('[data-lote-confirmar]').addEventListener('click', function () { barra.submit(); });
      atualizar();
   }

   // ----- Atalhos: N abre a nova reserva, / vai para a busca -----
   document.addEventListener('keydown', function (evento) {
      if (evento.ctrlKey || evento.metaKey || evento.altKey) return;
      var alvo = evento.target;
      var digitando = alvo.closest('input, textarea, select, [contenteditable]');
      if (digitando || document.querySelector('.modal.aberto')) return;
      if (evento.key === '/') {
         var busca = document.getElementById('busca');
         if (busca) { evento.preventDefault(); busca.focus(); busca.select(); }
      } else if (evento.key === 'n' || evento.key === 'N') {
         var nova = document.getElementById('modal-novo');
         if (nova) { evento.preventDefault(); window.Agenda.abrirModal(nova); }
      }
   });
})();
