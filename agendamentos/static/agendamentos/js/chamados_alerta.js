// Aviso de chamado novo em qualquer página do sistema (equipe de Tecnologia Educacional, coordenação e
// administrador). A cada 20 segundos pergunta ao sistema só os números (api/chamados-novos/):
// - atualiza o número do botão azul "Painel de controle" do menu;
// - com "Ativar som e notificação" ligado (botão no Painel de controle, guardado neste navegador),
//   toca dois bipes e mostra uma notificação do computador, também com a aba em segundo plano.
// No Painel de controle, cada consulta daqui dispara a atualização da lista (painel_controle.js).
// Chamado que passa a estar atrasado também toca e notifica ("Chamado atrasado"), uma vez por chamado.
// O maior número de chamado já avisado fica guardado no navegador: trocar de página ou ter várias abas
// abertas não repete o aviso do mesmo chamado.
(function () {
   'use strict';
   var script = document.currentScript;
   var url = script && script.getAttribute('data-url');
   var painel = script && script.getAttribute('data-painel');
   if (!url || !window.fetch) return;
   var INTERVALO = 20000;
   var CHAVE_ALERTAS = 'alertas-chamados';
   var CHAVE_VISTO = 'chamados-maior-visto';
   var CHAVE_ATRASOS = 'chamados-atrasos-avisados';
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

   // ----- Botão "Ativar som e notificação" (fica no Painel de controle) -----

   var botao = document.querySelector('[data-alertas]');
   function mostrarBotao() {
      if (!botao) return;
      var ligado = alertasLigados();
      botao.setAttribute('aria-pressed', ligado ? 'true' : 'false');
      botao.classList.toggle('botao-primario', ligado);
      if (!ligado) botao.textContent = '🔔 Ativar som e notificação';
      else if (notificacaoPermitida()) botao.textContent = '🔔 Som e notificação ligados';
      else botao.textContent = '🔔 Som ligado (notificação bloqueada)';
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
   function notificar(novos, atrasados) {
      if (!notificacaoPermitida() || !novos.length) return;
      try {
         var titulo = atrasados
            ? (novos.length === 1 ? 'Chamado atrasado' : novos.length + ' chamados atrasados')
            : (novos.length === 1 ? 'Chamado novo' : novos.length + ' chamados novos');
         var corpo = novos.slice(0, 3).map(function (n) { return n.aviso; }).join('\n');
         var notificacao = new Notification(titulo, {
            body: corpo, tag: atrasados ? 'chamados-atrasados' : 'chamados-salas', renotify: true,
         });
         notificacao.onclick = function () {
            window.focus();
            notificacao.close();
            if (painel && !document.querySelector('[data-painel-ao-vivo]')) window.location.href = painel;
         };
      } catch (e) { /* alguns navegadores só notificam por service worker */ }
   }

   if (botao) {
      mostrarBotao();
      botao.addEventListener('click', function () {
         if (alertasLigados()) {
            gravar(CHAVE_ALERTAS, '0');
            mostrarBotao();
            return;
         }
         gravar(CHAVE_ALERTAS, '1');
         prepararAudio();
         tocar();  // um bipe de teste: a pessoa ouve como vai ser
         if ('Notification' in window && Notification.permission === 'default') {
            Notification.requestPermission().then(mostrarBotao, mostrarBotao);
         }
         mostrarBotao();
      });
   }
   // Já ligado de outra vez: o som volta no primeiro clique em qualquer página
   document.addEventListener('click', function () { if (alertasLigados()) prepararAudio(); }, true);

   // ----- Consulta -----

   var contador = document.querySelector('[data-contador-chamados]');
   function atualizarMenu(total) {
      if (!contador) return;
      contador.textContent = total;
      contador.hidden = total === 0;
      contador.setAttribute('aria-label', total + (total === 1 ? ' chamado em aberto' : ' chamados em aberto'));
   }

   function verificar() {
      var ligado = alertasLigados();
      // Aba escondida: só continua perguntando se a pessoa quer ser avisada
      if (document.visibilityState === 'hidden' && !ligado) return;
      var visto = ler(CHAVE_VISTO);
      var endereco = url + (visto !== null ? '?desde=' + encodeURIComponent(visto) : '');
      fetch(endereco, { credentials: 'same-origin', headers: { Accept: 'application/json' } })
         .then(function (resposta) {
            if (!resposta.ok || resposta.redirected) throw new Error('sem resposta');
            return resposta.json();
         })
         .then(function (dados) {
            atualizarMenu(dados.em_aberto);
            // O Painel de controle atualiza a lista logo depois desta consulta (uma de cada vez)
            document.dispatchEvent(new CustomEvent('chamados:verificados', { detail: dados }));
            // Atrasos: cada chamado avisa uma vez (a lista guardada fica só com os atrasados de agora)
            var atrasados = dados.atrasados || [];
            var avisados = lerLista(CHAVE_ATRASOS);
            var atrasosNovos = atrasados.filter(function (a) { return avisados.indexOf(a.numero) === -1; });
            gravar(CHAVE_ATRASOS, JSON.stringify(atrasados.map(function (a) { return a.numero; })));
            // Primeira vez neste navegador: só anota até onde já existe, sem avisar o que é antigo
            if (visto === null) { gravar(CHAVE_VISTO, String(dados.maior)); return; }
            // Outra aba pode ter avisado enquanto esta perguntava
            var jaVisto = parseInt(ler(CHAVE_VISTO), 10) || 0;
            var novos = (dados.novos || []).filter(function (n) { return n.numero > jaVisto; });
            gravar(CHAVE_VISTO, String(Math.max(jaVisto, dados.maior)));
            if (!novos.length && !atrasosNovos.length) return;
            if (document.visibilityState === 'hidden' || (document.hasFocus && !document.hasFocus())) {
               naoVistos += novos.length + atrasosNovos.length;
               document.title = '(' + naoVistos + ') ' + tituloOriginal;
            }
            if (ligado) {
               tocar();
               notificar(novos, false);
               notificar(atrasosNovos, true);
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
