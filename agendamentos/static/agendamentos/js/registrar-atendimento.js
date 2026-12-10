// Registrar atendimento: sugestões de problema e de solução conforme o equipamento escolhido (botões com ícone)
// e os atalhos de horário ("Agora", "Há 15 min"...). Um toque numa sugestão acrescenta a frase no campo
// (dá para tocar em mais de uma e escrever junto).
(function () {
   'use strict';

   // Atalhos de horário: preenchem "Quando foi" com a hora de agora menos os minutos do botão
   document.querySelectorAll('[data-quando-para]').forEach(function (grupo) {
      var campo = document.getElementById(grupo.getAttribute('data-quando-para'));
      if (!campo) return;
      grupo.addEventListener('click', function (evento) {
         var botao = evento.target.closest('[data-minutos]');
         if (!botao) return;
         var d = new Date(Date.now() - Number(botao.getAttribute('data-minutos')) * 60000);
         function dois(n) { return String(n).padStart(2, '0'); }
         campo.value = d.getFullYear() + '-' + dois(d.getMonth() + 1) + '-' + dois(d.getDate()) + 'T' + dois(d.getHours()) + ':' + dois(d.getMinutes());
         campo.dispatchEvent(new Event('change', { bubbles: true }));
      });
   });

   // Turma no lugar da sala (10/12/2026): busca com lista própria, em que cada turma mostra a sua sala em cinza
   // (um <select> comum não deixa parte do texto em cinza). O <select> continua sendo o que vai no envio;
   // sem JavaScript, ele aparece com "71 · Sala 5". O Segmento, ao lado, filtra a lista.
   var turma = document.getElementById('id_turma');
   var combo = document.querySelector('[data-combo-turma-chamado]');
   var fonteTurmas = document.getElementById('turmas-do-registrar');
   if (turma && combo && fonteTurmas) {
      var turmas = JSON.parse(fonteTurmas.textContent);
      var porId = {};
      turmas.forEach(function (t) { porId[t.id] = t; });
      var segmento = document.getElementById('id_segmento');
      var entrada = combo.querySelector('[role=combobox]');
      var lista = combo.querySelector('[role=listbox]');
      var salaAvulsa = document.querySelector('[data-sala-avulsa]');
      var campoSala = document.getElementById('id_sala');
      var rotulo = document.querySelector('label[for="' + turma.id + '"]');
      var termo = '';
      var ativa = -1;
      var opcoes = [];

      var normalizar = function (texto) {
         return String(texto).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
      };
      var textoDaEscolhida = function () {
         var t = porId[turma.value];
         return t ? t.nome + (t.sala ? ' · ' + t.sala : ' · sem sala') : '';
      };
      // Turma sem sala: abre o campo Sala; turma com sala: o fecha (a sala vem da turma)
      var acertarSala = function () {
         if (!salaAvulsa) return;
         var t = porId[turma.value];
         if (t && !t.sala) {
            salaAvulsa.hidden = false;
         } else if (t) {
            salaAvulsa.hidden = true;
            if (campoSala) campoSala.value = '';
         }
      };
      var destacar = function (posicao) {
         opcoes.forEach(function (o) { o.elemento.classList.remove('ativa'); });
         if (!opcoes.length || posicao < 0) { ativa = -1; entrada.removeAttribute('aria-activedescendant'); return; }
         ativa = Math.min(posicao, opcoes.length - 1);
         var el = opcoes[ativa].elemento;
         el.classList.add('ativa');
         entrada.setAttribute('aria-activedescendant', el.id);
         // Rola só a lista (scrollIntoView rolaria a página junto e tiraria a opção de baixo do dedo)
         var topo = el.offsetTop, fundo = topo + el.offsetHeight;
         if (topo < lista.scrollTop) lista.scrollTop = topo;
         else if (fundo > lista.scrollTop + lista.clientHeight) lista.scrollTop = fundo - lista.clientHeight;
      };
      var desenhar = function () {
         lista.innerHTML = '';
         opcoes = [];
         var busca = normalizar(termo.trim());
         var filtro = segmento ? segmento.value : '';
         var grupoAtual = null;
         turmas.forEach(function (t, n) {
            if (filtro && t.segmento !== filtro) return;
            if (busca && normalizar(t.nome + ' ' + t.sala).indexOf(busca) === -1) return;
            if (!filtro && t.grupo !== grupoAtual) {
               grupoAtual = t.grupo;
               var titulo = document.createElement('li');
               titulo.className = 'combo-grupo';
               titulo.setAttribute('role', 'presentation');
               titulo.textContent = t.grupo;
               lista.appendChild(titulo);
            }
            var li = document.createElement('li');
            li.setAttribute('role', 'option');
            li.id = entrada.id + '-opcao-' + n;
            li.className = 'combo-opcao-sala';
            li.setAttribute('aria-selected', t.id === turma.value ? 'true' : 'false');
            var nome = document.createElement('span');
            nome.textContent = t.nome;
            var sala = document.createElement('span');
            sala.className = 'combo-detalhe';
            sala.textContent = t.sala || 'sem sala';
            li.appendChild(nome);
            li.appendChild(sala);
            li.addEventListener('mousedown', function (e) { e.preventDefault(); escolher(t.id); });
            lista.appendChild(li);
            opcoes.push({ valor: t.id, elemento: li });
         });
         if (!opcoes.length) {
            var nada = document.createElement('li');
            nada.className = 'combo-vazio';
            nada.setAttribute('role', 'presentation');
            nada.textContent = termo.trim() ? 'Nenhuma turma com "' + termo.trim() + '"' : 'Nenhuma turma neste segmento';
            lista.appendChild(nada);
         }
         var atual = opcoes.findIndex(function (o) { return o.valor === turma.value; });
         destacar(termo.trim() ? 0 : atual);
      };
      var abrir = function () {
         if (!lista.hidden) return;
         desenhar();
         lista.hidden = false;
         entrada.setAttribute('aria-expanded', 'true');
      };
      var fechar = function () {
         lista.hidden = true;
         entrada.setAttribute('aria-expanded', 'false');
         entrada.removeAttribute('aria-activedescendant');
      };
      var escolher = function (valor) {
         turma.value = valor;
         if (segmento && valor && porId[valor]) segmento.value = porId[valor].segmento;
         termo = '';
         entrada.value = textoDaEscolhida();
         fechar();
         acertarSala();
      };

      // Com JavaScript: some o <select>, e o rótulo passa a apontar para a busca
      turma.hidden = true;
      combo.hidden = false;
      if (rotulo) rotulo.setAttribute('for', entrada.id);
      if (turma.value && segmento && !segmento.value && porId[turma.value]) segmento.value = porId[turma.value].segmento;
      entrada.value = textoDaEscolhida();

      entrada.addEventListener('focus', function () { entrada.select(); abrir(); });
      entrada.addEventListener('click', abrir);
      entrada.addEventListener('input', function () {
         termo = entrada.value;
         if (lista.hidden) { lista.hidden = false; entrada.setAttribute('aria-expanded', 'true'); }
         desenhar();
      });
      entrada.addEventListener('keydown', function (e) {
         if (e.key === 'ArrowDown') { e.preventDefault(); abrir(); destacar(ativa + 1); }
         else if (e.key === 'ArrowUp') { e.preventDefault(); abrir(); destacar(Math.max(ativa - 1, 0)); }
         else if (e.key === 'Enter') {
            if (!lista.hidden && ativa >= 0) { e.preventDefault(); escolher(opcoes[ativa].valor); }
         } else if (e.key === 'Escape') { termo = ''; entrada.value = textoDaEscolhida(); fechar(); }
      });
      // Ao sair sem escolher, volta a mostrar a turma escolhida (o texto digitado não vale como escolha)
      entrada.addEventListener('blur', function () { termo = ''; entrada.value = textoDaEscolhida(); fechar(); });
      if (segmento) {
         segmento.addEventListener('change', function () {
            var t = porId[turma.value];
            if (t && segmento.value && t.segmento !== segmento.value) {
               turma.value = '';
               entrada.value = '';
            }
            if (!lista.hidden) desenhar();
         });
      }
   }

   // "Mostrar mais": revela os equipamentos menos usados (a partir de "Interface de áudio") e some
   document.querySelectorAll('[data-mostrar-equipamentos]').forEach(function (botao) {
      botao.addEventListener('click', function () {
         botao.closest('fieldset').querySelectorAll('[data-equipamento-extra]').forEach(function (rotulo) {
            rotulo.hidden = false;
         });
         botao.setAttribute('aria-expanded', 'true');
         botao.hidden = true;
         var primeiro = botao.closest('fieldset').querySelector('[data-equipamento-extra] input');
         if (primeiro) primeiro.focus();
      });
   });

   var fonte = document.getElementById('sugestoes-atendimento');
   var opcoes = document.querySelectorAll('input[name="tipo"]');
   if (!fonte || !opcoes.length) return;
   var dados = JSON.parse(fonte.textContent);
   var grupos = document.querySelectorAll('[data-sugestoes]');

   function tipoEscolhido() {
      var marcado = document.querySelector('input[name="tipo"]:checked');
      return marcado ? marcado.value : '';
   }

   function acrescentar(campo, frase) {
      var atual = campo.value.trim();
      if (atual.toLowerCase().indexOf(frase.toLowerCase()) !== -1) return;
      if (!atual) {
         campo.value = frase;
      } else {
         campo.value = atual + (/[.!?;]$/.test(atual) ? ' ' : '. ') + frase;
      }
      campo.dispatchEvent(new Event('input', { bubbles: true }));
   }

   function desenhar() {
      var tipo = tipoEscolhido();
      grupos.forEach(function (grupo) {
         var campo = document.getElementById(grupo.getAttribute('data-campo'));
         var frases = tipo ? (dados[grupo.getAttribute('data-sugestoes')] || {})[tipo] || [] : [];
         grupo.textContent = '';
         grupo.hidden = !frases.length || !campo;
         frases.forEach(function (frase) {
            var botao = document.createElement('button');
            botao.type = 'button';
            botao.className = 'sugestao';
            botao.textContent = frase;
            botao.addEventListener('click', function () {
               acrescentar(campo, frase);
               campo.focus();
            });
            grupo.appendChild(botao);
         });
      });
   }

   opcoes.forEach(function (opcao) { opcao.addEventListener('change', desenhar); });
   desenhar();
})();
