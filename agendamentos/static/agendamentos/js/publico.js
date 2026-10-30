// Horários sem login (celular): filtro de turno, atualização sozinha e "Compartilhar"
(function () {
   'use strict';

   var CHAVE_TURNO = 'publico-turno';
   var ATUALIZAR_A_CADA = 3 * 60 * 1000;   // com a página aberta e visível
   var ATUALIZAR_AO_VOLTAR = 60 * 1000;    // ao voltar para a aba depois de 1 minuto fora
   var ultimaAtualizacao = Date.now();

   function lerTurno() {
      try { return localStorage.getItem(CHAVE_TURNO) || ''; } catch (e) { return ''; }
   }

   function guardarTurno(turno) {
      try { localStorage.setItem(CHAVE_TURNO, turno); } catch (e) { /* navegação privada */ }
   }

   // ----- Filtro de turno: mostra só as linhas do turno escolhido (lembrado neste celular) -----
   function aplicarTurno(turno) {
      var botoes = document.querySelectorAll('[data-filtro-turno]');
      var existe = Array.prototype.some.call(botoes, function (b) { return b.dataset.filtroTurno === turno; });
      if (!existe) turno = '';
      botoes.forEach(function (b) {
         var ativo = b.dataset.filtroTurno === turno;
         b.classList.toggle('ativo', ativo);
         b.setAttribute('aria-pressed', ativo ? 'true' : 'false');
      });
      var livres = 0;
      document.querySelectorAll('.publico-cartao').forEach(function (cartao) {
         var linhas = cartao.querySelectorAll('[data-turno]');
         var visiveis = 0;
         var doCartao = 0;
         linhas.forEach(function (linha) {
            var mostra = !turno || linha.dataset.turno === turno;
            linha.hidden = !mostra;
            if (mostra) { visiveis += 1; doCartao += Number(linha.dataset.livres || 0); }
         });
         livres += doCartao;
         // A contagem do cartão acompanha o turno escolhido
         var contagem = cartao.querySelector('[data-livres-cartao]');
         if (contagem && linhas.length) {
            contagem.textContent = doCartao ? doCartao + (doCartao > 1 ? ' livres' : ' livre') : 'Sem horários livres';
         }
         // Cartão sem nenhuma linha do turno (ex.: a manhã já passou) some
         cartao.hidden = linhas.length > 0 && visiveis === 0;
      });
      var aviso = document.querySelector('[data-sem-turno]');
      if (aviso) aviso.hidden = !turno || livres > 0;
   }

   document.addEventListener('click', function (e) {
      var botao = e.target.closest('[data-filtro-turno]');
      if (!botao) return;
      guardarTurno(botao.dataset.filtroTurno);
      aplicarTurno(botao.dataset.filtroTurno);
   });

   // ----- Dia escolhido sempre à vista na faixa de dias -----
   function mostrarDiaEscolhido() {
      var faixa = document.querySelector('.publico-dias');
      var escolhido = faixa && faixa.querySelector('.escolhido');
      if (escolhido) faixa.scrollLeft = escolhido.offsetLeft - (faixa.clientWidth - escolhido.offsetWidth) / 2;
   }

   // ----- Atualizar sozinha: troca só os pedaços da página, sem perder a rolagem -----
   function atualizar() {
      ultimaAtualizacao = Date.now();
      fetch(window.location.href, { headers: { 'X-Requested-With': 'fetch' }, credentials: 'same-origin' })
         .then(function (resposta) { return resposta.ok ? resposta.text() : Promise.reject(resposta.status); })
         .then(function (html) {
            var nova = new DOMParser().parseFromString(html, 'text/html');
            document.querySelectorAll('[data-atualizar-parte]').forEach(function (parte) {
               var substituta = nova.querySelector('[data-atualizar-parte="' + parte.dataset.atualizarParte + '"]');
               if (!substituta) return;
               var rolagem = parte.scrollLeft;
               parte.innerHTML = substituta.innerHTML;
               parte.scrollLeft = rolagem;
            });
            aplicarTurno(lerTurno());
         })
         .catch(function () { /* sem internet: tenta de novo na próxima vez */ });
   }

   setInterval(function () {
      if (document.visibilityState === 'visible') atualizar();
   }, ATUALIZAR_A_CADA);

   document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible' && Date.now() - ultimaAtualizacao > ATUALIZAR_AO_VOLTAR) atualizar();
   });

   // ----- Compartilhar: o menu do próprio celular; no computador, copia o link -----
   document.addEventListener('click', function (e) {
      var botao = e.target.closest('[data-compartilhar]');
      if (!botao) return;
      var dados = { title: botao.dataset.titulo || document.title, url: window.location.href };
      if (navigator.share) {
         navigator.share(dados).catch(function () { /* a pessoa fechou o menu */ });
         return;
      }
      var avisar = window.Agenda && window.Agenda.avisar;
      if (navigator.clipboard) {
         navigator.clipboard.writeText(dados.url).then(function () {
            if (avisar) avisar('Link copiado. Cole no grupo ou na conversa.', 'success');
         });
      }
   });

   aplicarTurno(lerTurno());
   mostrarDiaEscolhido();
})();
