// Painel de controle (chamados das salas): busca o resumo, a tabela e o card das reservas para aprovação
// de novo e troca na página, sem recarregar. Chamado novo ganha destaque e o aviso "Chegou 1 chamado novo".
// O som, a notificação do computador e o número do menu ficam com chamados_alerta.js, que roda em todas
// as páginas e consulta o sistema a cada 20 segundos; logo depois de cada consulta dele, o painel
// atualiza a lista (um pedido de cada vez). Com a aba escondida, o painel não busca.
(function () {
   'use strict';
   var caixa = document.querySelector('[data-painel-ao-vivo]');
   if (!caixa) return;
   var aviso = document.querySelector('[data-aviso-novo]');
   var INTERVALO = 20000;
   var naoVistos = 0;

   function linhas(raiz) {
      return Array.prototype.slice.call(raiz.querySelectorAll('[data-chamado]'));
   }
   function numeroDa(linha) {
      return parseInt(linha.getAttribute('data-chamado'), 10) || 0;
   }
   function abertos(raiz) {
      var resumo = raiz.querySelector('[data-abertos]');
      return resumo ? parseInt(resumo.getAttribute('data-abertos'), 10) || 0 : 0;
   }

   var maiorVisto = linhas(caixa).map(numeroDa).reduce(function (a, b) { return Math.max(a, b); }, 0);
   var abertosAntes = abertos(caixa);

   function situacaoDaConexao(texto) {
      var rodape = caixa.querySelector('.painel-atualizado');
      if (rodape) rodape.textContent = texto;
   }

   var editando = false;  // com o campo "Resolver" aberto numa linha, a lista não é trocada (o texto se perderia)
   var semAviso = false;  // depois de uma ação da própria pessoa (assumir, devolver), a contagem muda sem chamado novo
   function atualizar() {
      if (document.visibilityState === 'hidden' || editando) return;
      fetch(caixa.getAttribute('data-url') + window.location.search, {
         headers: { 'X-Painel-Parcial': '1' }, credentials: 'same-origin',
      }).then(function (resposta) {
         // Sessão expirada: a resposta é a página de entrar, que não pode ir para dentro do painel
         if (!resposta.ok || resposta.redirected) throw new Error(resposta.redirected ? 'sessao' : 'erro');
         return resposta.text();
      }).then(function (html) {
         var nova = document.createElement('div');
         // HTML do próprio sistema (o Django já escapou os textos digitados)
         nova.innerHTML = html;
         var novas = linhas(nova).filter(function (linha) { return numeroDa(linha) > maiorVisto; });
         var abertosAgora = abertos(nova);
         // O card das reservas para aprovação fica acima dos chamados: vem na mesma resposta e é trocado lá
         var pedidosNovos = nova.querySelector('[data-bloco-pedidos]');
         var pedidosNaPagina = document.querySelector('[data-bloco-pedidos]');
         if (pedidosNovos) {
            pedidosNovos.parentNode.removeChild(pedidosNovos);
            if (pedidosNaPagina) pedidosNaPagina.parentNode.replaceChild(pedidosNovos, pedidosNaPagina);
         }
         caixa.innerHTML = nova.innerHTML;
         if (window.empilharTabelas) window.empilharTabelas(caixa);  // no celular, a lista volta a ser cartões
         novas.forEach(function (linha) {
            var naPagina = caixa.querySelector('[data-chamado="' + numeroDa(linha) + '"]');
            if (naPagina) naPagina.classList.add('linha-nova');
            maiorVisto = Math.max(maiorVisto, numeroDa(linha));
         });
         var chegaram = semAviso ? 0 : Math.max(novas.length, abertosAgora - abertosAntes);
         semAviso = false;
         abertosAntes = abertosAgora;
         if (chegaram > 0 && aviso) {
            naoVistos += chegaram;
            aviso.textContent = naoVistos === 1 ? 'Chegou 1 chamado novo.' : 'Chegaram ' + naoVistos + ' chamados novos.';
            aviso.hidden = false;
         }
      }).catch(function (erro) {
         situacaoDaConexao(erro && erro.message === 'sessao'
            ? 'Sua sessão terminou: recarregue a página para continuar acompanhando.'
            : 'Sem conexão com o sistema. Tentando de novo em instantes…');
      });
   }

   document.addEventListener('chamados:verificados', atualizar);
   // Sem o aviso global na página (não deveria acontecer), o painel busca sozinho
   if (!document.querySelector('script[src*="chamados_alerta.js"]')) {
      setInterval(atualizar, INTERVALO);
      document.addEventListener('visibilitychange', function () {
         if (document.visibilityState === 'visible') atualizar();
      });
   }
   if (aviso) {
      aviso.addEventListener('click', function () {
         aviso.hidden = true;
         naoVistos = 0;
      });
   }
   // ----- Filtro que responde sozinho, indicadores que filtram e ações na linha (11/12/2026) -----
   var form = document.querySelector('[data-filtro-painel]');
   var limpar = document.querySelector('[data-limpar-filtro]');
   document.querySelectorAll('[data-so-sem-js]').forEach(function (el) { el.hidden = true; });

   function avisar(texto, tipo) {
      if (texto && window.Agenda && window.Agenda.avisar) window.Agenda.avisar(texto, tipo || 'success');
   }
   // O endereço guarda o filtro (recarregar mostra o mesmo); a lista é buscada de novo sem recarregar a página
   function irPara(url) {
      history.replaceState(null, '', url);
      var parametros = new URL(url, location.href).searchParams;
      if (form) {
         form.querySelectorAll('select').forEach(function (campo) {
            var valor = parametros.get(campo.name);
            campo.value = valor === null ? (campo.name === 'situacao' ? 'abertos' : '') : valor;
         });
      }
      var ativo = Array.from(parametros.keys()).some(function (chave) {
         var valor = parametros.get(chave);
         return chave !== 'page' && valor && !(chave === 'situacao' && valor === 'abertos');
      });
      if (limpar) limpar.hidden = !ativo;
      atualizar();
   }
   if (form) {
      function doFormulario() {
         var parametros = new URLSearchParams();
         new FormData(form).forEach(function (valor, nome) { if (String(valor) !== '') parametros.append(nome, valor); });
         var texto = parametros.toString();
         return location.pathname + (texto ? '?' + texto : '');
      }
      form.addEventListener('change', function () { irPara(doFormulario()); });
      form.addEventListener('submit', function (evento) { evento.preventDefault(); irPara(doFormulario()); });
   }
   if (limpar) limpar.addEventListener('click', function (evento) { evento.preventDefault(); irPara(location.pathname); });
   // Os números do topo e os links "Ver todos" filtram no lugar
   caixa.addEventListener('click', function (evento) {
      var link = evento.target.closest('a[data-estado]');
      if (!link || evento.ctrlKey || evento.metaKey || evento.shiftKey) return;
      evento.preventDefault();
      irPara(link.href);
   });

   // Assumir e Resolver na linha, com o mesmo envio da ficha do chamado (resposta em JSON)
   var token = document.querySelector('input[name=csrfmiddlewaretoken]');
   function enviar(url, acao, texto) {
      var dados = new FormData();
      dados.append('acao', acao);
      if (texto) dados.append('texto', texto);
      return fetch(url, {
         method: 'POST', body: dados, credentials: 'same-origin',
         headers: { 'X-CSRFToken': token ? token.value : '', 'X-Requested-With': 'XMLHttpRequest' },
      }).then(function (r) { return r.json().catch(function () { return { ok: false, erro: 'Não deu para salvar. Tente de novo.' }; }); })
        .catch(function () { return { ok: false, erro: 'Sem conexão com o sistema. Tente de novo.' }; });
   }
   var desfazer = [];  // Ctrl+Z: [{url, acao, texto}]
   function feito(j, volta) {
      if (!j.ok) { avisar(j.erro || 'Não deu para salvar.', 'error'); return false; }
      desfazer.push(volta);
      if (desfazer.length > 20) desfazer.shift();
      avisar((j.mensagem || 'Pronto.') + ' Ctrl+Z desfaz.');
      editando = false;
      semAviso = true;
      atualizar();
      return true;
   }
   function abrirResolver(botao) {
      var celula = botao.closest('td');
      var url = botao.dataset.url;
      var antes = celula.innerHTML;
      editando = true;
      celula.innerHTML = '';
      var caixaResolver = document.createElement('div');
      caixaResolver.className = 'cc-resolver';
      var campo = document.createElement('input');
      campo.type = 'text';
      campo.maxLength = 1000;
      campo.placeholder = 'O que foi feito?';
      campo.setAttribute('aria-label', 'Solução');
      var salvar = document.createElement('button');
      salvar.type = 'button';
      salvar.className = 'botao botao-pequeno botao-primario';
      salvar.textContent = 'Resolver';
      var cancelar = document.createElement('button');
      cancelar.type = 'button';
      cancelar.className = 'botao botao-pequeno';
      cancelar.textContent = '✕';
      cancelar.setAttribute('aria-label', 'Cancelar');
      caixaResolver.append(campo, salvar, cancelar);
      celula.appendChild(caixaResolver);
      campo.focus();
      function fechar() { celula.innerHTML = antes; editando = false; }
      function confirmar() {
         var texto = campo.value.trim();
         if (!texto) { avisar('Escreva a solução.', 'warning'); campo.focus(); return; }
         salvar.disabled = true;
         enviar(url, 'resolver', texto).then(function (j) {
            salvar.disabled = false;
            feito(j, { url: url, acao: 'reabrir', texto: 'Resolução desfeita (Ctrl+Z no Painel).' });
         });
      }
      salvar.addEventListener('click', confirmar);
      cancelar.addEventListener('click', fechar);
      campo.addEventListener('keydown', function (e) {
         if (e.key === 'Enter') { e.preventDefault(); confirmar(); }
         else if (e.key === 'Escape') { e.preventDefault(); fechar(); }
      });
   }
   caixa.addEventListener('click', function (evento) {
      var botao = evento.target.closest('[data-acao-chamado]');
      if (!botao) return;
      if (botao.dataset.acaoChamado === 'resolver') { abrirResolver(botao); return; }
      botao.disabled = true;
      enviar(botao.dataset.url, 'assumir').then(function (j) {
         botao.disabled = false;
         feito(j, { url: botao.dataset.url, acao: 'devolver' });
      });
   });
   document.addEventListener('keydown', function (e) {
      if (!(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey || (e.key !== 'z' && e.key !== 'Z')) return;
      var alvo = document.activeElement;
      if (alvo && (alvo.tagName === 'INPUT' || alvo.tagName === 'TEXTAREA' || alvo.tagName === 'SELECT')) return;
      var volta = desfazer.pop();
      if (!volta) return;
      e.preventDefault();
      enviar(volta.url, volta.acao, volta.texto).then(function (j) {
         if (!j.ok) { avisar(j.erro || 'Não deu para desfazer.', 'error'); return; }
         avisar('Desfeito: ' + (j.mensagem || 'pronto.'));
         semAviso = true;
         atualizar();
      });
   });
})();
