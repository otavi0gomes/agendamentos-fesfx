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
   // Lista própria, presa logo embaixo da caixa (a datalist do navegador abria fora do lugar)
   var busca = document.querySelector('[data-busca-sugestoes]');
   if (busca) {
      var itens = [], vistos = {};
      var sugerir = function (valor, dica) {
         if (!valor || vistos[valor]) return;
         vistos[valor] = true;
         itens.push({ valor: valor, dica: dica || '' });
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
      var simples = function (t) {
         return (t || '').trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
      };
      var lista = document.createElement('ul');
      lista.id = 'sugestoes-busca';
      lista.className = 'sugestoes-busca';
      lista.setAttribute('role', 'listbox');
      lista.hidden = true;
      document.body.appendChild(lista);
      var mostrados = [], ativo = -1;
      var posicionar = function () {
         if (lista.hidden) return;
         var r = busca.getBoundingClientRect();
         lista.style.setProperty('top', (r.bottom + window.scrollY + 4) + 'px');
         lista.style.setProperty('left', (r.left + window.scrollX) + 'px');
         lista.style.setProperty('width', r.width + 'px');
      };
      var fechar = function () {
         lista.hidden = true;
         ativo = -1;
         busca.setAttribute('aria-expanded', 'false');
         busca.removeAttribute('aria-activedescendant');
      };
      var abrir = function () {
         var q = simples(busca.value);
         if (!q) { fechar(); return; }
         var comeco = [], meio = [];
         itens.forEach(function (item) {
            var i = simples(item.valor).indexOf(q);
            if (i === 0) comeco.push(item); else if (i > 0) meio.push(item);
         });
         mostrados = comeco.concat(meio).slice(0, 8);
         if (!mostrados.length || (mostrados.length === 1 && simples(mostrados[0].valor) === q)) { fechar(); return; }
         lista.textContent = '';
         mostrados.forEach(function (item, i) {
            var li = document.createElement('li');
            li.id = 'sugestao-busca-' + i;
            li.setAttribute('role', 'option');
            li.dataset.indice = i;
            li.appendChild(document.createTextNode(item.valor));
            if (item.dica) {
               var dica = document.createElement('small');
               dica.textContent = item.dica;
               li.appendChild(dica);
            }
            lista.appendChild(li);
         });
         ativo = -1;
         lista.hidden = false;
         busca.setAttribute('aria-expanded', 'true');
         posicionar();
      };
      var marcar = function (i) {
         ativo = i;
         Array.prototype.forEach.call(lista.children, function (li, j) {
            li.classList.toggle('ativo', j === i);
            li.setAttribute('aria-selected', j === i ? 'true' : 'false');
         });
         if (lista.children[i]) {
            lista.children[i].scrollIntoView({ block: 'nearest' });
            busca.setAttribute('aria-activedescendant', lista.children[i].id);
         }
      };
      // Escolher: escreve na busca e avisa o filtro automático (base.js), que atualiza a lista
      var escolher = function (i) {
         if (!mostrados[i]) return;
         busca.value = mostrados[i].valor;
         fechar();
         busca.dispatchEvent(new Event('input', { bubbles: true }));
      };
      busca.addEventListener('input', function (e) { if (e.isTrusted) abrir(); });
      busca.addEventListener('keydown', function (e) {
         if (lista.hidden) return;
         var n = mostrados.length;
         if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            e.preventDefault();
            marcar(((ativo + (e.key === 'ArrowDown' ? 1 : -1)) % n + n) % n);
         } else if (e.key === 'Enter' && ativo >= 0) {
            e.preventDefault();
            escolher(ativo);
         } else if (e.key === 'Escape') {
            e.preventDefault();
            e.stopPropagation();
            fechar();
         }
      });
      busca.addEventListener('blur', function () { setTimeout(fechar, 150); });
      lista.addEventListener('mousedown', function (e) { e.preventDefault(); });  // a busca não perde o foco
      lista.addEventListener('click', function (e) {
         var li = e.target.closest('li');
         if (li) escolher(Number(li.dataset.indice));
      });
      window.addEventListener('resize', posicionar);
      window.addEventListener('scroll', posicionar, { passive: true });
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
