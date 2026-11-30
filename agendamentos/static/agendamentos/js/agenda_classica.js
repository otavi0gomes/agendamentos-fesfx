// Agenda clássica "como numa planilha": num horário Livre, clicar em Turma ou Aula (ou chegar pelo
// teclado e apertar Enter ou começar a digitar) vira campo ali mesmo (o administrador também digita o
// professor; Prof. e Turma têm a lista de sugestões). Enter na Aula grava e desce para
// o próximo horário livre; Esc desiste; as setas para cima e para baixo andam entre as células.
// A gravação usa as mesmas regras da janela de nova reserva (views/agenda.py: reserva_rapida).
(function () {
   'use strict';
   var raiz = document.querySelector('.agenda-classica');
   if (!raiz || !raiz.dataset.urlReservaRapida) return;
   var url = raiz.dataset.urlReservaRapida;
   var meuNome = raiz.dataset.meuNome || '';
   var token = document.querySelector('input[name=csrfmiddlewaretoken]');
   var turmaSugerida = raiz.dataset.turmaSugerida || '';

   // Turmas: as mesmas da janela de nova reserva (já filtradas pelas turmas ligadas à conta)
   var grupos = [];
   try { grupos = JSON.parse(document.getElementById('turmas-dados').textContent) || []; } catch (e) { grupos = []; }
   function turmasDoAno(ano) {
      var lista = [];
      grupos.forEach(function (grupo) {
         if (String(grupo.ano) !== String(ano)) return;
         grupo.turmas.forEach(function (turma) { lista.push({ id: turma.id, rotulo: turma.rotulo, segmento: grupo.nome }); });
      });
      return lista;
   }
   // Professores (só o administrador digita o professor): as sugestões do campo Prof.
   var professores = [];
   try { professores = JSON.parse(document.getElementById('professores-classica').textContent) || []; } catch (e) { professores = []; }
   // O nome digitado: o exato ou, se só um começar assim, esse
   function acharNaLista(lista, texto, campo) {
      var procurado = simples(texto);
      if (!procurado) return null;
      var exato = lista.filter(function (item) { return simples(item[campo]) === procurado; });
      if (exato.length === 1) return exato[0];
      var comeco = lista.filter(function (item) { return simples(item[campo]).indexOf(procurado) === 0; });
      return comeco.length === 1 ? comeco[0] : null;
   }

   function simples(texto) {
      return (texto || '').trim().toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
   }
   function acharTurma(texto, ano) { return acharNaLista(turmasDoAno(ano), texto, 'rotulo'); }

   // ----- Lista de sugestões própria (a do navegador, datalist, abria fora do lugar) -----
   // Uma só para a página, presa logo abaixo da célula que está sendo digitada
   var caixa = document.createElement('ul');
   caixa.className = 'classica-sugestoes';
   caixa.id = 'classica-sugestoes';
   caixa.setAttribute('role', 'listbox');
   caixa.hidden = true;
   document.body.appendChild(caixa);
   var aberta = null;  // {campo, itens, ativo}
   caixa.addEventListener('mousedown', function (e) { e.preventDefault(); });  // o campo não perde o foco
   caixa.addEventListener('click', function (e) {
      var li = e.target.closest('li');
      if (li && aberta) escolher(Number(li.dataset.indice));
   });
   function posicionar() {
      if (!aberta) return;
      var r = aberta.campo.parentNode.getBoundingClientRect();
      caixa.style.setProperty('top', (r.bottom + window.scrollY) + 'px');
      caixa.style.setProperty('left', (r.left + window.scrollX) + 'px');
      caixa.style.setProperty('width', r.width + 'px');
   }
   function fecharSugestoes() {
      if (aberta) aberta.campo.setAttribute('aria-expanded', 'false');
      aberta = null;
      caixa.hidden = true;
   }
   // As que começam com o texto primeiro, depois as que o contêm
   function filtrar(nomes, texto) {
      var q = simples(texto);
      if (!q) return nomes.slice(0, 60);
      var comeco = [], meio = [];
      nomes.forEach(function (n) {
         var i = simples(n).indexOf(q);
         if (i === 0) comeco.push(n);
         else if (i > 0) meio.push(n);
      });
      return comeco.concat(meio).slice(0, 60);
   }
   function mostrarSugestoes(campo, fonte) {
      var itens = filtrar(fonte(), campo.value);
      if (!itens.length || (itens.length === 1 && simples(itens[0]) === simples(campo.value))) { fecharSugestoes(); return; }
      aberta = { campo: campo, itens: itens, ativo: -1 };
      caixa.textContent = '';
      itens.forEach(function (nome, i) {
         var li = document.createElement('li');
         li.id = 'classica-sugestao-' + i;
         li.setAttribute('role', 'option');
         li.dataset.indice = i;
         li.textContent = nome;
         caixa.appendChild(li);
      });
      campo.setAttribute('aria-expanded', 'true');
      campo.removeAttribute('aria-activedescendant');
      caixa.hidden = false;
      posicionar();
   }
   function marcarAtivo(i) {
      aberta.ativo = i;
      caixa.querySelectorAll('li').forEach(function (li, j) {
         li.classList.toggle('ativo', j === i);
         li.setAttribute('aria-selected', j === i ? 'true' : 'false');
      });
      var li = caixa.children[i];
      if (li) {
         li.scrollIntoView({ block: 'nearest' });
         aberta.campo.setAttribute('aria-activedescendant', li.id);
      }
   }
   function escolher(i) {
      if (!aberta || !aberta.itens[i]) return;
      aberta.campo.value = aberta.itens[i];
      fecharSugestoes();
   }
   // Setas, Enter e Esc com a lista aberta; devolve true quando a tecla foi só da lista
   function teclaNaLista(e) {
      if (!aberta || aberta.campo !== e.target) return false;
      var n = aberta.itens.length;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
         e.preventDefault();
         marcarAtivo(((aberta.ativo + (e.key === 'ArrowDown' ? 1 : -1)) % n + n) % n);
         return true;
      }
      if (e.key === 'Escape') { e.preventDefault(); fecharSugestoes(); return true; }
      // Enter ou Tab com uma sugestão marcada: escolhe e segue (Enter passa para o próximo campo)
      if ((e.key === 'Enter' || e.key === 'Tab') && aberta.ativo >= 0) escolher(aberta.ativo);
      else if (e.key === 'Enter' || e.key === 'Tab') fecharSugestoes();
      return false;
   }
   window.addEventListener('resize', posicionar);
   window.addEventListener('scroll', posicionar, { passive: true });

   // A turma sugerida (a da última reserva da pessoa), se valer para o ano da data
   function sugestaoDeTurma(ano) {
      if (!turmaSugerida) return null;
      return turmasDoAno(ano).filter(function (t) { return String(t.id) === turmaSugerida; })[0] || null;
   }
   // Passar o mouse num horário livre mostra, apagadas, as sugestões de Prof. e Turma
   function marcarSugestoes() {
      raiz.querySelectorAll('[data-celula-planilha]').forEach(function (bloco) {
         var p = partes(bloco), turma = sugestaoDeTurma(bloco.dataset.data.slice(0, 4));
         if (meuNome) p.prof.dataset.sugestao = meuNome;
         if (turma) p.turma.dataset.sugestao = turma.rotulo;
      });
   }

   function partes(bloco) {
      var dds = bloco.querySelectorAll('.classica-dados dd');
      return { prof: dds[0], turma: dds[1], aula: dds[2], erro: bloco.querySelector('[data-erro-celula]') };
   }
   function mostrarErro(bloco, texto) {
      var erro = partes(bloco).erro;
      if (!erro) return;
      erro.textContent = texto || '';
      erro.hidden = !texto;
   }
   function entrada(dd) { return dd.querySelector('input'); }

   function editar(bloco, campo, textoInicial) {
      var p = partes(bloco);
      if (!bloco.classList.contains('classica-editando')) {
         bloco.classList.add('classica-editando');
         var campos = [['turma', 'Turma'], ['aula', 'Aula']];
         if (professores.length) campos.unshift(['prof', 'Professor']);
         else {
            p.prof.textContent = meuNome;
            p.prof.classList.add('classica-prof');
         }
         campos.forEach(function (par) {
            var dd = p[par[0]];
            var campoTexto = document.createElement('input');
            campoTexto.type = 'text';
            campoTexto.className = 'classica-entrada';
            campoTexto.placeholder = dd.dataset.sugestao ? dd.dataset.sugestao : par[1];
            campoTexto.setAttribute('aria-label', par[1]);
            campoTexto.autocomplete = 'off';
            var fonte = null;
            if (par[0] === 'turma') {
               var ano = bloco.dataset.data.slice(0, 4);
               fonte = function () { return turmasDoAno(ano).map(function (t) { return t.rotulo; }); };
            } else if (par[0] === 'prof') {
               fonte = function () { return professores.map(function (pr) { return pr.nome; }); };
            } else campoTexto.maxLength = 100;
            if (fonte) {
               campoTexto.setAttribute('role', 'combobox');
               campoTexto.setAttribute('aria-autocomplete', 'list');
               campoTexto.setAttribute('aria-controls', 'classica-sugestoes');
               campoTexto.setAttribute('aria-expanded', 'false');
               campoTexto.addEventListener('input', function () { mostrarSugestoes(campoTexto, fonte); });
               campoTexto.addEventListener('focus', function () { mostrarSugestoes(campoTexto, fonte); });
               campoTexto.addEventListener('blur', function () { if (aberta && aberta.campo === campoTexto) fecharSugestoes(); });
            }
            dd.tabIndex = -1;
            dd.appendChild(campoTexto);
            campoTexto.addEventListener('keydown', function (e) { teclaNoCampo(e, bloco, par[0]); });
            campoTexto.addEventListener('input', function () { mostrarErro(bloco, ''); });
         });
      }
      var alvo = entrada(p[campo]);
      if (textoInicial) alvo.value = textoInicial;
      alvo.focus();
      if (!textoInicial) alvo.select();
   }

   function desistir(bloco) {
      fecharSugestoes();
      var p = partes(bloco);
      bloco.classList.remove('classica-editando');
      p.prof.textContent = '';
      p.prof.classList.remove('classica-prof');
      [p.prof, p.turma, p.aula].forEach(function (dd) {
         dd.textContent = '';
         if (dd.classList.contains('classica-campo')) dd.tabIndex = 0;
      });
      mostrarErro(bloco, '');
   }

   function teclaNoCampo(e, bloco, campo) {
      e.stopPropagation();  // as setas não trocam o dia enquanto se digita
      if (teclaNaLista(e)) return;
      if (e.key === 'Escape') {
         e.preventDefault();
         desistir(bloco);
         partes(bloco)[campo].focus();
      } else if (e.key === 'Enter') {
         e.preventDefault();
         if (campo === 'prof') entrada(partes(bloco).turma).focus();
         else if (campo === 'turma') entrada(partes(bloco).aula).focus();
         else salvar(bloco, true);
      }
   }

   function salvar(bloco, descer) {
      if (bloco.classList.contains('classica-salvando')) return;
      var p = partes(bloco);
      // Turma em branco: vale a sugerida (a que aparece apagada no campo)
      var turmaTexto = entrada(p.turma).value.trim() || p.turma.dataset.sugestao || '', aula = entrada(p.aula).value.trim();
      var professor = null, campoProf = entrada(p.prof);
      if (campoProf && campoProf.value.trim()) {
         professor = acharNaLista(professores, campoProf.value, 'nome');
         if (!professor) {
            mostrarErro(bloco, 'Professor não encontrado: escolha um da lista (em branco, fica no seu nome).');
            campoProf.focus();
            return;
         }
      }
      var turma = acharTurma(turmaTexto, bloco.dataset.data.slice(0, 4));
      if (!turma) {
         mostrarErro(bloco, turmaTexto.trim() ? 'Turma não encontrada: escolha uma da lista.' : 'Falta a turma.');
         entrada(p.turma).focus();
         return;
      }
      if (!aula) {
         mostrarErro(bloco, 'Falta a aula.');
         entrada(p.aula).focus();
         return;
      }
      var dados = new FormData();
      dados.append('data', bloco.dataset.data);
      dados.append('ambiente', bloco.dataset.ambiente);
      dados.append('horario', bloco.dataset.horario);
      dados.append('turma', turma.id);
      dados.append('aula', aula);
      if (professor) dados.append('para', professor.id);
      bloco.classList.add('classica-salvando');
      fetch(url, {
         method: 'POST', body: dados, credentials: 'same-origin',
         headers: { 'X-CSRFToken': token ? token.value : '', 'X-Requested-With': 'XMLHttpRequest' },
      }).then(function (resposta) {
         return resposta.json().catch(function () { return { ok: false, erro: 'Não deu para reservar. Tente de novo.' }; });
      }).then(function (j) {
         bloco.classList.remove('classica-salvando');
         if (!j.ok) {
            mostrarErro(bloco, j.erro || 'Não deu para reservar.');
            entrada(p.aula).focus();
            return;
         }
         var proxima = descer ? proximoCampo(p.aula, 1, professores.length ? 'prof' : 'turma') : null;
         gravada(bloco, j);
         if (window.Agenda && window.Agenda.avisar) window.Agenda.avisar(j.mensagem || 'Reserva criada.', 'success');
         if (proxima) proxima.focus();
      }).catch(function () {
         bloco.classList.remove('classica-salvando');
         mostrarErro(bloco, 'Sem conexão com o sistema. Tente de novo.');
      });
   }

   // A célula vira "Ocupado · você", como as reservas que já estavam na página
   function gravada(bloco, j) {
      fecharSugestoes();
      var p = partes(bloco);
      bloco.classList.remove('classica-editando', 'classica-livre-bloco');
      bloco.classList.add('classica-ocupado', 'classica-gravada');
      if (j.minha !== false) bloco.classList.add('classica-minha');
      delete bloco.dataset.celulaPlanilha;
      var status = bloco.querySelector('.classica-status');
      var link = document.createElement('a');
      link.className = 'classica-status';
      link.href = j.editar + '?voltar=' + encodeURIComponent(location.pathname + location.search);
      link.title = 'Alterar esta reserva';
      link.textContent = j.minha === false ? 'Ocupado' : 'Ocupado · você';
      if (status) status.replaceWith(link);
      p.prof.classList.remove('classica-prof');
      [[p.prof, j.professor], [p.turma, j.turma], [p.aula, j.aula]].forEach(function (par) {
         var dd = par[0];
         dd.textContent = par[1];
         dd.className = '';
         ['data-campo', 'data-sugestao', 'tabindex', 'role', 'aria-label', 'title'].forEach(function (a) { dd.removeAttribute(a); });
      });
      if (p.erro) p.erro.remove();
   }

   // Setas: as células em ordem de leitura de cada coluna (Turma, Aula, Turma, Aula...);
   // tipo limita a um campo (ex.: depois de gravar, desce para a próxima Turma)
   function proximoCampo(atual, passo, tipo) {
      var coluna = atual.closest('.classica-coluna');
      var campos = Array.prototype.slice.call(coluna.querySelectorAll('.classica-campo'));
      var i = campos.indexOf(atual) + passo;
      while (i >= 0 && i < campos.length) {
         if (!tipo || campos[i].dataset.campo === tipo) return campos[i];
         i += passo;
      }
      return null;
   }

   marcarSugestoes();

   raiz.addEventListener('click', function (e) {
      var dd = e.target.closest('.classica-campo');
      if (!dd || e.target.closest('input')) return;
      var bloco = dd.closest('[data-celula-planilha]');
      if (bloco) editar(bloco, dd.dataset.campo);
   });
   raiz.addEventListener('keydown', function (e) {
      var dd = e.target.classList && e.target.classList.contains('classica-campo') ? e.target : null;
      if (!dd) return;
      var bloco = dd.closest('[data-celula-planilha]');
      if (!bloco) return;
      if (e.key === 'Enter' || e.key === 'F2') {
         e.preventDefault();
         editar(bloco, dd.dataset.campo);
      } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
         e.preventDefault();
         var outro = proximoCampo(dd, e.key === 'ArrowDown' ? 1 : -1);
         if (outro) outro.focus();
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
         e.stopPropagation();  // numa célula, as setas para o lado não trocam o dia
      } else if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey && e.key !== ' ') {
         // Começar a digitar já escreve na célula, como no Excel
         e.preventDefault();
         e.stopPropagation();  // a tecla vira texto, não atalho
         editar(bloco, dd.dataset.campo, e.key);
      }
   });
   // Saiu da célula: grava se Turma e Aula estão preenchidas; vazias, desiste; só uma, avisa
   raiz.addEventListener('focusout', function (e) {
      var bloco = e.target.closest && e.target.closest('.classica-editando');
      if (!bloco) return;
      setTimeout(function () {
         if (bloco.contains(document.activeElement) || !bloco.classList.contains('classica-editando')) return;
         var p = partes(bloco);
         var turma = entrada(p.turma).value.trim(), aula = entrada(p.aula).value.trim();
         var prof = entrada(p.prof) ? entrada(p.prof).value.trim() : '';
         if (!turma && !aula && !prof) desistir(bloco);
         else if ((turma || p.turma.dataset.sugestao) && aula) salvar(bloco, false);
         else mostrarErro(bloco, aula ? 'Falta a turma (Esc desiste).' : 'Falta a aula (Esc desiste).');
      }, 120);
   });
})();
