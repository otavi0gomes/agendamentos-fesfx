// Comportamentos comuns a todas as páginas: tema, relógio, menu, mensagens e janelas modais.
(function () {
   'use strict';

   // ----- Altura do topo (preso na tela): o que fica preso logo abaixo dele usa --altura-topo -----
   var topoFixo = document.querySelector('.topo');
   function medirTopoFixo() {
      if (topoFixo) document.documentElement.style.setProperty('--altura-topo', topoFixo.offsetHeight + 'px');
   }
   medirTopoFixo();
   window.addEventListener('resize', medirTopoFixo);

   // ----- Botão de acessibilidade (canto inferior direito): abre e fecha a Aparência -----
   var acessibilidade = document.querySelector('[data-acessibilidade-flutuante]');
   if (acessibilidade) {
      var botaoAcess = acessibilidade.querySelector('[data-abrir-acessibilidade]');
      var painelAcess = acessibilidade.querySelector('.painel-acessibilidade');
      var abrirAcess = function (abrir) {
         painelAcess.hidden = !abrir;
         botaoAcess.setAttribute('aria-expanded', abrir ? 'true' : 'false');
         if (abrir) {
            var primeiro = painelAcess.querySelector('button');
            if (primeiro) primeiro.focus();
         }
      };
      botaoAcess.addEventListener('click', function () { abrirAcess(painelAcess.hidden); });
      document.addEventListener('click', function (evento) {
         if (!painelAcess.hidden && !acessibilidade.contains(evento.target)) abrirAcess(false);
      });
      document.addEventListener('keydown', function (evento) {
         if (evento.key === 'Escape' && !painelAcess.hidden) { abrirAcess(false); botaoAcess.focus(); }
      });
      // Celular (16/12/2026): o botão vai para o topo, ao lado do sino e do usuário. Flutuando no canto, ele
      // ficava por cima de botões ("Salvar configurações", um "Livre" da Agenda) e do link do rodapé
      var lugarOriginal = acessibilidade.parentNode;
      var proximoOriginal = acessibilidade.nextSibling;
      var topoUsuario = document.querySelector('.topo .usuario, header .usuario');
      var menuUsuario = topoUsuario && topoUsuario.querySelector('[data-menu-usuario]');
      var celular = window.matchMedia ? window.matchMedia('(max-width: 640px)') : null;
      var posicionarAcess = function () {
         var noTopo = !!(celular && celular.matches && topoUsuario);
         if (noTopo && acessibilidade.parentNode !== topoUsuario) {
            topoUsuario.insertBefore(acessibilidade, menuUsuario || null);
         } else if (!noTopo && acessibilidade.parentNode !== lugarOriginal) {
            lugarOriginal.insertBefore(acessibilidade, proximoOriginal);
         }
         acessibilidade.classList.toggle('acessibilidade-no-topo', noTopo);
         acessibilidade.classList.remove('recolhido');
      };
      posicionarAcess();
      if (celular && celular.addEventListener) celular.addEventListener('change', posicionarAcess);
      // Computador: o botão sai da frente enquanto a pessoa rola para baixo e volta ao rolar para cima,
      // ao chegar no fim da página ou com o foco do teclado nele
      var ultimaRolagem = window.scrollY;
      window.addEventListener('scroll', function () {
         if (acessibilidade.classList.contains('acessibilidade-no-topo')) return;
         var y = window.scrollY;
         var noFim = window.innerHeight + y >= document.documentElement.scrollHeight - 4;
         if (Math.abs(y - ultimaRolagem) < 8 && !noFim) return;
         var recolher = y > ultimaRolagem && y > 80 && !noFim && painelAcess.hidden
            && !acessibilidade.contains(document.activeElement);
         acessibilidade.classList.toggle('recolhido', recolher);
         ultimaRolagem = y;
      }, { passive: true });
   }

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
         // No menu é um interruptor "Modo escuro"; na página pública, um botão de ícone
         if (botao.getAttribute('role') === 'switch') {
            botao.setAttribute('aria-checked', tema === 'escuro' ? 'true' : 'false');
            return;
         }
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

   // ----- Abas que rolam de lado (Configurações em tela estreita) -----
   // A aba atual fica no meio (as vizinhas aparecem) e a borda do lado que ainda tem abas esmaece,
   // para ninguém achar que a última aba sumiu.
   function marcarSobra(barra) {
      var sobra = barra.scrollWidth - barra.clientWidth;
      barra.classList.toggle('tem-mais-direita', sobra > 1 && barra.scrollLeft < sobra - 1);
      barra.classList.toggle('tem-mais-esquerda', sobra > 1 && barra.scrollLeft > 1);
   }
   function mostrarAbaAtual() {
      document.querySelectorAll('.seletor-abas').forEach(function (barra) {
         var ativa = barra.querySelector('.ativo');
         if (ativa && barra.scrollWidth > barra.clientWidth) {
            var a = ativa.getBoundingClientRect(), b = barra.getBoundingClientRect();
            barra.scrollLeft += (a.left + a.width / 2) - (b.left + b.width / 2);
         }
         marcarSobra(barra);
      });
   }
   document.querySelectorAll('.seletor-abas').forEach(function (barra) {
      barra.addEventListener('scroll', function () { marcarSobra(barra); }, { passive: true });
   });
   window.addEventListener('resize', mostrarAbaAtual);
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
      // A janela some com uma animação curta (css/03-componentes.css) antes de fechar de vez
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
   // window.empilharTabelas(parte): o Painel de controle chama de novo depois de trocar a lista.
   function empilharTabelas(raiz) {
   (raiz || document).querySelectorAll('table.tabela:not(.disponibilidade):not(.tabela-ocupacao)').forEach(function (tabela) {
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
   }
   window.empilharTabelas = empilharTabelas;
   empilharTabelas(document);

   // No celular, os filtros longos (Relatórios, Painel) começam recolhidos, a não ser que haja filtro ligado
   if (window.matchMedia && window.matchMedia('(max-width: 640px)').matches) {
      document.querySelectorAll('details[data-recolher-no-celular]:not([data-filtro-ativo])').forEach(function (d) {
         d.open = false;
      });
   }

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
      // data-ordem: o valor para ordenar, quando o texto mostrado é abreviado (ex.: "02/12 08:19")
      if (celula && celula.dataset.ordem !== undefined) {
         var ordem = Number(celula.dataset.ordem);
         return isNaN(ordem) ? celula.dataset.ordem : ordem;
      }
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

   // ----- Modo compacto (listas e tabelas mais juntas), guardado como o tema -----
   function mostrarCompacto() {
      document.querySelectorAll('[data-alternar-compacto]').forEach(function (botao) {
         botao.setAttribute('aria-checked', raiz.dataset.densidade === 'compacta' ? 'true' : 'false');
      });
   }
   document.querySelectorAll('[data-alternar-compacto]').forEach(function (botao) {
      botao.addEventListener('click', function () {
         var compacta = raiz.dataset.densidade !== 'compacta';
         if (compacta) raiz.dataset.densidade = 'compacta'; else delete raiz.dataset.densidade;
         guardar('densidade', compacta ? 'compacta' : 'normal');
         mostrarCompacto();
      });
   });
   mostrarCompacto();

   // ----- "?" ao lado dos campos difíceis: toque mostra ou esconde a explicação -----
   document.addEventListener('click', function (evento) {
      var ajuda = evento.target.closest && evento.target.closest('.ajuda-campo');
      document.querySelectorAll('.ajuda-campo.aberta').forEach(function (b) { if (b !== ajuda) b.classList.remove('aberta'); });
      if (!ajuda) return;
      evento.preventDefault();  // dentro de um <label>, não marca a caixa
      ajuda.classList.toggle('aberta');
   });

   // ----- Sem conexão: faixa no topo enquanto o aparelho estiver sem internet -----
   function faixaConexao() {
      var faixa = document.getElementById('faixa-sem-conexao');
      if (navigator.onLine) { if (faixa) faixa.remove(); return; }
      if (faixa) return;
      faixa = document.createElement('div');
      faixa.id = 'faixa-sem-conexao';
      faixa.className = 'faixa-sem-conexao';
      faixa.setAttribute('role', 'alert');
      faixa.textContent = 'Sem internet: as mudanças não serão salvas até a conexão voltar.';
      document.body.appendChild(faixa);
   }
   window.addEventListener('offline', faixaConexao);
   window.addEventListener('online', faixaConexao);
   faixaConexao();

   // ----- Sininho: busca as pendências depois que a página abre -----
   var sino = document.querySelector('[data-sino]');
   if (sino) {
      var botaoSino = sino.querySelector('.sino-botao');
      var listaSino = sino.querySelector('.sino-lista');
      var contadorSino = sino.querySelector('[data-sino-contador]');
      var itensSino = sino.querySelector('[data-sino-itens]');
      // O último número fica guardado nesta aba: ao trocar de página ele aparece na hora, sem piscar,
      // e a busca logo abaixo corrige se tiver mudado
      var mostrarContagem = function (total) {
         contadorSino.hidden = !total;
         contadorSino.textContent = total > 9 ? '9+' : String(total);
      };
      try {
         var guardado = sessionStorage.getItem('sino-total-' + sino.dataset.usuario);
         if (guardado !== null) mostrarContagem(parseInt(guardado, 10) || 0);
      } catch (e) { /* navegador sem armazenamento */ }
      var carregarSino = function () {
         fetch(sino.dataset.url, { credentials: 'same-origin', headers: { 'Accept': 'application/json' } })
            .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
            .then(function (dados) {
               mostrarContagem(dados.total);
               try { sessionStorage.setItem('sino-total-' + sino.dataset.usuario, String(dados.total)); } catch (e) { /* sem armazenamento */ }
               botaoSino.setAttribute('aria-label', dados.total ? 'Avisos: ' + dados.total + ' esperando você' : 'Avisos: nada esperando você');
               itensSino.innerHTML = '';
               if (!dados.itens.length) {
                  var vazio = document.createElement('li');
                  vazio.className = 'texto-suave';
                  vazio.textContent = 'Nada esperando você. 🎉';
                  itensSino.appendChild(vazio);
               }
               dados.itens.forEach(function (item) {
                  var li = document.createElement('li');
                  var link = document.createElement('a');
                  link.href = item.url;
                  link.className = 'sino-item sino-' + item.tipo;
                  link.textContent = item.texto;
                  li.appendChild(link);
                  itensSino.appendChild(li);
               });
            })
            .catch(function () { itensSino.innerHTML = '<li class="texto-suave">Não foi possível carregar os avisos.</li>'; });
      };
      var fecharSino = function () { listaSino.hidden = true; botaoSino.setAttribute('aria-expanded', 'false'); };
      botaoSino.addEventListener('click', function () {
         var abrir = listaSino.hidden;
         listaSino.hidden = !abrir;
         botaoSino.setAttribute('aria-expanded', abrir ? 'true' : 'false');
         if (abrir) carregarSino();
      });
      document.addEventListener('click', function (evento) { if (!sino.contains(evento.target)) fecharSino(); });
      document.addEventListener('keydown', function (evento) { if (evento.key === 'Escape' && !listaSino.hidden) { fecharSino(); botaoSino.focus(); } });
      // Na mesma página, o link do aviso só rola até o card
      itensSino.addEventListener('click', function (evento) {
         var link = evento.target.closest('a');
         if (!link) return;
         var url = new URL(link.href);
         var alvo = url.pathname === location.pathname && url.hash && document.querySelector(url.hash);
         if (alvo) { evento.preventDefault(); fecharSino(); alvo.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
      });
      // A contagem aparece logo, sem esperar o clique (e se atualiza a cada 5 minutos)
      setTimeout(carregarSino, 400);
      setInterval(function () { if (document.visibilityState === 'visible') carregarSino(); }, 300000);
      // Equipe do Painel: chegou chamado ou reserva para aprovação (consulta de chamados_alerta.js a cada
      // 20 segundos) e o sino se atualiza na hora, sem esperar os 5 minutos
      var ultimoPainel = null;
      document.addEventListener('chamados:verificados', function (evento) {
         var dados = evento.detail || {};
         var agora = (dados.em_aberto || 0) + '/' + (dados.pedidos || 0);
         if (ultimoPainel !== null && agora !== ultimoPainel) carregarSino();
         ultimoPainel = agora;
      });
   }

   // ----- Próxima aula: "em 25 min", "agora" -----
   function atualizarContagens() {
      document.querySelectorAll('[data-contagem]').forEach(function (elemento) {
         var inicio = new Date(elemento.dataset.inicio), fim = new Date(elemento.dataset.fim), agora = new Date();
         var minutos = Math.round((inicio - agora) / 60000);
         elemento.classList.toggle('contagem-agora', agora >= inicio && agora < fim);
         if (agora >= fim) elemento.textContent = 'já terminou';
         else if (agora >= inicio) elemento.textContent = 'Agora';
         else if (minutos < 1) elemento.textContent = 'começa já';
         else if (minutos < 60) elemento.textContent = 'em ' + minutos + ' min';
         else elemento.textContent = 'em ' + Math.floor(minutos / 60) + ' h' + (minutos % 60 ? ' ' + (minutos % 60) + ' min' : '');
      });
   }
   atualizarContagens();
   setInterval(atualizarContagens, 30000);

   // ----- Reserva recém-criada: a página rola até ela, que aparece em destaque -----
   var nova = document.querySelector('.agendamento-nova');
   if (nova) setTimeout(function () { nova.scrollIntoView({ behavior: semAnimacao() ? 'auto' : 'smooth', block: 'center' }); }, 150);

   // ----- Celular: deslizar o card da reserva (esquerda: excluir, com Desfazer; direita: editar) -----
   var cartaoDeslizando = null;
   document.addEventListener('touchstart', function (evento) {
      var cartao = evento.target.closest && evento.target.closest('.agendamento[data-reserva]');
      if (!cartao || evento.touches.length !== 1 || evento.target.closest('button, a, input, details')) return;
      cartaoDeslizando = { cartao: cartao, x: evento.touches[0].clientX, y: evento.touches[0].clientY, dx: 0, horizontal: null };
   }, { passive: true });
   document.addEventListener('touchmove', function (evento) {
      var d = cartaoDeslizando;
      if (!d) return;
      var dx = evento.touches[0].clientX - d.x, dy = evento.touches[0].clientY - d.y;
      if (d.horizontal === null && (Math.abs(dx) > 10 || Math.abs(dy) > 10)) d.horizontal = Math.abs(dx) > Math.abs(dy) * 1.5;
      if (!d.horizontal) return;
      var podeExcluir = d.cartao.querySelector('[data-excluir]'), podeEditar = d.cartao.querySelector('[data-editar-na-pagina]');
      if ((dx < 0 && !podeExcluir) || (dx > 0 && !podeEditar)) dx = dx / 4;  // sem a ação: só um "puxão" curto
      d.dx = dx;
      d.cartao.classList.add('deslizando');
      d.cartao.classList.toggle('deslizando-excluir', dx < -40 && !!podeExcluir);
      d.cartao.classList.toggle('deslizando-editar', dx > 40 && !!podeEditar);
      d.cartao.style.setProperty('--deslize', dx + 'px');
   }, { passive: true });
   document.addEventListener('touchend', function () {
      var d = cartaoDeslizando;
      cartaoDeslizando = null;
      if (!d || !d.horizontal) return;
      var limite = d.cartao.offsetWidth * 0.35;
      var excluir = d.dx < -limite && d.cartao.querySelector('[data-excluir]');
      var editar = d.dx > limite && d.cartao.querySelector('[data-editar-na-pagina]');
      d.cartao.style.removeProperty('--deslize');
      d.cartao.classList.remove('deslizando', 'deslizando-excluir', 'deslizando-editar');
      if (excluir) excluir.click();
      else if (editar) editar.click();
   });

   // ----- Aplicativo instalado no celular: puxar a página para baixo atualiza -----
   // (no navegador comum, o próprio navegador já faz isso)
   if (window.matchMedia && matchMedia('(display-mode: standalone)').matches && document.querySelector('[data-puxar-atualiza]')) {
      var puxando = null;
      var aviso = document.createElement('div');
      aviso.className = 'puxar-atualizar';
      aviso.textContent = '↓ Solte para atualizar';
      aviso.hidden = true;
      document.body.appendChild(aviso);
      document.addEventListener('touchstart', function (evento) {
         puxando = window.scrollY === 0 && !document.querySelector('.modal.aberto') ? evento.touches[0].clientY : null;
      }, { passive: true });
      document.addEventListener('touchmove', function (evento) {
         if (puxando === null) return;
         var distancia = evento.touches[0].clientY - puxando;
         aviso.hidden = distancia < 30;
         aviso.textContent = distancia > 90 ? '↻ Solte para atualizar' : '↓ Puxe para atualizar';
      }, { passive: true });
      document.addEventListener('touchend', function (evento) {
         if (puxando === null) return;
         var distancia = evento.changedTouches[0].clientY - puxando;
         puxando = null;
         if (distancia > 90) { aviso.textContent = 'Atualizando…'; window.location.reload(); } else { aviso.hidden = true; }
      });
   }

   // ----- Tour de boas-vindas: no primeiro acesso de quem reserva, 4 balões na página Reservas -----
   function visivel(seletor) {
      return Array.prototype.find.call(document.querySelectorAll(seletor), function (e) {
         return e.offsetParent !== null && e.getBoundingClientRect().width > 0;
      });
   }
   var PASSOS_TOUR = [
      { seletor: '.menu a[href$="/disponibilidade/"], .barra-inferior a[href$="/disponibilidade/"]',
        texto: 'Agenda: os horários do dia, ambiente por ambiente. Clique em "Livre" para reservar.',
        // Tela média: o menu fica escondido no ☰ e não há barra embaixo
        reserva: '.botao-menu',
        textoReserva: 'No menu ☰ fica a Agenda: os horários do dia, ambiente por ambiente. Clique em "Livre" para reservar.' },
      { seletor: '[data-abrir-modal="modal-novo"], [data-nova-reserva]',
        texto: 'Nova reserva: escolha o dia, o ambiente, a turma e toque nos horários.' },
      { seletor: '.menu a[href$="/reservas/"], .barra-inferior a[href$="/reservas/"]', texto: 'Reservas: todas as suas reservas, com busca e filtros por turma, aula ou ambiente.' },
      { seletor: '[data-sino]', texto: 'Avisos: aulas para confirmar o uso (e, para a equipe, reservas para aprovação e chamados) aparecem aqui.' },
   ];
   function iniciarTour() {
      var passos = PASSOS_TOUR.map(function (p) {
            var alvo = visivel(p.seletor);
            if (!alvo && p.reserva) return { alvo: visivel(p.reserva), texto: p.textoReserva };
            return { alvo: alvo, texto: p.texto };
         })
         .filter(function (p) { return p.alvo; });
      if (!passos.length) return;
      var fundo = document.createElement('div');
      fundo.className = 'tour-fundo';
      var balao = document.createElement('div');
      balao.className = 'tour-balao';
      balao.setAttribute('role', 'dialog');
      balao.setAttribute('aria-live', 'polite');
      balao.setAttribute('aria-label', 'Boas-vindas');
      document.body.appendChild(fundo);
      document.body.appendChild(balao);
      var atual = 0;
      function terminar() {
         try { localStorage.setItem('tour-visto', '1'); } catch (e) { /* navegação privada */ }
         passos.forEach(function (p) { p.alvo.classList.remove('tour-alvo'); });
         fundo.remove(); balao.remove();
         document.removeEventListener('keydown', teclas);
      }
      function teclas(evento) { if (evento.key === 'Escape') terminar(); }
      document.addEventListener('keydown', teclas);
      function mostrar() {
         passos.forEach(function (p) { p.alvo.classList.remove('tour-alvo'); });
         var passo = passos[atual];
         passo.alvo.classList.add('tour-alvo');
         passo.alvo.scrollIntoView({ block: 'center' });
         balao.innerHTML = '';
         var texto = document.createElement('p');
         texto.textContent = passo.texto;
         var rodape = document.createElement('div');
         rodape.className = 'tour-rodape';
         var contagem = document.createElement('span');
         contagem.className = 'texto-suave';
         contagem.textContent = (atual + 1) + ' de ' + passos.length;
         var pular = document.createElement('button');
         pular.type = 'button'; pular.className = 'botao botao-pequeno'; pular.textContent = 'Pular';
         pular.addEventListener('click', terminar);
         var proximo = document.createElement('button');
         proximo.type = 'button'; proximo.className = 'botao botao-pequeno botao-primario';
         proximo.textContent = atual === passos.length - 1 ? 'Começar' : 'Próximo';
         proximo.addEventListener('click', function () { atual++; if (atual >= passos.length) terminar(); else mostrar(); });
         rodape.appendChild(contagem); rodape.appendChild(pular); rodape.appendChild(proximo);
         balao.appendChild(texto); balao.appendChild(rodape);
         // O balão fica embaixo do alvo (ou em cima, se não couber), sem sair da tela
         var r = passo.alvo.getBoundingClientRect();
         var largura = Math.min(320, window.innerWidth - 24);
         balao.style.width = largura + 'px';
         var esquerda = Math.max(12, Math.min(r.left + r.width / 2 - largura / 2, window.innerWidth - largura - 12));
         balao.style.left = esquerda + 'px';
         var altura = balao.offsetHeight;
         var topo = r.bottom + 12 + altura < window.innerHeight ? r.bottom + 12 : Math.max(12, r.top - altura - 12);
         balao.style.top = topo + 'px';
         proximo.focus();
      }
      mostrar();
   }
   var querTour = new URL(window.location.href).searchParams.get('tour') === '1';
   var tourVisto = false;
   try { tourVisto = localStorage.getItem('tour-visto') === '1'; } catch (e) { tourVisto = true; }
   if (document.querySelector('[data-tour]') && (querTour || !tourVisto) && !document.querySelector('.modal.aberto')) {
      setTimeout(iniciarTour, 600);
   }
   document.querySelectorAll('[data-rever-tour]').forEach(function (botao) {
      botao.addEventListener('click', function () {
         var modal = botao.closest('.modal');
         if (modal) fecharModal(modal);
         if (document.querySelector('[data-tour]')) setTimeout(iniciarTour, 250);
         else window.location.href = botao.dataset.reverTour;
      });
   });

   // ----- Novidades: um ponto no menu até a pessoa ver a mais nova (guardado neste navegador) -----
   (function () {
      var link = document.querySelector('[data-link-novidades]');
      if (!link) return;
      var recente = link.dataset.novidade;
      var pagina = document.querySelector('[data-novidades-vistas]');
      if (pagina) guardar('novidades-vistas', recente);
      var vista = null;
      try { vista = localStorage.getItem('novidades-vistas'); } catch (e) { vista = recente; }
      var tem = recente && vista !== recente;
      document.querySelectorAll('.ponto-novidade').forEach(function (ponto) { ponto.hidden = !tem; });
   })();

   // ----- Aviso de erro de um campo some quando a pessoa corrige o campo -----
   function limparErroDoCampo(evento) {
      var caixa = evento.target.closest && evento.target.closest('.campo.com-erro');
      if (!caixa) return;
      caixa.classList.remove('com-erro');
      caixa.querySelectorAll('.campo-erro').forEach(function (e) { e.remove(); });
   }
   document.addEventListener('input', limparErroDoCampo);
   document.addEventListener('change', limparErroDoCampo);

   window.Agenda = { abrirModal: abrirModal, fecharModal: fecharModal, avisar: avisar };
})();
