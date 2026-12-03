// Service worker do sistema (servido em /sw.js): mostra as notificações push dos chamados, mesmo com
// o sistema fechado, e abre o chamado (ou o Painel de controle) quando a pessoa toca na notificação.
// Não guarda páginas nem dados no aparelho.
'use strict';

self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (evento) { evento.waitUntil(self.clients.claim()); });

self.addEventListener('push', function (evento) {
   var dados = {};
   try { dados = evento.data ? evento.data.json() : {}; } catch (e) { dados = {}; }
   var titulo = dados.titulo || 'Chamados das salas';
   evento.waitUntil(self.registration.showNotification(titulo, {
      body: dados.texto || '',
      tag: dados.marca || 'chamados',
      renotify: true,
      icon: '/static/agendamentos/images/icone-192.png',
      data: { endereco: dados.endereco || '/painel-de-controle/' },
   }));
});

self.addEventListener('notificationclick', function (evento) {
   evento.notification.close();
   var endereco = (evento.notification.data && evento.notification.data.endereco) || '/painel-de-controle/';
   evento.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (janelas) {
      for (var i = 0; i < janelas.length; i++) {
         if ('focus' in janelas[i]) {
            janelas[i].navigate(endereco);
            return janelas[i].focus();
         }
      }
      return self.clients.openWindow(endereco);
   }));
});
