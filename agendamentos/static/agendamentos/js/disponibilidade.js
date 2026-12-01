// Disponibilidade: trocar a data ou o ambiente já atualiza a grade; clicar em
// "Livre" abre a janela de nova reserva aqui mesmo, já preenchida; no modo
// "Selecionar vários horários", os cliques marcam horários de um mesmo ambiente
// e a reserva sai com todos eles de uma vez.
(function () {
   'use strict';
   // Caixa da data: o ícone próprio do campo está escondido (a sigla do dia fica antes do nosso ícone),
   // então clicar em qualquer parte dela abre o calendário
   document.querySelectorAll('[data-campo-data]').forEach(function (caixa) {
      var campo = caixa.querySelector('input[type="date"]');
      caixa.addEventListener('click', function () {
         if (!campo || typeof campo.showPicker !== 'function') { if (campo) campo.focus(); return; }
         try { campo.showPicker(); } catch (erro) { campo.focus(); }
      });
   });

   // Barrinha da lotação do dia: a largura vem do servidor em data-largura (sem style= no HTML, pela CSP)
   document.querySelectorAll('.lotacao-dia [data-largura]').forEach(function (barra) {
      barra.style.setProperty('width', Math.max(0, Math.min(100, Number(barra.dataset.largura) || 0)) + '%');
   });

   // No celular, a grade com todos os ambientes não cabe: sem um ambiente escolhido,
   // abre direto no que a pessoa mais usa ("Todos os ambientes" continua disponível)
   var navegacao = document.querySelector('[data-ambiente-preferido]');
   var endereco = new URL(window.location.href);
   if (navegacao && !endereco.searchParams.has('ambiente') && window.matchMedia &&
         matchMedia('(max-width: 640px)').matches) {
      endereco.searchParams.set('ambiente', navegacao.dataset.ambientePreferido);
      window.location.replace(endereco);
      return;
   }

   // ----- Hoje: a grade já abre no horário em andamento (se a página não voltou de uma ação) -----
   var agora = document.querySelector('tr.linha-andamento');
   if (agora && !window.rolagemRestaurada) {
      var caixa = agora.getBoundingClientRect();
      if (caixa.top < 80 || caixa.bottom > window.innerHeight) agora.scrollIntoView({ block: 'center' });
   }

   // ----- Arrastar uma reserva para um horário livre (computador) -----
   var arrastando = null;
   function alvoDoArraste(evento) {
      var alvo = evento.target.closest && evento.target.closest('[data-reservar]');
      return alvo && arrastando && alvo.dataset.data === arrastando.dataset.data ? alvo : null;
   }
   document.addEventListener('dragstart', function (evento) {
      var origem = evento.target.closest && evento.target.closest('[data-mover]');
      if (!origem) return;
      arrastando = origem;
      evento.dataTransfer.effectAllowed = 'move';
      evento.dataTransfer.setData('text/plain', origem.dataset.mover);
      document.body.classList.add('arrastando-reserva');
   });
   document.addEventListener('dragend', function () {
      arrastando = null;
      document.body.classList.remove('arrastando-reserva');
      document.querySelectorAll('.alvo-soltar').forEach(function (e) { e.classList.remove('alvo-soltar'); });
   });
   document.addEventListener('dragover', function (evento) {
      var alvo = alvoDoArraste(evento);
      if (!alvo) return;
      evento.preventDefault();
      evento.dataTransfer.dropEffect = 'move';
      alvo.classList.add('alvo-soltar');
   });
   document.addEventListener('dragleave', function (evento) {
      var alvo = evento.target.closest && evento.target.closest('[data-reservar]');
      if (alvo) alvo.classList.remove('alvo-soltar');
   });
   document.addEventListener('drop', function (evento) {
      var alvo = alvoDoArraste(evento);
      if (!alvo) return;
      evento.preventDefault();
      var origem = arrastando;
      alvo.classList.remove('alvo-soltar');
      var turma = origem.querySelector('strong') ? origem.querySelector('strong').textContent.trim() : 'a reserva';
      perguntar('Mover a reserva?', 'Mover a turma ' + turma + ' para ' + alvo.dataset.nomeAmbiente + ', ' + alvo.dataset.rotuloHorario + '?',
         'Mover', function () { mover(origem, alvo, false); });
   });

   // Confirmação numa janela do sistema (a confirmação do navegador pode vir bloqueada e responder "não" sozinha)
   var janelaMover = document.getElementById('modal-mover');
   var aoConfirmar = null;
   function perguntar(titulo, texto, rotulo, acao) {
      if (!janelaMover || !window.Agenda) { acao(); return; }
      janelaMover.querySelector('[data-mover-titulo]').textContent = titulo;
      janelaMover.querySelector('[data-mover-texto]').textContent = texto;
      janelaMover.querySelector('[data-mover-confirmar]').textContent = rotulo;
      aoConfirmar = acao;
      window.Agenda.abrirModal(janelaMover);
   }
   if (janelaMover) {
      janelaMover.querySelector('[data-mover-confirmar]').addEventListener('click', function () {
         var acao = aoConfirmar;
         aoConfirmar = null;
         window.Agenda.fecharModal(janelaMover);
         if (acao) acao();
      });
   }

   function csrf() {
      var campo = document.querySelector('input[name=csrfmiddlewaretoken]');
      return campo ? campo.value : '';
   }
   function mover(origem, alvo, mesmoAssim) {
      var dados = new FormData();
      dados.append('csrfmiddlewaretoken', csrf());
      dados.append('data', origem.dataset.data);
      dados.append('ambiente', alvo.dataset.ambiente);
      dados.append('horario', alvo.dataset.horario);
      dados.append('turma', origem.dataset.turma);
      dados.append('aula', origem.dataset.aula);
      dados.append('observacao', origem.dataset.observacao || '');
      if (mesmoAssim) dados.append('confirmar_simultaneo', 'on');
      origem.classList.add('carregando');
      fetch(origem.dataset.mover, { method: 'POST', body: dados, credentials: 'same-origin',
                                    headers: { 'X-Requested-With': 'XMLHttpRequest' } })
         .then(function (resposta) {
            var json = (resposta.headers.get('Content-Type') || '').indexOf('json') !== -1;
            return (json ? resposta.json() : resposta.text()).then(function (corpo) { return { ok: resposta.ok, json: json, corpo: corpo }; });
         })
         .then(function (r) {
            origem.classList.remove('carregando');
            if (r.ok && r.json && r.corpo.ok) {
               // Recarrega no mesmo ponto da página, com o aviso "Reserva atualizada"
               try {
                  sessionStorage.setItem('rolagem-depois-da-acao', JSON.stringify({
                     caminho: location.pathname, y: window.scrollY, quando: Date.now(),
                  }));
               } catch (e) { /* sem sessionStorage: só abre no topo */ }
               window.location.reload();
               return;
            }
            var html = r.json ? '' : r.corpo;
            var doc = new DOMParser().parseFromString(html, 'text/html');
            var erros = Array.prototype.map.call(doc.querySelectorAll('.bloco-conflitos, .campo-erro'),
               function (e) { return e.textContent.trim(); }).filter(Boolean);
            var texto = erros.join(' ') || (r.json && r.corpo.erro) || 'Não foi possível mover a reserva.';
            if (!mesmoAssim && doc.querySelector('[name=confirmar_simultaneo]')) {
               perguntar('Mover mesmo assim?', texto, 'Mover mesmo assim', function () { mover(origem, alvo, true); });
               return;
            }
            window.Agenda.avisar(texto, 'error');
         })
         .catch(function () {
            origem.classList.remove('carregando');
            window.Agenda.avisar('Sem conexão com o servidor. Tente de novo.', 'error');
         });
   }


   var modal = document.getElementById('modal-novo');
   var form = modal && modal.querySelector('form[data-form-agendamento]');
   if (!form || !window.Agenda) return;

   var botaoModo = document.querySelector('[data-modo-selecao]');
   var dica = document.querySelector('[data-dica-selecao]');
   var barra = document.querySelector('[data-barra-selecao]');
   var resumo = document.querySelector('[data-resumo-selecao]');
   var selecionados = [];  // links "Livre" marcados, todos do mesmo ambiente
   var modoSelecao = false;

   function preencher(nome, valor) {
      var campo = form.querySelector('[name=' + nome + ']');
      if (campo) campo.value = valor;
      return campo;
   }

   function abrirReserva(data, ambiente, horarios) {
      form.reset();
      preencher('ambiente', ambiente);
      var campoData = preencher('data', data);
      form.dispatchEvent(new CustomEvent('preencher-horarios', { detail: { horarios: horarios } }));
      if (!form.querySelector('[data-horarios-extras]')) preencher('horario', horarios[0]);
      // A mudança de data/ambiente busca os horários ocupados e redesenha a lista,
      // mantendo os horários escolhidos
      if (campoData) campoData.dispatchEvent(new Event('change'));
      window.Agenda.abrirModal(modal);
   }

   function atualizarBarra() {
      if (!barra) return;
      barra.hidden = !selecionados.length;
      if (selecionados.length) {
         var horarios = selecionados.map(function (l) { return l.dataset.rotuloHorario; }).join(', ');
         resumo.textContent = selecionados.length + (selecionados.length === 1 ? ' horário em ' : ' horários em ') + selecionados[0].dataset.nomeAmbiente + ': ' + horarios;
      }
   }

   function limparSelecao() {
      selecionados.forEach(function (l) {
         l.classList.remove('celula-selecionada');
         if (modoSelecao) l.setAttribute('aria-pressed', 'false');
      });
      selecionados = [];
      atualizarBarra();
   }

   function alternar(link) {
      // Outro ambiente: recomeça a seleção nele
      if (selecionados.length && selecionados[0].dataset.ambiente !== link.dataset.ambiente) limparSelecao();
      var i = selecionados.indexOf(link);
      if (i === -1) {
         selecionados.push(link);
         link.classList.add('celula-selecionada');
         link.setAttribute('aria-pressed', 'true');
      } else {
         selecionados.splice(i, 1);
         link.classList.remove('celula-selecionada');
         link.setAttribute('aria-pressed', 'false');
      }
      // Em ordem de horário, como na grade
      var todos = Array.prototype.slice.call(document.querySelectorAll('[data-reservar]'));
      selecionados.sort(function (a, b) { return todos.indexOf(a) - todos.indexOf(b); });
      atualizarBarra();
   }

   if (botaoModo) {
      botaoModo.addEventListener('click', function () {
         modoSelecao = !modoSelecao;
         botaoModo.setAttribute('aria-pressed', String(modoSelecao));
         botaoModo.textContent = modoSelecao ? 'Cancelar seleção' : 'Selecionar vários horários';
         if (dica) dica.hidden = !modoSelecao;
         document.querySelectorAll('[data-reservar]').forEach(function (l) {
            if (modoSelecao) { l.setAttribute('role', 'button'); l.setAttribute('aria-pressed', 'false'); }
            else { l.removeAttribute('role'); l.removeAttribute('aria-pressed'); }
         });
         if (!modoSelecao) limparSelecao();
      });
   }
   document.querySelector('[data-limpar-selecao]')?.addEventListener('click', limparSelecao);
   document.querySelector('[data-concluir-selecao]')?.addEventListener('click', function () {
      if (!selecionados.length) return;
      abrirReserva(selecionados[0].dataset.data, selecionados[0].dataset.ambiente,
                   selecionados.map(function (l) { return l.dataset.horario; }));
   });

   // Veio da Agenda pública (?horario=...): abre a reserva desse horário, se ainda estiver livre
   var horarioPedido = endereco.searchParams.get('horario');
   if (horarioPedido) {
      var pedido = document.querySelector('[data-reservar][data-horario="' + horarioPedido + '"]' +
         (endereco.searchParams.get('ambiente') ? '[data-ambiente="' + endereco.searchParams.get('ambiente') + '"]' : ''));
      endereco.searchParams.delete('horario');
      history.replaceState(null, '', endereco);
      if (pedido) abrirReserva(pedido.dataset.data, pedido.dataset.ambiente, [pedido.dataset.horario]);
   }

   document.addEventListener('click', function (evento) {
      var link = evento.target.closest('[data-reservar]');
      if (!link) return;
      // Ctrl/clique do meio abre a Agenda em nova aba, como um link normal
      if (evento.ctrlKey || evento.metaKey || evento.shiftKey || evento.button !== 0) return;
      evento.preventDefault();
      if (modoSelecao) { alternar(link); return; }
      abrirReserva(link.dataset.data, link.dataset.ambiente, [link.dataset.horario]);
   });
   // ----- Hoje: botão "Mostrar passados" / "Ocultar passados" -----
   document.addEventListener('click', function (evento) {
      var botao = evento.target.closest('[data-mostrar-passados]');
      var tabela = document.querySelector('table.disponibilidade');
      if (!botao || !tabela) return;
      var oculto = tabela.classList.toggle('ocultar-passados');
      botao.setAttribute('aria-pressed', oculto ? 'false' : 'true');
      botao.querySelector('[data-texto-passados]').textContent =
         oculto ? botao.dataset.textoMostrar : botao.dataset.textoOcultar;
   });
})();
