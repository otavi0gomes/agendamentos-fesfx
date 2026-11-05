// Página Reservas: "Carregar mais", ações em lote (administrador) e atalhos de teclado.
// As decisões ficam em reservas_logica.js (testadas com node --test); aqui só a ligação com a página.
(function () {
   'use strict';
   var L = window.ReservasLogica;
   if (!L) return;

   // ----- Carregar mais: busca a próxima página e junta à lista (o mesmo dia continua no mesmo grupo) -----
   // A lista pode ser trocada pela busca (sem recarregar), então os elementos são procurados no clique
   document.addEventListener('click', function (evento) {
      var botaoMais = evento.target.closest && evento.target.closest('[data-carregar-mais]');
      var lista = document.querySelector('[data-lista-reservas]');
      var mostrando = document.querySelector('[data-mostrando]');
      if (!botaoMais || !lista) return;
      {
         evento.preventDefault();
         var endereco = L.comParametro(botaoMais.getAttribute('href'), window.location.href, 'parcial', 'lista');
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
               var novos = Array.prototype.slice.call(pedaco.querySelectorAll('.dia-reservas'));
               var naTela = Array.prototype.map.call(lista.querySelectorAll('.dia-reservas'), function (d) { return d.dataset.dia; });
               L.planoDeJuncao(naTela, novos.map(function (d) { return d.dataset.dia; })).forEach(function (passo, i) {
                  if (passo.acao === 'acrescentar') { lista.appendChild(novos[i]); return; }
                  var destino = lista.querySelector('.dia-reservas[data-dia="' + passo.dia + '"] [data-itens]');
                  novos[i].querySelectorAll('[data-itens] > *').forEach(function (item) { destino.appendChild(item); });
               });
               var proxima = pedaco.querySelector('[data-proxima-pagina]');
               var urlProxima = proxima && proxima.dataset.proximaPagina;
               if (mostrando) mostrando.textContent = lista.querySelectorAll('[data-itens] > *').length;
               if (urlProxima) {
                  botaoMais.setAttribute('href', urlProxima);
                  botaoMais.textContent = 'Carregar mais';
                  botaoMais.removeAttribute('aria-busy');
               } else {
                  botaoMais.parentNode.remove();
               }
            })
            .catch(function () { window.location.href = botaoMais.href; });
      }
   });

   // ----- Sugestões ao digitar na busca: as turmas (do formulário de reserva) e os ambientes (do filtro) -----
   var sugestoes = document.getElementById('sugestoes-busca');
   if (sugestoes) {
      var vistos = {};
      var sugerir = function (valor, dica) {
         if (!valor || vistos[valor]) return;
         vistos[valor] = true;
         var opcao = document.createElement('option');
         opcao.value = valor;
         if (dica) opcao.label = dica;
         sugestoes.appendChild(opcao);
      };
      var dadosTurmas = document.getElementById('turmas-dados');
      if (dadosTurmas) {
         JSON.parse(dadosTurmas.textContent).forEach(function (grupo) {
            grupo.turmas.forEach(function (turma) { sugerir(turma.rotulo, grupo.nome); });
         });
      }
      document.querySelectorAll('[name=ambiente_filtro] option').forEach(function (opcao) {
         if (opcao.value) sugerir(opcao.textContent.trim(), 'Ambiente');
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
      var total = function () {
         return L.totalReservas(marcadas().map(function (caixa) { return caixa.value; }));
      };
      var atualizar = function () {
         barra.hidden = total() === 0;
         contagem.textContent = L.textoContagem(total());
      };
      document.addEventListener('change', function (evento) {
         if (evento.target.matches('[data-lote-caixa]')) atualizar();
      });
      // A busca trocou a lista: as reservas marcadas que sumiram deixam de contar
      document.addEventListener('resultados-atualizados', atualizar);
      barra.querySelector('[data-lote-limpar]').addEventListener('click', function () {
         marcadas().forEach(function (caixa) { caixa.checked = false; });
         atualizar();
      });
      barra.querySelectorAll('[data-lote]').forEach(function (botao) {
         botao.addEventListener('click', function () {
            var nome = para.options[para.selectedIndex] ? para.options[para.selectedIndex].text : '';
            campoAcao.value = botao.dataset.lote;
            modalLote.querySelector('[data-lote-texto]').textContent = L.textoConfirmacao(botao.dataset.lote, total(), nome);
            window.Agenda.abrirModal(modalLote);
         });
      });
      modalLote.querySelector('[data-lote-confirmar]').addEventListener('click', function () { barra.submit(); });
      atualizar();
   }

   // ----- Atalhos: N abre a nova reserva, / vai para a busca -----
   document.addEventListener('keydown', function (evento) {
      var acao = L.acaoDoAtalho({
         key: evento.key, ctrl: evento.ctrlKey, meta: evento.metaKey, alt: evento.altKey,
         digitando: !!(evento.target.closest && evento.target.closest('input, textarea, select, [contenteditable]')),
         modalAberto: !!document.querySelector('.modal.aberto'),
      });
      if (acao === 'busca') {
         var busca = document.getElementById('busca');
         if (busca) { evento.preventDefault(); busca.focus(); busca.select(); }
      } else if (acao === 'nova') {
         var nova = document.getElementById('modal-novo');
         if (nova) { evento.preventDefault(); window.Agenda.abrirModal(nova); }
      }
   });
   // ----- Card Hoje: "Ver todos os turnos" / "Só o turno atual" -----
   document.addEventListener('click', function (evento) {
      var botao = evento.target.closest('[data-alternar-turnos]');
      if (!botao) return;
      var card = botao.closest('.card-hoje');
      var todos = card.classList.toggle('todos-turnos');
      botao.setAttribute('aria-expanded', todos ? 'true' : 'false');
      botao.textContent = todos ? 'Só o turno atual' : 'Ver todos os turnos';
   });
})();
