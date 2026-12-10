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
   // As turmas sugeridas na célula: com um professor ligado a turmas no Prof., só as dele (10/12/2026);
   // a turma que a reserva já tem continua na lista
   function turmasDoBloco(bloco, ano) {
      var lista = turmasDoAno(ano);
      var campoProf = entrada(partes(bloco).prof);
      var prof = campoProf && campoProf.value.trim() ? acharNaLista(professores, campoProf.value, 'nome') : null;
      if (!prof || !prof.turmas || !prof.turmas.length) return lista;
      return lista.filter(function (t) { return prof.turmas.indexOf(t.id) !== -1 || String(t.id) === String(bloco.dataset.turmaId || ''); });
   }
   // Os professores sugeridos no Prof.: com a Turma já digitada, só os ligados a ela (10/12/2026);
   // se nenhum professor estiver ligado a essa turma, todos
   function professoresDoBloco(bloco) {
      var campoTurma = entrada(partes(bloco).turma);
      var turma = campoTurma && campoTurma.value.trim() ? acharTurma(campoTurma.value, bloco.dataset.data.slice(0, 4)) : null;
      if (!turma) return professores;
      var daTurma = professores.filter(function (pr) { return pr.turmas && pr.turmas.indexOf(turma.id) !== -1; });
      return daTurma.length ? daTurma : professores;
   }
   // A turma sugerida (apagada) só vale se for do professor digitado
   function sugestaoDoBloco(bloco) {
      var dd = partes(bloco).turma, rotulo = dd.dataset.sugestao || '';
      if (!rotulo) return '';
      var ok = turmasDoBloco(bloco, bloco.dataset.data.slice(0, 4)).some(function (t) { return t.rotulo === rotulo; });
      return ok ? rotulo : '';
   }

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
               fonte = function () { return turmasDoBloco(bloco, ano).map(function (t) { return t.rotulo; }); };
            } else if (par[0] === 'prof') {
               fonte = function () { return professoresDoBloco(bloco).map(function (pr) { return pr.nome; }); };
            } else campoTexto.maxLength = 100;
            if (fonte) {
               campoTexto.setAttribute('role', 'combobox');
               campoTexto.setAttribute('aria-autocomplete', 'list');
               campoTexto.setAttribute('aria-controls', 'classica-sugestoes');
               campoTexto.setAttribute('aria-expanded', 'false');
               campoTexto.addEventListener('input', function () { mostrarSugestoes(campoTexto, fonte); });
               campoTexto.addEventListener('focus', function () {
                  if (par[0] === 'turma') campoTexto.placeholder = sugestaoDoBloco(bloco) || 'Turma';
                  mostrarSugestoes(campoTexto, fonte);
               });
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

   // Devolve uma promessa com true (gravou) ou false, para o colar de várias linhas ir uma de cada vez
   function salvar(bloco, descer) {
      if (bloco.classList.contains('classica-salvando')) return Promise.resolve(false);
      var p = partes(bloco);
      // Turma em branco: vale a sugerida (a que aparece apagada no campo)
      var turmaTexto = entrada(p.turma).value.trim() || sugestaoDoBloco(bloco), aula = entrada(p.aula).value.trim();
      var professor = null, campoProf = entrada(p.prof);
      if (campoProf && campoProf.value.trim()) {
         professor = acharNaLista(professores, campoProf.value, 'nome');
         if (!professor) {
            mostrarErro(bloco, 'Professor não encontrado: escolha um da lista (em branco, fica no seu nome).');
            campoProf.focus();
            return Promise.resolve(false);
         }
      }
      var turma = acharTurma(turmaTexto, bloco.dataset.data.slice(0, 4));
      if (!turma) {
         mostrarErro(bloco, turmaTexto.trim() ? 'Turma não encontrada: escolha uma da lista.' : 'Falta a turma.');
         entrada(p.turma).focus();
         return Promise.resolve(false);
      }
      if (!aula) {
         mostrarErro(bloco, 'Falta a aula.');
         entrada(p.aula).focus();
         return Promise.resolve(false);
      }
      var dados = new FormData();
      dados.append('data', bloco.dataset.data);
      dados.append('ambiente', bloco.dataset.ambiente);
      dados.append('horario', bloco.dataset.horario);
      dados.append('turma', turma.id);
      dados.append('aula', aula);
      if (professor) dados.append('para', professor.id);
      bloco.classList.add('classica-salvando');
      return fetch(url, {
         method: 'POST', body: dados, credentials: 'same-origin',
         headers: { 'X-CSRFToken': token ? token.value : '', 'X-Requested-With': 'XMLHttpRequest' },
      }).then(function (resposta) {
         return resposta.json().catch(function () { return { ok: false, erro: 'Não deu para reservar. Tente de novo.' }; });
      }).then(function (j) {
         bloco.classList.remove('classica-salvando');
         if (!j.ok) {
            mostrarErro(bloco, j.erro || 'Não deu para reservar.');
            entrada(p.aula).focus();
            return false;
         }
         var proxima = descer ? proximoCampo(p.aula, 1, professores.length ? 'prof' : 'turma') : null;
         lembrar({ tipo: 'criada', id: j.id, hora: horaDoBloco(bloco) });
         gravada(bloco, j);
         if (window.Agenda && window.Agenda.avisar) window.Agenda.avisar(j.mensagem || 'Reserva criada.', 'success');
         if (proxima) proxima.focus();
         return true;
      }).catch(function () {
         bloco.classList.remove('classica-salvando');
         mostrarErro(bloco, 'Sem conexão com o sistema. Tente de novo.');
         return false;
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
      var hora = (bloco.querySelector('.classica-hora span') || {}).textContent || '';
      // Já pode ser mudada e copiada ali mesmo, como as que vieram com a página
      if (j.edicao) {
         bloco.dataset.edicaoRapida = j.edicao;
         bloco.dataset.copiar = '';
         bloco.dataset.turmaId = j.turma_id;
         bloco.dataset.profId = j.prof_id;
         bloco.tabIndex = 0;
         bloco.setAttribute('aria-label', hora + ', ' + j.turma + ', ' + j.aula + '. Ctrl+C copia');
      }
      [[p.prof, j.professor, 'o professor'], [p.turma, j.turma, 'a turma'], [p.aula, j.aula, 'a aula']].forEach(function (par) {
         var dd = par[0];
         dd.textContent = par[1];
         dd.removeAttribute('data-sugestao');
         if (j.edicao && dd.classList.contains('classica-campo')) {
            dd.tabIndex = 0;
            dd.setAttribute('aria-label', 'Mudar ' + par[2] + ', ' + hora);
            dd.title = 'Clique para mudar';
            return;
         }
         dd.className = '';
         ['data-campo', 'tabindex', 'role', 'aria-label', 'title'].forEach(function (a) { dd.removeAttribute(a); });
      });
      if (p.erro) { p.erro.textContent = ''; p.erro.hidden = true; }
   }

   // Setas: as células em ordem de leitura de cada coluna (Turma, Aula, Turma, Aula...);
   // tipo limita a um campo (ex.: depois de gravar, desce para a próxima Turma)
   function proximoCampo(atual, passo, tipo) {
      var coluna = atual.closest('.classica-coluna');
      var campos = Array.prototype.slice.call(coluna.querySelectorAll('.classica-campo'));
      var i = campos.indexOf(atual) + passo;
      while (i >= 0 && i < campos.length) {
         // Com tipo (depois de gravar), só os horários livres; sem tipo (setas), todas as células
         if (!tipo || (campos[i].dataset.campo === tipo && campos[i].closest('[data-celula-planilha]'))) return campos[i];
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
      var bloco = e.target.closest && e.target.closest('[data-celula-planilha].classica-editando');
      if (!bloco) return;
      setTimeout(function () {
         if (bloco.contains(document.activeElement) || !bloco.classList.contains('classica-editando')) return;
         var p = partes(bloco);
         var turma = entrada(p.turma).value.trim(), aula = entrada(p.aula).value.trim();
         var prof = entrada(p.prof) ? entrada(p.prof).value.trim() : '';
         if (!turma && !aula && !prof) desistir(bloco);
         else if ((turma || sugestaoDoBloco(bloco)) && aula) salvar(bloco, false);
         else mostrarErro(bloco, aula ? 'Falta a turma (Esc desiste).' : 'Falta a aula (Esc desiste).');
      }, 120);
   });
   // ----- Copiar e colar, como células (10/12/2026; docs/REGRAS.md, Agenda clássica) -----
   // Ctrl+C num horário ocupado (cujos dados a pessoa vê) copia Prof., Turma e Aula; Ctrl+V num horário livre cria
   // a reserva com eles. Também aceita linhas coladas do Excel ou do Google Planilhas ("Turma ⇥ Aula" ou
   // "Prof. ⇥ Turma ⇥ Aula"): cada linha vai para o próximo horário livre da coluna.
   var copiado = null;  // {texto, linhas: [{profId, prof, turmaId, turma, aula}]}

   function dadosDoBloco(bloco) {
      var dds = bloco.querySelectorAll('.classica-dados dd');
      return {
         profId: bloco.dataset.profId || '', prof: (dds[0] && dds[0].textContent.trim()) || '',
         turmaId: bloco.dataset.turmaId || '', turma: (dds[1] && dds[1].textContent.trim()) || '',
         aula: (dds[2] && dds[2].textContent.trim()) || '',
      };
   }
   function textoDaLinha(linha) { return [linha.prof, linha.turma, linha.aula].join('\t'); }
   function marcarCopiado(bloco) {
      raiz.querySelectorAll('.classica-copiada').forEach(function (b) { b.classList.remove('classica-copiada'); });
      if (bloco) bloco.classList.add('classica-copiada');
   }
   function blocoParaCopiar() {
      var ativo = document.activeElement;
      if (!ativo || !ativo.closest || !raiz.contains(ativo) || ativo.tagName === 'INPUT') return null;  // no campo, copia o texto
      return ativo.closest('[data-copiar]');
   }
   function copiar(bloco, evento) {
      var linha = dadosDoBloco(bloco);
      // A tecla e o evento "copy" podem chegar juntos: o segundo só põe o texto na área de transferência
      var repetido = copiado && copiado.bloco === bloco && Date.now() - copiado.quando < 800;
      copiado = { texto: textoDaLinha(linha), linhas: [linha], bloco: bloco, quando: Date.now() };
      marcarCopiado(bloco);
      if (evento && evento.clipboardData) {
         evento.clipboardData.setData('text/plain', copiado.texto);
         evento.preventDefault();
      } else if (navigator.clipboard && navigator.clipboard.writeText) {
         navigator.clipboard.writeText(copiado.texto).catch(function () {});
      }
      if (!repetido && window.Agenda && window.Agenda.avisar) {
         window.Agenda.avisar('Copiado: ' + linha.turma + ' · ' + linha.aula + '. Clique num horário livre e aperte Ctrl+V.', 'info');
      }
   }

   // Clicar num horário ocupado seleciona o bloco (para o Ctrl+C), sem atrapalhar o link "Ocupado"
   raiz.addEventListener('click', function (e) {
      var bloco = e.target.closest('[data-copiar]');
      if (bloco && !e.target.closest('a, button, form, input, .classica-campo')) bloco.focus({ preventScroll: true });
   });
   // Sem texto selecionado, alguns navegadores não disparam o "copy": a própria tecla Ctrl+C também copia
   document.addEventListener('copy', function (e) {
      var bloco = blocoParaCopiar();
      if (bloco && (!window.getSelection || !String(window.getSelection()))) copiar(bloco, e);
   });
   document.addEventListener('keydown', function (e) {
      if ((e.ctrlKey || e.metaKey) && !e.altKey && (e.key === 'c' || e.key === 'C')) {
         var bloco = blocoParaCopiar();
         if (bloco && (!window.getSelection || !String(window.getSelection()))) copiar(bloco, null);
      } else if (e.key === 'Escape' && copiado) {
         marcarCopiado(null);
         copiado = null;
      }
   });

   // O texto colado vira linhas de {prof, turma, aula}; o que veio do nosso Ctrl+C mantém os números
   function linhasColadas(texto) {
      if (copiado && texto.replace(/\r?\n$/, '') === copiado.texto) return copiado.linhas;
      return texto.replace(/\r/g, '').split('\n').filter(function (l) { return l.trim(); }).map(function (l) {
         var c = l.split('\t').map(function (x) { return x.trim(); });
         if (c.length >= 3) return { prof: c[0], turma: c[1], aula: c[2] };
         return { prof: '', turma: c[0] || '', aula: c[1] || '' };
      });
   }
   // A turma no ano da data em que se cola: pelo número da copiada ou, se for de outro ano, pelo nome
   function rotuloDaTurma(linha, ano) {
      var lista = turmasDoAno(ano);
      var porId = lista.filter(function (t) { return String(t.id) === String(linha.turmaId); })[0];
      if (porId) return porId.rotulo;
      var porNome = lista.filter(function (t) { return simples(t.rotulo) === simples(linha.turma); })[0];
      return porNome ? porNome.rotulo : linha.turma;
   }
   function nomeDoProfessor(linha) {
      if (!professores.length) return '';  // só o administrador escolhe o professor
      var porId = professores.filter(function (pr) { return String(pr.id) === String(linha.profId); })[0];
      return porId ? porId.nome : linha.prof;
   }
   function preencher(bloco, linha) {
      if (!bloco.classList.contains('classica-editando')) editar(bloco, 'aula');
      var p = partes(bloco);
      if (entrada(p.prof)) entrada(p.prof).value = nomeDoProfessor(linha);
      entrada(p.turma).value = rotuloDaTurma(linha, bloco.dataset.data.slice(0, 4));
      entrada(p.aula).value = linha.aula;
      fecharSugestoes();
      mostrarErro(bloco, '');
      return salvar(bloco, false);
   }
   // Os horários livres da coluna a partir do bloco escolhido, de cima para baixo
   function livresDaColuna(bloco) {
      var coluna = bloco.closest('.classica-coluna');
      var todos = Array.prototype.slice.call(coluna.querySelectorAll('[data-celula-planilha]'));
      return todos.slice(todos.indexOf(bloco)).filter(function (b) { return !b.classList.contains('classica-salvando'); });
   }

   // Cola as linhas a partir do horário livre do bloco, uma por horário livre da coluna
   function colarLinhas(bloco, linhas) {
      var destinos = livresDaColuna(bloco);
      var n = Math.min(linhas.length, destinos.length);
      var feitos = 0;
      var cadeia = Promise.resolve();
      if (n > 1) cadeia = cadeia.then(function () { abrirGrupo(); });
      linhas.slice(0, n).forEach(function (linha, i) {
         cadeia = cadeia.then(function () { return preencher(destinos[i], linha); }).then(function (ok) { if (ok) feitos++; });
      });
      cadeia.then(function () {
         if (n > 1) fecharGrupo();
         if (!window.Agenda || !window.Agenda.avisar || linhas.length < 2) return;
         var resto = linhas.length > n ? ' ' + (linhas.length - n) + ' linha(s) ficaram de fora: não há mais horários livres na coluna.' : '';
         window.Agenda.avisar(feitos + ' de ' + n + ' reservas coladas.' + resto, feitos === n && !resto ? 'success' : 'warning');
      });
   }

   // Se o navegador não mandar o evento "paste" logo depois do Ctrl+V (acontece fora de um campo de texto),
   // cola o que foi copiado aqui mesmo na Agenda
   var colagemPendente = null;
   document.addEventListener('keydown', function (e) {
      if (!(e.ctrlKey || e.metaKey) || e.altKey || (e.key !== 'v' && e.key !== 'V') || !copiado) return;
      var alvo = document.activeElement;
      var bloco = alvo && raiz.contains(alvo) ? alvo.closest('[data-celula-planilha]') : null;
      if (!bloco) return;
      clearTimeout(colagemPendente);
      colagemPendente = setTimeout(function () {
         colagemPendente = null;
         colarLinhas(bloco, copiado.linhas);
      }, 150);
   }, true);  // na captura: o campo em edição para a tecla (stopPropagation) antes de ela chegar aqui
   document.addEventListener('paste', function (e) {
      var alvo = e.target && e.target.closest ? e.target : document.activeElement;
      if (!alvo || !raiz.contains(alvo)) return;
      var bloco = alvo.closest('[data-celula-planilha]');
      if (!bloco) return;
      var texto = (e.clipboardData || window.clipboardData).getData('text') || '';
      // Sem acesso à área de transferência (texto vazio): fica a colagem do que foi copiado aqui na Agenda
      if (!texto) {
         if (colagemPendente) e.preventDefault();
         return;
      }
      var deCelula = copiado && texto.replace(/\r?\n$/, '') === copiado.texto;
      // Texto comum (sem tabulação nem várias linhas) dentro de um campo: colagem normal, só naquele campo
      if (!deCelula && alvo.tagName === 'INPUT' && !/[\t\n]/.test(texto.replace(/\r?\n$/, ''))) {
         clearTimeout(colagemPendente);
         colagemPendente = null;
         return;
      }
      var linhas = linhasColadas(texto);
      if (!linhas.length) return;
      clearTimeout(colagemPendente);
      colagemPendente = null;
      e.preventDefault();
      colarLinhas(bloco, linhas);
   });
   // ----- Mudar uma reserva ali mesmo (10/12/2026; docs/REGRAS.md, Agenda clássica) -----
   // Num horário ocupado que a pessoa pode alterar, clicar em Turma ou Aula (o administrador também em Prof.),
   // ou chegar pelo teclado e apertar Enter, F2 ou começar a digitar, vira campo com o valor atual.
   // Enter passa para o próximo campo e, na Aula, grava; sair da célula grava se algo mudou; Esc desfaz.
   // A gravação usa as mesmas regras de "Alterar reserva" (views/alterar.py: edicao_rapida).
   function editarOcupado(bloco, campo, textoInicial) {
      var p = partes(bloco);
      if (!bloco.classList.contains('classica-editando')) {
         bloco.classList.add('classica-editando');
         var campos = [['turma', 'Turma'], ['aula', 'Aula']];
         if (professores.length) campos.unshift(['prof', 'Professor']);
         bloco._original = { prof: p.prof.textContent.trim(), turma: p.turma.textContent.trim(), aula: p.aula.textContent.trim() };
         campos.forEach(function (par) {
            var dd = p[par[0]];
            var campoTexto = document.createElement('input');
            campoTexto.type = 'text';
            campoTexto.className = 'classica-entrada';
            campoTexto.value = bloco._original[par[0]];
            campoTexto.setAttribute('aria-label', par[1]);
            campoTexto.autocomplete = 'off';
            var fonte = null;
            if (par[0] === 'turma') {
               var ano = bloco.dataset.data.slice(0, 4);
               fonte = function () { return turmasDoBloco(bloco, ano).map(function (t) { return t.rotulo; }); };
            } else if (par[0] === 'prof') {
               fonte = function () { return professoresDoBloco(bloco).map(function (pr) { return pr.nome; }); };
            } else campoTexto.maxLength = 100;
            if (fonte) {
               campoTexto.setAttribute('role', 'combobox');
               campoTexto.setAttribute('aria-autocomplete', 'list');
               campoTexto.setAttribute('aria-controls', 'classica-sugestoes');
               campoTexto.setAttribute('aria-expanded', 'false');
               campoTexto.addEventListener('input', function () { mostrarSugestoes(campoTexto, fonte); });
               campoTexto.addEventListener('blur', function () { if (aberta && aberta.campo === campoTexto) fecharSugestoes(); });
            }
            dd.textContent = '';
            dd.tabIndex = -1;
            dd.appendChild(campoTexto);
            campoTexto.addEventListener('keydown', function (e) { teclaNoOcupado(e, bloco, par[0]); });
            campoTexto.addEventListener('input', function () { mostrarErro(bloco, ''); });
         });
      }
      var alvo = entrada(p[campo]);
      if (!alvo) return;
      if (textoInicial) alvo.value = textoInicial;
      alvo.focus();
      if (!textoInicial) alvo.select();
   }

   // Volta a célula ao texto (o original, ou o que acabou de ser gravado)
   function fecharOcupado(bloco, valores) {
      fecharSugestoes();
      var p = partes(bloco);
      bloco.classList.remove('classica-editando');
      ['prof', 'turma', 'aula'].forEach(function (nome) {
         var dd = p[nome];
         if (!entrada(dd) && !valores) return;
         dd.textContent = valores ? valores[nome] : bloco._original[nome];
         if (dd.classList.contains('classica-campo')) dd.tabIndex = 0;
      });
      mostrarErro(bloco, '');
   }

   function mudouOcupado(bloco) {
      var p = partes(bloco);
      return ['prof', 'turma', 'aula'].some(function (nome) {
         var campo = entrada(p[nome]);
         return campo && campo.value.trim() !== bloco._original[nome];
      });
   }

   function teclaNoOcupado(e, bloco, campo) {
      e.stopPropagation();  // as setas não trocam o dia enquanto se digita
      if (teclaNaLista(e)) return;
      var p = partes(bloco);
      if (e.key === 'Escape') {
         e.preventDefault();
         fecharOcupado(bloco, null);
         p[campo].focus();
      } else if (e.key === 'Enter') {
         e.preventDefault();
         // O próximo campo já vem selecionado: digitar troca o valor, como no Excel
         if (campo === 'prof') { entrada(p.turma).focus(); entrada(p.turma).select(); }
         else if (campo === 'turma') { entrada(p.aula).focus(); entrada(p.aula).select(); }
         else salvarOcupado(bloco).then(function (ok) { if (ok) p.aula.focus(); });
      }
   }

   function salvarOcupado(bloco) {
      if (bloco.classList.contains('classica-salvando')) return Promise.resolve(false);
      var p = partes(bloco);
      if (!mudouOcupado(bloco)) { fecharOcupado(bloco, null); return Promise.resolve(true); }
      var turmaTexto = entrada(p.turma).value.trim(), aula = entrada(p.aula).value.trim();
      var professor = null, campoProf = entrada(p.prof);
      if (campoProf && campoProf.value.trim() !== bloco._original.prof) {
         professor = acharNaLista(professores, campoProf.value, 'nome');
         if (!professor) {
            mostrarErro(bloco, 'Professor não encontrado: escolha um da lista (Esc desfaz).');
            campoProf.focus();
            return Promise.resolve(false);
         }
      }
      var turma = acharTurma(turmaTexto, bloco.dataset.data.slice(0, 4));
      if (!turma) {
         mostrarErro(bloco, turmaTexto ? 'Turma não encontrada: escolha uma da lista.' : 'Falta a turma (Esc desfaz).');
         entrada(p.turma).focus();
         return Promise.resolve(false);
      }
      if (!aula) {
         mostrarErro(bloco, 'Falta a aula (Esc desfaz).');
         entrada(p.aula).focus();
         return Promise.resolve(false);
      }
      var dados = new FormData();
      dados.append('turma', turma.id);
      dados.append('aula', aula);
      if (professor) dados.append('para', professor.id);
      var antes = { turma: bloco.dataset.turmaId, aula: bloco._original.aula, prof: bloco.dataset.profId };
      bloco.classList.add('classica-salvando');
      return fetch(bloco.dataset.edicaoRapida, {
         method: 'POST', body: dados, credentials: 'same-origin',
         headers: { 'X-CSRFToken': token ? token.value : '', 'X-Requested-With': 'XMLHttpRequest' },
      }).then(function (resposta) {
         return resposta.json().catch(function () { return { ok: false, erro: 'Não deu para salvar. Tente de novo.' }; });
      }).then(function (j) {
         bloco.classList.remove('classica-salvando');
         if (!j.ok) {
            mostrarErro(bloco, j.erro || 'Não deu para salvar.');
            entrada(p.aula).focus();
            return false;
         }
         lembrar({ tipo: 'alterada', url: bloco.dataset.edicaoRapida, antes: antes, hora: horaDoBloco(bloco) });
         fecharOcupado(bloco, { prof: j.professor, turma: j.turma, aula: j.aula });
         bloco.dataset.turmaId = j.turma_id;
         bloco.dataset.profId = j.prof_id;
         bloco.classList.toggle('classica-minha', j.minha);
         var status = bloco.querySelector('a.classica-status');
         if (status) status.textContent = status.textContent.replace(/ · você/, '').replace(/^(Ocupado|Não utilizado)/, '$1' + (j.minha ? ' · você' : ''));
         if (window.Agenda && window.Agenda.avisar) window.Agenda.avisar(j.mensagem || 'Reserva atualizada.', 'success');
         return true;
      }).catch(function () {
         bloco.classList.remove('classica-salvando');
         mostrarErro(bloco, 'Sem conexão com o sistema. Tente de novo.');
         return false;
      });
   }

   raiz.addEventListener('click', function (e) {
      var dd = e.target.closest('.classica-campo');
      if (!dd || e.target.closest('input')) return;
      var bloco = dd.closest('[data-edicao-rapida]');
      if (bloco) editarOcupado(bloco, dd.dataset.campo);
   });
   raiz.addEventListener('keydown', function (e) {
      var dd = e.target.classList && e.target.classList.contains('classica-campo') ? e.target : null;
      var bloco = dd && dd.closest('[data-edicao-rapida]');
      if (!bloco) return;
      if (e.key === 'Enter' || e.key === 'F2') {
         e.preventDefault();
         editarOcupado(bloco, dd.dataset.campo);
      } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
         e.preventDefault();
         var outro = proximoCampo(dd, e.key === 'ArrowDown' ? 1 : -1);
         if (outro) outro.focus();
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
         e.stopPropagation();
      } else if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey && e.key !== ' ') {
         e.preventDefault();
         e.stopPropagation();
         editarOcupado(bloco, dd.dataset.campo, e.key);
      }
   });
   // Saiu da célula: grava se algo mudou; senão, volta como estava
   raiz.addEventListener('focusout', function (e) {
      var bloco = e.target.closest && e.target.closest('[data-edicao-rapida].classica-editando');
      if (!bloco) return;
      setTimeout(function () {
         if (bloco.contains(document.activeElement) || !bloco.classList.contains('classica-editando')) return;
         salvarOcupado(bloco);
      }, 120);
   });
   // ----- Ctrl+Z: desfazer o que foi feito nesta página (10/12/2026; docs/REGRAS.md, Agenda clássica) -----
   // Desfaz, do mais recente para o mais antigo: a reserva criada na célula (ou colada) é excluída; a reserva
   // mudada na célula volta a Turma, a Aula e o Prof. de antes. Uma colagem de várias linhas se desfaz de uma vez.
   // Dentro de um campo sendo digitado, o Ctrl+Z é o do navegador (desfaz a digitação).
   var pilha = [];
   var grupo = null;
   var urlExcluir = raiz.dataset.urlExcluir || '';
   function horaDoBloco(bloco) { return ((bloco.querySelector('.classica-hora span') || {}).textContent || '').trim(); }
   function lembrar(acao) {
      if (grupo) grupo.push(acao);
      else pilha.push([acao]);
      if (pilha.length > 50) pilha.shift();
   }
   function abrirGrupo() { grupo = []; }
   function fecharGrupo() {
      if (grupo && grupo.length) pilha.push(grupo);
      grupo = null;
   }
   function enviar(endereco, dados) {
      return fetch(endereco, {
         method: 'POST', body: dados || new FormData(), credentials: 'same-origin',
         headers: { 'X-CSRFToken': token ? token.value : '', 'X-Requested-With': 'XMLHttpRequest' },
      }).then(function (r) { return r.json().catch(function () { return { ok: r.ok }; }); });
   }
   function desfazerUma(acao) {
      if (acao.tipo === 'criada') {
         return enviar(urlExcluir.replace('/0/', '/' + acao.id + '/')).then(function (j) {
            return j.status === 'success' || j.ok === true;
         });
      }
      var dados = new FormData();
      dados.append('turma', acao.antes.turma);
      dados.append('aula', acao.antes.aula);
      if (professores.length && acao.antes.prof) dados.append('para', acao.antes.prof);
      return enviar(acao.url, dados).then(function (j) { return !!j.ok; });
   }
   // Depois de desfazer, a grade é lida de novo (os horários voltam a Livre ou aos dados de antes)
   function recarregarGrade() {
      return fetch(location.href, { credentials: 'same-origin' }).then(function (r) { return r.text(); }).then(function (html) {
         var nova = new DOMParser().parseFromString(html, 'text/html').querySelector('.agenda-classica');
         if (!nova) { location.reload(); return; }
         fecharSugestoes();
         marcarCopiado(null);
         copiado = null;
         raiz.innerHTML = nova.innerHTML;
         marcarSugestoes();
      });
   }
   var desfazendo = false;
   function desfazer() {
      if (desfazendo) return;
      var acoes = pilha.pop();
      if (!acoes) {
         if (window.Agenda && window.Agenda.avisar) window.Agenda.avisar('Nada para desfazer nesta página.', 'info');
         return;
      }
      desfazendo = true;
      var certas = 0;
      var cadeia = Promise.resolve();
      acoes.slice().reverse().forEach(function (acao) {
         cadeia = cadeia.then(function () { return desfazerUma(acao); }).then(function (ok) { if (ok) certas++; });
      });
      cadeia.catch(function () {}).then(function () {
         return recarregarGrade();
      }).then(function () {
         desfazendo = false;
         if (!window.Agenda || !window.Agenda.avisar) return;
         var acao = acoes[0];
         var texto;
         if (certas < acoes.length) texto = 'Não deu para desfazer tudo: ' + certas + ' de ' + acoes.length + '. Confira a grade.';
         else if (acoes.length > 1) texto = 'Desfeito: ' + acoes.length + ' reservas coladas foram excluídas.';
         else if (acao.tipo === 'criada') texto = 'Desfeito: a reserva das ' + acao.hora + ' foi excluída.';
         else texto = 'Desfeito: a reserva das ' + acao.hora + ' voltou ao que era.';
         window.Agenda.avisar(texto, certas < acoes.length ? 'warning' : 'success');
      }).catch(function () { desfazendo = false; });
   }
   document.addEventListener('keydown', function (e) {
      if (!(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey || (e.key !== 'z' && e.key !== 'Z')) return;
      var alvo = document.activeElement;
      if (alvo && (alvo.tagName === 'INPUT' || alvo.tagName === 'TEXTAREA' || alvo.tagName === 'SELECT' || alvo.isContentEditable)) return;
      if (document.querySelector('.modal:not([hidden]) [open], dialog[open]')) return;
      e.preventDefault();
      desfazer();
   });
})();
