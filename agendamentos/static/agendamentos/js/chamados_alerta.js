// Aviso de chamado novo em qualquer página do sistema (equipe de Tecnologia Educacional, coordenação e
// administrador). A cada 20 segundos pergunta ao sistema só os números (api/chamados-novos/):
// - atualiza o número do botão azul "Painel de controle" do menu;
// - com "Ativar som e notificação" ligado (botão no Painel de controle, guardado neste navegador),
//   toca dois bipes e mostra uma notificação do computador, também com a aba em segundo plano.
// No Painel de controle, cada consulta daqui dispara a atualização da lista (painel_controle.js).
// Chamado que passa a estar atrasado também toca e notifica ("Chamado atrasado"), uma vez por chamado.
// Reserva para aprovação (professor depois do prazo) também conta no número do menu e toca, para quem
// responde (Tecnologia Educacional e administrador).
// O maior número de chamado já avisado fica guardado no navegador: trocar de página ou ter várias abas
// abertas não repete o aviso do mesmo chamado.
(function () {
   'use strict';
   var script = document.currentScript;
   var url = script && script.getAttribute('data-url');
   var painel = script && script.getAttribute('data-painel');
   var paginaPedidos = script && script.getAttribute('data-pedidos');
   if (!url || !window.fetch) return;
   var INTERVALO = 20000;
   var CHAVE_ALERTAS = 'alertas-chamados';
   var CHAVE_VISTO = 'chamados-maior-visto';
   var CHAVE_ATRASOS = 'chamados-atrasos-avisados';
   var CHAVE_PEDIDO_VISTO = 'pedidos-maior-visto';
   var tituloOriginal = document.title;
   var naoVistos = 0;
   var audio = null;

   function ler(chave) {
      try { return localStorage.getItem(chave); } catch (e) { return null; }
   }
   function gravar(chave, valor) {
      try { localStorage.setItem(chave, valor); } catch (e) { /* navegador sem armazenamento */ }
   }
   function lerLista(chave) {
      try { var lista = JSON.parse(ler(chave) || '[]'); return Array.isArray(lista) ? lista : []; } catch (e) { return []; }
   }
   function alertasLigados() { return ler(CHAVE_ALERTAS) === '1'; }
   function notificacaoPermitida() { return 'Notification' in window && Notification.permission === 'granted'; }

   // ----- Push: a notificação chega mesmo com o sistema fechado (service worker em /sw.js) -----
   var chavePush = script.getAttribute('data-push-chave');
   var CHAVE_PUSH = 'push-ativo';
   function pushDisponivel() {
      return !!chavePush && 'serviceWorker' in navigator && 'PushManager' in window;
   }
   function pushAtivo() { return pushDisponivel() && ler(CHAVE_PUSH) === '1'; }
   function chaveEmBytes(base64) {
      var texto = window.atob((base64 + '==='.slice((base64.length + 3) % 4)).replace(/-/g, '+').replace(/_/g, '/'));
      var bytes = new Uint8Array(texto.length);
      for (var i = 0; i < texto.length; i++) bytes[i] = texto.charCodeAt(i);
      return bytes;
   }
   function enviarAoServidor(endereco, dados) {
      var token = document.querySelector('input[name=csrfmiddlewaretoken]');
      return fetch(endereco, {
         method: 'POST', credentials: 'same-origin', body: JSON.stringify(dados),
         headers: { 'Content-Type': 'application/json', 'X-CSRFToken': token ? token.value : '' },
      });
   }
   function ativarPush() {
      if (!pushDisponivel() || !notificacaoPermitida()) return Promise.resolve(false);
      return navigator.serviceWorker.register(script.getAttribute('data-push-sw'), { scope: '/' })
         .then(function () { return navigator.serviceWorker.ready; })
         .then(function (registro) {
            return registro.pushManager.getSubscription().then(function (inscricao) {
               return inscricao || registro.pushManager.subscribe({
                  userVisibleOnly: true, applicationServerKey: chaveEmBytes(chavePush),
               });
            });
         })
         .then(function (inscricao) { return enviarAoServidor(script.getAttribute('data-push-inscrever'), inscricao.toJSON()); })
         .then(function (resposta) {
            gravar(CHAVE_PUSH, resposta.ok ? '1' : '0');
            mostrarBotao();
            return resposta.ok;
         })
         .catch(function () { gravar(CHAVE_PUSH, '0'); mostrarBotao(); return false; });
   }
   function desativarPush() {
      gravar(CHAVE_PUSH, '0');
      if (!pushDisponivel()) return;
      navigator.serviceWorker.getRegistration('/').then(function (registro) {
         return registro && registro.pushManager.getSubscription();
      }).then(function (inscricao) {
         if (!inscricao) return;
         enviarAoServidor(script.getAttribute('data-push-cancelar'), { endpoint: inscricao.endpoint });
         return inscricao.unsubscribe();
      }).catch(function () { /* sem push no aparelho */ });
   }

   // ----- Botão "Ativar som e notificação" (fica no Painel de controle) -----

   var botao = document.querySelector('[data-alertas]');
   function mostrarBotao() {
      if (!botao) return;
      var ligado = alertasLigados();
      botao.setAttribute('aria-pressed', ligado ? 'true' : 'false');
      botao.classList.toggle('botao-avisos-ligados', ligado);
      // Rótulo curto; o detalhe (e como resolver a notificação bloqueada) vai na dica
      var texto, dica;
      if (!ligado) {
         texto = '🔔 Ativar som e notificação';
         dica = 'Toca um som e mostra uma notificação do computador quando chega um chamado ou uma reserva para aprovação.';
      } else if (pushAtivo()) {
         texto = '🔔 Avisos ligados';
         dica = 'Som e notificação ligados, também com o sistema fechado. Clique para desligar.';
      } else if (notificacaoPermitida()) {
         texto = '🔔 Avisos ligados';
         dica = 'Som e notificação do computador ligados. Clique para desligar.';
      } else {
         texto = '🔔 Som ligado';
         dica = 'Só o som: o navegador bloqueou as notificações deste site. Para receber também a notificação, ' +
            'libere em "Notificações" no cadeado ao lado do endereço. Clique para desligar o som.';
      }
      botao.textContent = texto;
      botao.title = dica;
   }

   // O navegador só deixa tocar som depois de um clique na página: o "aparelho de som" nasce no clique
   function prepararAudio() {
      var Contexto = window.AudioContext || window.webkitAudioContext;
      if (!Contexto) return;
      if (!audio) audio = new Contexto();
      if (audio.state === 'suspended') audio.resume();
   }
   function tocar() {
      if (!audio) prepararAudio();  // às vezes o navegador já deixa (site usado com frequência)
      if (!audio || audio.state !== 'running') return;
      // Dois bipes curtos, gerados aqui (sem arquivo de som)
      [0, 0.22].forEach(function (atraso, i) {
         var oscilador = audio.createOscillator();
         var volume = audio.createGain();
         var inicio = audio.currentTime + atraso;
         oscilador.frequency.value = i ? 1320 : 880;
         volume.gain.setValueAtTime(0.0001, inicio);
         volume.gain.exponentialRampToValueAtTime(0.25, inicio + 0.02);
         volume.gain.exponentialRampToValueAtTime(0.0001, inicio + 0.18);
         oscilador.connect(volume).connect(audio.destination);
         oscilador.start(inicio);
         oscilador.stop(inicio + 0.2);
      });
   }
   // tipo: 'novo' (chamado novo), 'atrasado' (chamado atrasado) ou 'pedido' (reserva para aprovação)
   var TITULOS = {
      novo: ['Chamado novo', ' chamados novos'],
      atrasado: ['Chamado atrasado', ' chamados atrasados'],
      pedido: ['Reserva para aprovação', ' reservas para aprovação'],
   };
   function notificar(novos, tipo) {
      // Com o push ativo, a notificação chega pelo servidor (não mostra em dobro); o bipe continua
      if (!notificacaoPermitida() || !novos.length || pushAtivo()) return;
      try {
         var titulo = novos.length === 1 ? TITULOS[tipo][0] : novos.length + TITULOS[tipo][1];
         var corpo = novos.slice(0, 3).map(function (n) { return n.aviso; }).join('\n');
         var notificacao = new Notification(titulo, {
            body: corpo, tag: tipo === 'novo' ? 'chamados-salas' : (tipo === 'atrasado' ? 'chamados-atrasados' : 'pedidos-reserva'),
            renotify: true,
         });
         notificacao.onclick = function () {
            window.focus();
            notificacao.close();
            if (tipo === 'pedido' && paginaPedidos) window.location.href = paginaPedidos;
            else if (painel && !document.querySelector('[data-painel-ao-vivo]')) window.location.href = painel;
         };
      } catch (e) { /* alguns navegadores só notificam por service worker */ }
   }

   if (botao) {
      mostrarBotao();
      botao.addEventListener('click', function () {
         if (alertasLigados()) {
            gravar(CHAVE_ALERTAS, '0');
            desativarPush();
            mostrarBotao();
            return;
         }
         gravar(CHAVE_ALERTAS, '1');
         prepararAudio();
         tocar();  // um bipe de teste: a pessoa ouve como vai ser
         if ('Notification' in window && Notification.permission === 'default') {
            Notification.requestPermission().then(function () { mostrarBotao(); ativarPush(); }, mostrarBotao);
         } else {
            ativarPush();
         }
         mostrarBotao();
      });
   }
   // Ligado neste aparelho, mas sem a inscrição do push (ex.: o push foi ligado no servidor depois): inscreve agora
   if (alertasLigados() && notificacaoPermitida() && pushDisponivel() && ler(CHAVE_PUSH) !== '1') ativarPush();
   // Já ligado de outra vez: o som volta no primeiro clique em qualquer página
   document.addEventListener('click', function () { if (alertasLigados()) prepararAudio(); }, true);

   // ----- Consulta -----

   // O número aparece no botão do menu e no atalho "Painel" do topo do celular
   var contadores = document.querySelectorAll('[data-contador-chamados]');
   // O número soma os chamados em aberto e as reservas para aprovação (só vêm para quem responde)
   function atualizarMenu(chamados, pedidos) {
      var total = chamados + pedidos;
      var texto = chamados + (chamados === 1 ? ' chamado em aberto' : ' chamados em aberto') +
         (pedidos ? ' e ' + pedidos + (pedidos === 1 ? ' reserva para aprovação' : ' reservas para aprovação') : '');
      Array.prototype.forEach.call(contadores, function (contador) {
         contador.textContent = total;
         contador.hidden = total === 0;
         if (contador.hasAttribute('aria-label')) contador.setAttribute('aria-label', texto);
      });
   }

   function verificar() {
      var ligado = alertasLigados();
      // Aba escondida: só continua perguntando se a pessoa quer ser avisada
      if (document.visibilityState === 'hidden' && !ligado) return;
      var visto = ler(CHAVE_VISTO);
      var pedidoVisto = ler(CHAVE_PEDIDO_VISTO);
      var parametros = [];
      if (visto !== null) parametros.push('desde=' + encodeURIComponent(visto));
      if (pedidoVisto !== null) parametros.push('desde_pedido=' + encodeURIComponent(pedidoVisto));
      var endereco = url + (parametros.length ? '?' + parametros.join('&') : '');
      fetch(endereco, { credentials: 'same-origin', headers: { Accept: 'application/json' } })
         .then(function (resposta) {
            if (!resposta.ok || resposta.redirected) throw new Error('sem resposta');
            return resposta.json();
         })
         .then(function (dados) {
            atualizarMenu(dados.em_aberto, dados.pedidos || 0);
            // O Painel de controle atualiza a lista logo depois desta consulta (uma de cada vez)
            document.dispatchEvent(new CustomEvent('chamados:verificados', { detail: dados }));
            // Atrasos: cada chamado avisa uma vez (a lista guardada fica só com os atrasados de agora)
            var atrasados = dados.atrasados || [];
            var avisados = lerLista(CHAVE_ATRASOS);
            var atrasosNovos = atrasados.filter(function (a) { return avisados.indexOf(a.numero) === -1; });
            gravar(CHAVE_ATRASOS, JSON.stringify(atrasados.map(function (a) { return a.numero; })));
            // Reservas para aprovação: mesma ideia dos chamados novos, com o próprio "maior já visto"
            var pedidosNovos = [];
            if (pedidoVisto === null) {
               gravar(CHAVE_PEDIDO_VISTO, String(dados.maior_pedido || 0));
            } else {
               var pedidoJaVisto = parseInt(ler(CHAVE_PEDIDO_VISTO), 10) || 0;
               pedidosNovos = (dados.pedidos_novos || []).filter(function (n) { return n.numero > pedidoJaVisto; });
               gravar(CHAVE_PEDIDO_VISTO, String(Math.max(pedidoJaVisto, dados.maior_pedido || 0)));
            }
            // Primeira vez neste navegador: só anota até onde já existe, sem avisar o que é antigo
            if (visto === null) { gravar(CHAVE_VISTO, String(dados.maior)); return; }
            // Outra aba pode ter avisado enquanto esta perguntava
            var jaVisto = parseInt(ler(CHAVE_VISTO), 10) || 0;
            var novos = (dados.novos || []).filter(function (n) { return n.numero > jaVisto; });
            gravar(CHAVE_VISTO, String(Math.max(jaVisto, dados.maior)));
            if (!novos.length && !atrasosNovos.length && !pedidosNovos.length) return;
            if (document.visibilityState === 'hidden' || (document.hasFocus && !document.hasFocus())) {
               naoVistos += novos.length + atrasosNovos.length + pedidosNovos.length;
               document.title = '(' + naoVistos + ') ' + tituloOriginal;
            }
            if (ligado) {
               tocar();
               notificar(novos, 'novo');
               notificar(atrasosNovos, 'atrasado');
               notificar(pedidosNovos, 'pedido');
            }
         })
         .catch(function () { /* sem conexão: tenta de novo na próxima volta */ });
   }

   verificar();
   setInterval(verificar, INTERVALO);
   document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') verificar();
   });
   window.addEventListener('focus', function () {
      naoVistos = 0;
      document.title = tituloOriginal;
   });
})();
