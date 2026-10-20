// Comportamentos comuns a todas as páginas: tema, relógio, menu, mensagens e janelas modais.
(function () {
   'use strict';

   // ----- Tema claro/escuro (a escolha fica salva neste navegador) -----
   function temaSalvo() {
      try { return localStorage.getItem('tema'); } catch (e) { return null; }
   }

   function aplicarTema(tema) {
      document.documentElement.dataset.tema = tema;
      document.querySelectorAll('[data-alternar-tema]').forEach(function (botao) {
         botao.textContent = tema === 'escuro' ? '☀️' : '🌙';
         botao.setAttribute('aria-label', tema === 'escuro' ? 'Usar tema claro' : 'Usar tema escuro');
      });
   }

   document.querySelectorAll('[data-alternar-tema]').forEach(function (botao) {
      botao.addEventListener('click', function () {
         var novo = document.documentElement.dataset.tema === 'escuro' ? 'claro' : 'escuro';
         try { localStorage.setItem('tema', novo); } catch (e) { /* navegação privada */ }
         aplicarTema(novo);
         document.dispatchEvent(new CustomEvent('tema-alterado', { detail: novo }));
      });
   });
   aplicarTema(document.documentElement.dataset.tema || temaSalvo() || 'claro');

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
   document.addEventListener('click', function (evento) {
      var botao = evento.target.closest('.mensagem-fechar');
      if (botao) botao.closest('.mensagem').remove();
   });

   // ----- Janelas modais -----
   var ultimoFoco = null;

   function abrirModal(modal) {
      if (!modal) return;
      ultimoFoco = document.activeElement;
      modal.classList.add('aberto');
      document.body.style.overflow = 'hidden';
      var primeiro = modal.querySelector('input:not([type=hidden]):not([readonly]), select, textarea, button:not(.fechar)');
      if (primeiro) primeiro.focus();
   }

   function fecharModal(modal) {
      if (!modal) return;
      modal.classList.remove('aberto');
      document.body.style.overflow = '';
      if (ultimoFoco) ultimoFoco.focus();
      modal.dispatchEvent(new CustomEvent('modal-fechado'));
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

   // No celular, os filtros começam recolhidos (a lista de reservas aparece primeiro)
   if (window.matchMedia && matchMedia('(max-width: 640px)').matches) {
      document.querySelectorAll('[data-recolher-no-celular]:not([data-filtros-ativos])').forEach(function (d) {
         d.open = false;
      });
   }

   // Modal que já vem aberto do servidor (formulário com erro): trava a rolagem do fundo
   if (document.querySelector('.modal.aberto')) document.body.style.overflow = 'hidden';

   // Larguras vindas do servidor (barras dos relatórios). Ficam em data-largura porque
   // a política de segurança (CSP) não aceita style="" escrito no HTML.
   document.querySelectorAll('[data-largura]').forEach(function (el) {
      var valor = parseFloat(el.dataset.largura);
      if (!isNaN(valor)) el.style.width = Math.max(0, Math.min(100, valor)) + '%';
   });

   window.Agenda = { abrirModal: abrirModal, fecharModal: fecharModal };
})();
