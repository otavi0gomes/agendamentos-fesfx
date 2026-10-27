// Comportamentos comuns a todas as páginas: tema, relógio, menu, mensagens e janelas modais.
(function () {
   'use strict';

   // ----- Tema claro/escuro (a escolha fica salva neste navegador) -----
   function temaSalvo() {
      try { return localStorage.getItem('tema'); } catch (e) { return null; }
   }

   // Ícones desenhados com a cor do texto do botão (azul da paleta), em vez de emojis
   var ICONE_LUA = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">' +
      '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" fill="none" stroke="currentColor" ' +
      'stroke-width="2" stroke-linejoin="round"/></svg>';
   var ICONE_SOL = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">' +
      '<circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/>' +
      '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" ' +
      'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';

   function aplicarTema(tema) {
      document.documentElement.dataset.tema = tema;
      document.querySelectorAll('[data-alternar-tema]').forEach(function (botao) {
         botao.innerHTML = tema === 'escuro' ? ICONE_SOL : ICONE_LUA;
         botao.setAttribute('aria-label', tema === 'escuro' ? 'Usar tema claro' : 'Usar tema escuro');
         botao.title = tema === 'escuro' ? 'Usar tema claro' : 'Usar tema escuro';
      });
   }

   document.querySelectorAll('[data-alternar-tema]').forEach(function (botao) {
      botao.addEventListener('click', function () {
         var novo = document.documentElement.dataset.tema === 'escuro' ? 'claro' : 'escuro';
         // As cores mudam aos poucos só durante a troca (no carregamento não há transição)
         document.documentElement.classList.add('trocando-tema');
         setTimeout(function () { document.documentElement.classList.remove('trocando-tema'); }, 350);
         try { localStorage.setItem('tema', novo); } catch (e) { /* navegação privada */ }
         aplicarTema(novo);
         document.dispatchEvent(new CustomEvent('tema-alterado', { detail: novo }));
      });
   });
   aplicarTema(document.documentElement.dataset.tema || temaSalvo() || 'claro');

   // ----- Acessibilidade: alto contraste e tamanho da letra (guardados neste navegador) -----
   var raiz = document.documentElement;
   function guardar(chave, valor) {
      try { localStorage.setItem(chave, valor); } catch (e) { /* navegação privada: vale só nesta página */ }
   }
   function mostrarAcessibilidade() {
      var alto = raiz.dataset.contraste === 'alto';
      var letra = raiz.dataset.letra || 'normal';
      document.querySelectorAll('[data-alternar-contraste]').forEach(function (botao) {
         botao.setAttribute('aria-checked', alto ? 'true' : 'false');
      });
      document.querySelectorAll('[data-letra-opcao]').forEach(function (botao) {
         botao.setAttribute('aria-pressed', botao.getAttribute('data-letra-opcao') === letra ? 'true' : 'false');
      });
   }
   document.querySelectorAll('[data-alternar-contraste]').forEach(function (botao) {
      botao.addEventListener('click', function () {
         var alto = raiz.dataset.contraste !== 'alto';
         if (alto) raiz.dataset.contraste = 'alto'; else delete raiz.dataset.contraste;
         guardar('contraste', alto ? 'alto' : 'normal');
         mostrarAcessibilidade();
      });
   });
   document.querySelectorAll('[data-letra-opcao]').forEach(function (botao) {
      botao.addEventListener('click', function () {
         var letra = botao.getAttribute('data-letra-opcao');
         if (letra === 'normal') delete raiz.dataset.letra; else raiz.dataset.letra = letra;
         guardar('letra', letra);
         mostrarAcessibilidade();
      });
   });
   mostrarAcessibilidade();

   // ----- Relógio da barra superior -----
   var relogio = document.getElementById('relogio');
   function atualizarRelogio() {
      if (!relogio) return;
      var agora = new Date();
      relogio.textContent = String(agora.getHours()).padStart(2, '0') + ':' + String(agora.getMinutes()).padStart(2, '0');
   }
   atualizarRelogio();
   setInterval(atualizarRelogio, 15000);

   // ----- Menu no celular -----
   var botaoMenu = document.querySelector('[data-alternar-menu]');
   var menu = document.getElementById('menu-principal');
   if (botaoMenu && menu) {
      botaoMenu.addEventListener('click', function () {
         var aberto = menu.classList.toggle('aberto');
         botaoMenu.setAttribute('aria-expanded', String(aberto));
      });
   }

   // ----- Menu do usuário (perfil, administração, sair) -----
   var menuUsuario = document.querySelector('[data-menu-usuario]');
   if (menuUsuario) {
      var botaoUsuario = menuUsuario.querySelector('button[aria-haspopup]');
      var listaUsuario = menuUsuario.querySelector('.menu-usuario-lista');
      var itensUsuario = function () { return listaUsuario.querySelectorAll('a, button'); };

      var abrirMenuUsuario = function (focarPrimeiro) {
         listaUsuario.hidden = false;
         botaoUsuario.setAttribute('aria-expanded', 'true');
         if (focarPrimeiro) itensUsuario()[0].focus();
      };
      var fecharMenuUsuario = function (devolverFoco) {
         if (listaUsuario.hidden) return;
         listaUsuario.hidden = true;
         botaoUsuario.setAttribute('aria-expanded', 'false');
         if (devolverFoco) botaoUsuario.focus();
      };

      botaoUsuario.addEventListener('click', function () {
         if (listaUsuario.hidden) abrirMenuUsuario(false); else fecharMenuUsuario(false);
      });
      document.addEventListener('click', function (evento) {
         if (!menuUsuario.contains(evento.target)) fecharMenuUsuario(false);
      });
      // Esc fecha o menu mesmo com o foco fora dele (ex.: aberto com o mouse)
      document.addEventListener('keydown', function (evento) {
         if (evento.key === 'Escape' && !listaUsuario.hidden) fecharMenuUsuario(menuUsuario.contains(document.activeElement));
      });
      menuUsuario.addEventListener('keydown', function (evento) {
         var itens = Array.prototype.slice.call(itensUsuario());
         var atual = itens.indexOf(document.activeElement);
         if (evento.key === 'Escape') { evento.stopPropagation(); fecharMenuUsuario(true); }
         else if (evento.key === 'ArrowDown') {
            evento.preventDefault();
            if (listaUsuario.hidden) abrirMenuUsuario(true); else itens[(atual + 1) % itens.length].focus();
         } else if (evento.key === 'ArrowUp' && !listaUsuario.hidden) {
            evento.preventDefault();
            itens[(atual - 1 + itens.length) % itens.length].focus();
         }
      });
      menuUsuario.addEventListener('focusout', function (evento) {
         if (evento.relatedTarget && !menuUsuario.contains(evento.relatedTarget)) fecharMenuUsuario(false);
      });
   }

   // ----- Listas que já atualizam a página ao trocar (ex.: ambiente na Agenda e no card de hoje) -----
   document.querySelectorAll('[data-enviar-ao-mudar]').forEach(function (campo) {
      campo.addEventListener('change', function () {
         if (campo.form) campo.form.submit();
      });
   });

   // ----- Menu "Mais" (details): fecha ao clicar fora ou com Esc -----
   document.addEventListener('click', function (evento) {
      document.querySelectorAll('[data-menu-mais][open]').forEach(function (menu) {
         if (!menu.contains(evento.target)) menu.open = false;
      });
   });
   document.addEventListener('keydown', function (evento) {
      if (evento.key !== 'Escape') return;
      document.querySelectorAll('[data-menu-mais][open]').forEach(function (menu) {
         menu.open = false;
         menu.querySelector('summary').focus();
      });
   });

   // ----- Dicas que aparecem uma vez só (ex.: "Como reservar" no primeiro acesso) -----
   document.querySelectorAll('[data-dica-unica]').forEach(function (dica) {
      var chave = 'dica-vista-' + dica.dataset.dicaUnica;
      try { if (localStorage.getItem(chave)) { dica.remove(); return; } } catch (e) { /* navegação privada */ }
      var fechar = dica.querySelector('[data-fechar-dica]');
      if (fechar) fechar.addEventListener('click', function () {
         try { localStorage.setItem(chave, '1'); } catch (e) {}
         dica.remove();
      });
   });

   // ----- Botão "Copiar" (ex.: endereço do calendário em Meu perfil) -----
   document.addEventListener('click', function (evento) {
      var botao = evento.target.closest('[data-copiar]');
      if (!botao) return;
      var campo = document.getElementById(botao.dataset.copiar);
      if (!campo) return;
      campo.select();
      var pronto = function () {
         var texto = botao.textContent;
         botao.textContent = 'Copiado!';
         setTimeout(function () { botao.textContent = texto; }, 1500);
      };
      if (navigator.clipboard) navigator.clipboard.writeText(campo.value).then(pronto, function () { document.execCommand('copy'); pronto(); });
      else { document.execCommand('copy'); pronto(); }
   });

   // ----- "Voltar" das páginas de erro: volta no histórico quando houver de onde voltar -----
   document.querySelectorAll('[data-voltar]').forEach(function (link) {
      link.addEventListener('click', function (evento) {
         if (window.history.length > 1) {
            evento.preventDefault();
            window.history.back();
         }
      });
   });

   // ----- Fechar mensagens -----
   function semAnimacao() {
      return window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
   }

   document.addEventListener('click', function (evento) {
      var botao = evento.target.closest('.mensagem-fechar');
      if (!botao) return;
      fecharMensagem(botao.closest('.mensagem'));
   });

   function fecharMensagem(mensagem) {
      if (!mensagem || !mensagem.isConnected) return;
      if (semAnimacao()) { mensagem.remove(); return; }
      mensagem.classList.add('saindo');
      setTimeout(function () { mensagem.remove(); }, 180);
   }

   // ----- Mensagens no rodapé: as de sucesso e informação somem quando a barra de tempo termina -----
   // (o CSS pausa a barra com o mouse em cima ou com o foco dentro da mensagem)
   document.querySelectorAll('[data-mensagens-flutuantes] .mensagem-tempo').forEach(function (barra) {
      barra.addEventListener('animationend', function () { fecharMensagem(barra.closest('.mensagem')); });
   });

   // ----- Abas que rolam de lado (Configurações no celular): a aba atual já aparece à vista -----
   function mostrarAbaAtual() {
      document.querySelectorAll('.seletor-abas').forEach(function (barra) {
         var ativa = barra.querySelector('.ativo');
         if (!ativa || barra.scrollWidth <= barra.clientWidth) return;
         var a = ativa.getBoundingClientRect(), b = barra.getBoundingClientRect();
         if (a.right > b.right) barra.scrollLeft += a.right - b.right + 16;
         else if (a.left < b.left) barra.scrollLeft -= b.left - a.left + 16;
      });
   }
   mostrarAbaAtual();
   // A fonte carrega depois e alarga os textos: confere de novo
   if (document.fonts && document.fonts.ready) document.fonts.ready.then(mostrarAbaAtual);
   window.addEventListener('load', mostrarAbaAtual);

   // ----- Depois de uma ação, a página volta ao mesmo ponto (em vez de ir para o topo) -----
   var CHAVE_ROLAGEM = 'rolagem-depois-da-acao';
   document.addEventListener('submit', function (evento) {
      var form = evento.target;
      // Formulários tratados pelo JavaScript (sem recarregar) não precisam
      if (evento.defaultPrevented || (form.getAttribute('method') || '').toLowerCase() !== 'post') return;
      try {
         sessionStorage.setItem(CHAVE_ROLAGEM, JSON.stringify({
            caminho: location.pathname, y: window.scrollY, quando: Date.now(),
         }));
      } catch (erro) { /* navegador sem sessionStorage: a página só abre no topo */ }
   });
   (function voltarAoPonto() {
      var salvo = null;
      try {
         salvo = JSON.parse(sessionStorage.getItem(CHAVE_ROLAGEM) || 'null');
         sessionStorage.removeItem(CHAVE_ROLAGEM);
      } catch (erro) { return; }
      // Só se a ação voltou para a mesma página, e há pouco tempo
      if (!salvo || salvo.caminho !== location.pathname || Date.now() - salvo.quando > 60000) return;
      if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
      window.scrollTo(0, salvo.y);
      window.rolagemRestaurada = true;  // a Agenda não rola até "agora"
      // Partes desenhadas depois (ex.: grade da Agenda) podem mudar a altura: tenta de novo ao terminar
      window.addEventListener('load', function () { window.scrollTo(0, salvo.y); });
   })();

   // ----- Janelas modais -----
   var ultimoFoco = null;

   function abrirModal(modal) {
      if (!modal) return;
      // Com o card obrigatório aberto ("Confirme o uso"), nenhuma outra janela abre por cima
      var obrigatorio = document.querySelector('.modal.aberto[data-obrigatorio]');
      if (obrigatorio && obrigatorio !== modal) return;
      // Reabriu enquanto fechava: cancela o fechamento
      clearTimeout(modal._fechando);
      modal.classList.remove('fechando');
      ultimoFoco = document.activeElement;
      modal.classList.add('aberto');
      document.body.style.overflow = 'hidden';
      var primeiro = modal.querySelector('input:not([type=hidden]):not([readonly]), select, textarea, button:not(.fechar)');
      if (primeiro) primeiro.focus();
   }

   function fecharModal(modal) {
      if (!modal || !modal.classList.contains('aberto') || modal.classList.contains('fechando')) return;
      if (modal.hasAttribute('data-obrigatorio')) return;  // só some quando tudo for respondido
      function terminar() {
         modal.classList.remove('aberto', 'fechando');
         document.body.style.overflow = '';
         if (ultimoFoco) ultimoFoco.focus();
         modal.dispatchEvent(new CustomEvent('modal-fechado'));
      }
      if (semAnimacao()) { terminar(); return; }
      // A janela some com uma animação curta (app.css) antes de fechar de vez
      modal.classList.add('fechando');
      modal._fechando = setTimeout(terminar, 160);
   }

   document.addEventListener('click', function (evento) {
      var abrir = evento.target.closest('[data-abrir-modal]');
      if (abrir) {
         evento.preventDefault();
         abrirModal(document.getElementById(abrir.dataset.abrirModal));
         return;
      }
      if (evento.target.closest('[data-fechar-modal]') || evento.target.classList.contains('modal')) {
         fecharModal(evento.target.closest('.modal'));
      }
   });

   document.addEventListener('keydown', function (evento) {
      if (evento.key !== 'Escape') return;
      // Esc com uma lista de opções aberta só fecha a lista, não a janela
      var listaAberta = false;
      try { listaAberta = evento.target.tagName === 'SELECT' && evento.target.matches(':open'); } catch (e) {}
      if (!listaAberta) fecharModal(document.querySelector('.modal.aberto'));
   });

   // Modal que já vem aberto do servidor (formulário com erro): trava a rolagem do fundo
   if (document.querySelector('.modal.aberto')) document.body.style.overflow = 'hidden';

   // Larguras vindas do servidor (barras dos relatórios). Ficam em data-largura porque
   // a política de segurança (CSP) não aceita style="" escrito no HTML.
   document.querySelectorAll('[data-largura]').forEach(function (el) {
      var valor = parseFloat(el.dataset.largura);
      if (!isNaN(valor)) el.style.width = Math.max(0, Math.min(100, valor)) + '%';
   });

   // No celular as tabelas viram cartões (uma linha embaixo da outra). Cada célula ganha o nome
   // da coluna, que o CSS mostra à esquerda. Grades da Agenda e da ocupação continuam tabelas.
   document.querySelectorAll('table.tabela:not(.disponibilidade):not(.tabela-ocupacao)').forEach(function (tabela) {
      tabela.classList.add('tabela-empilhada');
      var nomes = Array.prototype.map.call(tabela.querySelectorAll('thead th'), function (th) {
         return th.textContent.trim();
      });
      if (!nomes.length) return;
      tabela.querySelectorAll('tbody tr').forEach(function (linha) {
         Array.prototype.forEach.call(linha.children, function (celula, i) {
            if (celula.tagName === 'TD' && nomes[i] && !celula.classList.contains('celula-acoes') && !celula.hasAttribute('colspan')) {
               celula.dataset.rotulo = nomes[i];
            }
         });
      });
   });

   // Card obrigatório "Confirme o uso": cada resposta vai sem recarregar a página e a aula some da
   // lista; respondida a última, o card some. Se o envio falhar, o formulário segue do jeito normal.
   var cardUso = document.querySelector('[data-obrigatorio]');
   if (cardUso) {
      var restantes = cardUso.querySelector('[data-uso-restantes]');
      cardUso.addEventListener('submit', function (evento) {
         var form = evento.target.closest('.botoes-uso');
         if (!form || !window.fetch) return;
         evento.preventDefault();
         var botao = evento.submitter;
         var dados = new FormData(form, botao);
         fetch(form.action, { method: 'POST', body: dados, headers: { 'X-Requested-With': 'XMLHttpRequest' } })
            .then(function (resposta) {
               if (!resposta.ok) throw new Error('falhou');
               var item = form.closest('[data-uso-item]');
               if (item) item.remove();
               var faltam = cardUso.querySelectorAll('[data-uso-item]').length;
               if (!faltam) {
                  cardUso.remove();
                  document.body.style.overflow = '';
                  return;
               }
               if (restantes) restantes.textContent = faltam === 1 ? 'a aula' : 'as ' + faltam + ' aulas';
               if (faltam === 1) {
                  var rodape = cardUso.querySelector('.modal-rodape');
                  if (rodape) rodape.remove();
               }
            })
            .catch(function () {
               var campo = document.createElement('input');
               campo.type = 'hidden';
               campo.name = botao.name;
               campo.value = botao.value;
               form.appendChild(campo);
               form.submit();
            });
      });
      var primeiroBotao = cardUso.querySelector('button');
      if (primeiroBotao) primeiroBotao.focus();
   }

   // Botão "Imprimir" (ex.: QR da porta)
   document.querySelectorAll('[data-imprimir]').forEach(function (botao) {
      botao.addEventListener('click', function () { window.print(); });
   });

   // Turmas agrupadas por segmento: "todas" marca ou desmarca o grupo; o grupo acompanha as turmas
   document.querySelectorAll('[data-grupo-caixas]').forEach(function (grupo) {
      var todas = grupo.querySelector('[data-marcar-grupo]');
      var caixas = Array.prototype.slice.call(grupo.querySelectorAll('input[type=checkbox]:not([data-marcar-grupo])'));
      if (!todas) return;
      function atualizar() {
         var marcadas = caixas.filter(function (c) { return c.checked; }).length;
         todas.checked = caixas.length > 0 && marcadas === caixas.length;
         todas.indeterminate = marcadas > 0 && marcadas < caixas.length;
      }
      todas.addEventListener('change', function () {
         caixas.forEach(function (c) { c.checked = todas.checked; });
         todas.indeterminate = false;
      });
      caixas.forEach(function (c) { c.addEventListener('change', atualizar); });
      atualizar();
   });

   // Lista longa de caixas (ex.: professores da turma): filtro pelo nome e contagem das marcadas
   document.querySelectorAll('[data-filtrar-caixas]').forEach(function (campo) {
      var lista = document.getElementById(campo.getAttribute('data-filtrar-caixas'));
      if (!lista) return;
      var contagem = lista.parentElement.querySelector('[data-contagem-marcadas]');
      function semAcento(texto) { return texto.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
      function contar() {
         if (!contagem) return;
         var n = lista.querySelectorAll('input:checked').length;
         contagem.textContent = n ? '(' + n + ' marcado' + (n > 1 ? 's' : '') + ')' : '';
      }
      campo.addEventListener('input', function () {
         var termo = semAcento(campo.value.trim());
         lista.querySelectorAll('[data-nome]').forEach(function (item) {
            item.hidden = termo !== '' && semAcento(item.getAttribute('data-nome')).indexOf(termo) === -1;
         });
      });
      lista.addEventListener('change', contar);
      contar();
   });

   // ----- Aviso no rodapé criado pelo JavaScript (ex.: mover uma reserva na Agenda) -----
   function avisar(texto, tipo) {
      var caixa = document.querySelector('[data-mensagens-flutuantes]');
      if (!caixa) {
         caixa = document.createElement('div');
         caixa.className = 'mensagens mensagens-flutuantes';
         caixa.setAttribute('role', 'status');
         caixa.setAttribute('aria-live', 'polite');
         caixa.setAttribute('data-mensagens-flutuantes', '');
         document.body.appendChild(caixa);
      }
      var mensagem = document.createElement('div');
      mensagem.className = 'mensagem mensagem-' + (tipo || 'info');
      var corpo = document.createElement('span');
      corpo.className = 'mensagem-texto';
      corpo.textContent = texto;
      var fechar = document.createElement('button');
      fechar.type = 'button';
      fechar.className = 'mensagem-fechar';
      fechar.setAttribute('aria-label', 'Fechar mensagem');
      fechar.textContent = '×';
      mensagem.appendChild(corpo);
      mensagem.appendChild(fechar);
      caixa.appendChild(mensagem);
   }

   // ----- Barra de baixo (celular): o "+" abre a nova reserva aqui mesmo, se a página tiver a janela -----
   document.querySelectorAll('[data-nova-reserva]').forEach(function (botao) {
      botao.addEventListener('click', function (evento) {
         var modal = document.getElementById('modal-novo');
         if (!modal) return;  // sem a janela nesta página: vai para Reservas com ela aberta
         evento.preventDefault();
         var form = modal.querySelector('form');
         if (form && !modal.classList.contains('aberto')) form.reset();
         abrirModal(modal);
      });
   });

   // ----- Trocar o dia (Agenda) ou o mês/semana (Calendário): deslizar o dedo ou as setas do teclado -----
   function digitando(alvo) {
      return !!(alvo && alvo.closest && alvo.closest('input, textarea, select, [contenteditable]'));
   }
   function irPara(sentido) {
      var botao = document.querySelector('[data-deslizar="' + sentido + '"]');
      if (botao) botao.click();
      return !!botao;
   }
   var toque = null;
   document.addEventListener('touchstart', function (evento) {
      if (evento.touches.length !== 1 || document.querySelector('.modal.aberto')) { toque = null; return; }
      // Dentro de algo que rola para o lado (ex.: grade larga), o gesto é rolar, não trocar o dia
      for (var e = evento.target; e && e !== document.body; e = e.parentElement) {
         if (e.scrollWidth > e.clientWidth + 2 && /(auto|scroll)/.test(getComputedStyle(e).overflowX)) { toque = null; return; }
         if (e.matches && e.matches('input, select, textarea, [data-sem-deslizar]')) { toque = null; return; }
      }
      toque = { x: evento.touches[0].clientX, y: evento.touches[0].clientY, quando: Date.now() };
   }, { passive: true });
   document.addEventListener('touchend', function (evento) {
      if (!toque || !document.querySelector('[data-deslizar]')) return;
      var dx = evento.changedTouches[0].clientX - toque.x;
      var dy = evento.changedTouches[0].clientY - toque.y;
      var rapido = Date.now() - toque.quando < 600;
      toque = null;
      if (rapido && Math.abs(dx) > 70 && Math.abs(dx) > Math.abs(dy) * 1.8) irPara(dx < 0 ? 'proximo' : 'anterior');
   }, { passive: true });

   document.addEventListener('keydown', function (evento) {
      if (evento.ctrlKey || evento.metaKey || evento.altKey || digitando(evento.target)) return;
      var modalAberto = document.querySelector('.modal.aberto');
      if (evento.key === '?' && !modalAberto) {
         evento.preventDefault();
         abrirModal(document.getElementById('modal-atalhos'));
      } else if ((evento.key === 'ArrowLeft' || evento.key === 'ArrowRight') && !modalAberto) {
         if (irPara(evento.key === 'ArrowLeft' ? 'anterior' : 'proximo')) evento.preventDefault();
      }
   });

   // ----- Botões que mostram "Aguarde…" e travam enquanto a página carrega (evita clique duplo) -----
   document.addEventListener('submit', function (evento) {
      var form = evento.target;
      if (evento.defaultPrevented || (form.getAttribute('method') || '').toLowerCase() !== 'post') return;
      var botao = evento.submitter || form.querySelector('button[type=submit], button:not([type])');
      // Depois de o navegador juntar os dados do formulário (o botão travado já não iria junto)
      setTimeout(function () {
         form.querySelectorAll('button[type=submit], button:not([type]), input[type=submit]').forEach(function (b) {
            if (b.disabled) return;  // já estava travado por outro motivo: não é nosso
            b.disabled = true;
            b.dataset.travado = '1';
         });
         if (botao && botao.textContent.trim() && !botao.classList.contains('botao-icone')) {
            botao.dataset.textoOriginal = botao.innerHTML;
            botao.style.minWidth = botao.offsetWidth + 'px';
            botao.textContent = 'Aguarde…';
         }
         if (botao) { botao.classList.add('carregando'); botao.setAttribute('aria-busy', 'true'); }
         // Se a página não mudar (ex.: o servidor devolveu um arquivo para baixar), destrava depois de um tempo
         setTimeout(function () { destravar(form); }, 10000);
      }, 0);
   });
   function destravar(raiz) {
      raiz.querySelectorAll('[data-travado], .carregando').forEach(function (b) {
         if (b.dataset.travado) { b.disabled = false; delete b.dataset.travado; }
         b.classList.remove('carregando');
         b.removeAttribute('aria-busy');
         b.style.minWidth = '';
         if (b.dataset.textoOriginal) { b.innerHTML = b.dataset.textoOriginal; delete b.dataset.textoOriginal; }
      });
   }
   // Voltou pela seta do navegador: a página pode vir da memória com os botões travados
   window.addEventListener('pageshow', function (evento) {
      if (evento.persisted) destravar(document);
   });

   // ----- Filtros que respondem sozinhos, sem recarregar a página -----
   // Enquanto se digita (ou ao trocar uma opção), busca a mesma página com os filtros e troca só
   // as partes marcadas com data-parte-filtro (a lista de resultados, os filtros rápidos).
   // O campo da busca não é trocado, então o foco e o cursor continuam onde estavam.
   document.querySelectorAll('form[data-filtro-automatico]').forEach(function (form) {
      if (!document.querySelector('[data-parte-filtro]')) return;  // nada para trocar: fica o envio normal
      var espera = null;
      var pedidoAtual = null;
      var ultimoEndereco = null;

      function endereco() {
         var url = new URL(form.getAttribute('action') || window.location.pathname, window.location.href);
         var parametros = new URLSearchParams();
         new FormData(form).forEach(function (valor, nome) { if (String(valor).trim() !== '') parametros.append(nome, valor); });
         url.search = parametros.toString();
         return url;
      }

      function atualizar() {
         var url = endereco();
         if (ultimoEndereco && url.href === ultimoEndereco) return;
         ultimoEndereco = url.href;
         if (pedidoAtual) pedidoAtual.abort();
         pedidoAtual = new AbortController();
         var partes = document.querySelectorAll('[data-parte-filtro]');
         partes.forEach(function (p) { p.setAttribute('aria-busy', 'true'); });
         fetch(url, { credentials: 'same-origin', signal: pedidoAtual.signal, headers: { 'X-Requested-With': 'fetch' } })
            .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
            .then(function (html) {
               var novo = new DOMParser().parseFromString(html, 'text/html');
               partes.forEach(function (parte) {
                  var troca = novo.querySelector('[data-parte-filtro="' + parte.dataset.parteFiltro + '"]');
                  if (!troca) return;
                  parte.replaceWith(troca);
                  prepararTabelas(troca);
               });
               // O endereço acompanha a busca (recarregar ou compartilhar mostra o mesmo resultado)
               history.replaceState(null, '', url);
               document.dispatchEvent(new CustomEvent('resultados-atualizados'));
            })
            .catch(function (erro) {
               if (erro.name === 'AbortError') return;
               form.submit();  // sem conexão com a busca rápida: faz a busca normal
            })
            .finally(function () {
               document.querySelectorAll('[data-parte-filtro][aria-busy]').forEach(function (p) { p.removeAttribute('aria-busy'); });
            });
      }

      form.querySelectorAll('input[type=search], input[type=text]').forEach(function (campo) {
         campo.addEventListener('input', function () {
            clearTimeout(espera);
            var tamanho = campo.value.trim().length;
            if (tamanho === 1) return;  // uma letra só ainda não filtra
            espera = setTimeout(atualizar, 350);
         });
      });
      form.querySelectorAll('select, input[type=checkbox], input[type=radio], input[type=date]').forEach(function (campo) {
         if (campo.hasAttribute('data-enviar-ao-mudar')) return;
         campo.addEventListener('change', atualizar);
      });
      // "Buscar"/"Filtrar" e o Enter também atualizam no lugar
      form.addEventListener('submit', function (evento) {
         evento.preventDefault();
         clearTimeout(espera);
         ultimoEndereco = null;
         atualizar();
      });
   });

   // ----- Tabelas grandes: clicar no título da coluna ordena as linhas desta página -----
   function valorDaCelula(celula) {
      var texto = (celula ? celula.textContent : '').trim();
      var data = texto.match(/^(\d{2})\/(\d{2})\/(\d{4})(?:\s+(?:às\s+)?(\d{2}):(\d{2}))?/);
      if (data) return Number(data[3] + data[2] + data[1] + (data[4] || '00') + (data[5] || '00'));
      var numero = texto.replace(/[%\s]/g, '').replace(',', '.');
      if (numero !== '' && !isNaN(numero)) return Number(numero);
      return texto.toLocaleLowerCase('pt-BR');
   }
   function prepararTabelas(raiz) {
      (raiz || document).querySelectorAll('table[data-ordenavel]').forEach(prepararTabela);
   }
   function prepararTabela(tabela) {
      var corpo = tabela.tBodies[0];
      if (!corpo || !tabela.tHead) return;
      var titulos = tabela.tHead.rows[0].cells;
      Array.prototype.forEach.call(titulos, function (th, indice) {
         var rotulo = th.textContent.trim();
         if (!rotulo || th.querySelector('.sr-only')) return;
         var botao = document.createElement('button');
         botao.type = 'button';
         botao.className = 'ordenar-coluna';
         botao.title = 'Ordenar as linhas desta página por ' + rotulo.toLowerCase();
         botao.textContent = rotulo;
         th.textContent = '';
         th.appendChild(botao);
         botao.addEventListener('click', function () {
            var crescente = th.getAttribute('aria-sort') !== 'ascending';
            Array.prototype.forEach.call(titulos, function (outro) { outro.removeAttribute('aria-sort'); });
            th.setAttribute('aria-sort', crescente ? 'ascending' : 'descending');
            var linhas = Array.prototype.slice.call(corpo.rows).filter(function (l) { return !l.classList.contains('linha-grupo'); });
            linhas.sort(function (a, b) {
               var x = valorDaCelula(a.cells[indice]), y = valorDaCelula(b.cells[indice]);
               var ordem = typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), 'pt-BR');
               return crescente ? ordem : -ordem;
            });
            linhas.forEach(function (l) { corpo.appendChild(l); });
         });
      });
   }
   prepararTabelas(document);

   window.Agenda = { abrirModal: abrirModal, fecharModal: fecharModal, avisar: avisar };
})();
