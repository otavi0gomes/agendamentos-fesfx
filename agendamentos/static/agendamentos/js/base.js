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
      if (evento.key === 'Escape') fecharModal(document.querySelector('.modal.aberto'));
   });

   window.Agenda = { abrirModal: abrirModal, fecharModal: fecharModal };
})();
