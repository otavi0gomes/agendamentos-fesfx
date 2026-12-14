// Formulário de agendamento: lista os horários do dia (o turno vem do horário
// escolhido e aparece ao lado do rótulo), desabilita os que já estão reservados no ambiente
// e data selecionados e, na criação, permite adicionar mais horários no mesmo dia.
(function () {
   'use strict';

   function iniciar(form) {
      var horario = form.querySelector('[name=horario]');
      var data = form.querySelector('[name=data]');
      var ambiente = form.querySelector('[name=ambiente]');
      var dadosHorarios = document.getElementById(form.dataset.horarios);
      if (!horario || !dadosHorarios) return;

      var grupos = JSON.parse(dadosHorarios.textContent);
      var lista = [];
      var turnoDoHorario = {};
      grupos.forEach(function (g) {
         lista = lista.concat(g.horarios);
         g.horarios.forEach(function (item) { turnoDoHorario[item.id] = g; });
      });
      var indicadorTurno = form.querySelector('[data-turno-escolhido]');
      var avisoSemHorarios = form.querySelector('[data-sem-horarios]');

      // Relógio do servidor (o do computador pode estar errado), andando a partir do carregamento
      var dadosRelogio = document.getElementById(form.dataset.relogio || 'relogio-dados');
      var relogio = dadosRelogio ? JSON.parse(dadosRelogio.textContent) : null;
      var carregadoEm = Date.now();
      // Na edição, o horário que a reserva já tem continua valendo mesmo que tenha passado
      var horarioOriginal = form.dataset.ignorar ? horario.value : null;
      var dataOriginal = form.dataset.ignorar && data ? data.value : null;
      function encerrado(item) {
         if (!data) return false;
         if (horarioOriginal && String(item.id) === horarioOriginal && data.value === dataOriginal) return false;
         return Regras.horarioEncerrado(item, data.value, relogio, (Date.now() - carregadoEm) / 60000);
      }

      // Texto ao lado de "Horário" com o turno do horário principal
      function mostrarTurno() {
         if (!indicadorTurno) return;
         var grupo = turnoDoHorario[horario.value];
         indicadorTurno.hidden = !grupo;
         indicadorTurno.textContent = grupo ? grupo.turno : '';
         indicadorTurno.className = 'etiqueta etiqueta-turno' + (grupo ? ' etiqueta-' + grupo.codigo : '');
      }
      var urlOcupados = form.dataset.urlOcupados;
      var ignorar = form.dataset.ignorar || '';
      var ocupados = [];
      var motivos = {};       // horário -> por que não dá para escolher ("sua reserva", "reservado por Ana"...)
      var bloqueio = '';      // motivo do ambiente bloqueado no dia (vale para todos os horários)
      var pedidoAtual = 0;
      var linhaMotivo = form.querySelector('[data-motivo-horario]');

      var caixaExtras = form.querySelector('[data-horarios-extras]');
      var botaoAdicionar = form.querySelector('[data-adicionar-horario]');

      function selects() {
         var extras = caixaExtras ? Array.prototype.slice.call(caixaExtras.querySelectorAll('select')) : [];
         return [horario].concat(extras);
      }

      // Redesenha todas as listas de horário. Cada uma mantém sua escolha se ainda
      // for válida; senão, pega o primeiro horário livre que nenhuma outra usa.
      function desenharHorarios() {
         var todas = selects();
         var desejados = todas.map(function (s) { return s.value; });
         var usados = [];

         todas.forEach(function (select, indice) {
            select.innerHTML = '';
            grupos.forEach(function (grupo, g) {
               // Linha fina entre um turno e outro (o navegador desenha o <hr> dentro da lista)
               if (g > 0) select.appendChild(document.createElement('hr'));
               grupo.horarios.forEach(function (item) {
                  var opcao = document.createElement('option');
                  opcao.value = item.id;
                  var ocupado = ocupados.indexOf(item.id) !== -1;
                  var passou = encerrado(item);
                  opcao.textContent = item.rotulo + (passou ? ' (encerrado)' : ocupado ? ' (reservado)' : '');
                  opcao.disabled = ocupado || passou;
                  select.appendChild(opcao);
               });
            });
            var livre = function (valor) {
               var opcao = Array.prototype.find.call(select.options, function (o) { return o.value === valor; });
               return opcao && !opcao.disabled && usados.indexOf(valor) === -1;
            };
            var escolhido = livre(desejados[indice]) ? desejados[indice] : null;
            if (!escolhido) {
               var primeira = Array.prototype.find.call(select.options, function (o) { return livre(o.value); });
               escolhido = primeira ? primeira.value : '';
            }
            select.value = escolhido;
            if (escolhido) usados.push(escolhido);
         });

         // Linhas adicionais que ficaram sem horário livre (ex.: trocou a data ou o ambiente) saem
         var vazias = todas.slice(1).filter(function (select) { return !select.value; });
         if (vazias.length) {
            vazias.forEach(function (select) { select.parentNode.remove(); });
            desenharHorarios();
            return;
         }

         // Nas listas adicionais, mostra como indisponível o que já foi escolhido em outra linha
         todas.forEach(function (select) {
            Array.prototype.forEach.call(select.options, function (o) {
               if (o.value !== select.value && usados.indexOf(o.value) !== -1) o.disabled = true;
            });
         });

         mostrarTurno();
         if (avisoSemHorarios) avisoSemHorarios.hidden = !!horario.value;
         desenharChips();
         atualizarResumo();

         if (botaoAdicionar) {
            var restantes = lista.filter(function (item) {
               return ocupados.indexOf(item.id) === -1 && !encerrado(item) && usados.indexOf(String(item.id)) === -1;
            });
            botaoAdicionar.disabled = restantes.length === 0;
            botaoAdicionar.title = restantes.length ? '' : 'Não há mais horários livres neste dia';
         }
      }

      // ----- Horários como botões: um toque escolhe; os toques seguintes acrescentam ou tiram horários -----
      var chips = form.querySelector('[data-chips-horarios]');
      var escolhaManual = false;  // até a pessoa tocar, o horário marcado é só o primeiro livre
      if (chips) {
         chips.hidden = false;
         form.classList.add('com-chips');
         var legenda = form.querySelector('[data-legenda-horarios]');
         if (legenda) legenda.hidden = false;
         form.addEventListener('reset', function () { escolhaManual = false; });
      }
      function desenharChips() {
         if (!chips) return;
         var marcados = selects().map(function (s) { return s.value; }).filter(Boolean);
         chips.innerHTML = '';
         // Aberta a partir de um horário escolhido (card Hoje, Agenda): só o turno dele, para caber na tela
         var soTurno = form.dataset.soTurno || '';
         var escondidos = 0;
         grupos.forEach(function (grupo) {
            if (soTurno && grupo.codigo !== soTurno) {
               escondidos += grupo.horarios.filter(function (item) { return !encerrado(item); }).length;
               return;
            }
            // Os horários que já passaram não aparecem (só ocupavam espaço riscados); o já escolhido continua
            var visiveis = grupo.horarios.filter(function (item) {
               return !encerrado(item) || marcados.indexOf(String(item.id)) !== -1;
            });
            if (!visiveis.length) return;
            var linha = document.createElement('div');
            linha.className = 'chips-turno';
            var nome = document.createElement('span');
            nome.className = 'chips-turno-nome';
            nome.textContent = grupo.turno;
            linha.appendChild(nome);
            visiveis.forEach(function (item) {
               var id = String(item.id);
               var botao = document.createElement('button');
               botao.type = 'button';
               botao.className = 'chip-horario';
               botao.textContent = item.rotulo.slice(0, 5);
               var ocupado = ocupados.indexOf(item.id) !== -1;
               var passou = encerrado(item);
               var motivo = passou ? 'já passou' : ocupado ? (bloqueio || motivos[id] || 'reservado') : '';
               // aria-disabled (e não disabled): continua recebendo o toque e o foco para dizer o motivo
               if (motivo) {
                  botao.setAttribute('aria-disabled', 'true');
                  // Um estilo só para "já passou" (mesmo que estivesse reservado)
                  botao.classList.add(passou ? 'chip-passou' : 'chip-ocupado');
               }
               botao.title = item.rotulo + (motivo ? ' (' + motivo + ')' : '');
               botao.setAttribute('aria-label', botao.title);
               botao.setAttribute('aria-pressed', marcados.indexOf(id) !== -1 ? 'true' : 'false');
               botao.addEventListener('click', function () {
                  if (motivo) { mostrarMotivo(item.rotulo.slice(0, 5) + ': ' + motivo); return; }
                  mostrarMotivo('');
                  escolherChip(id);
               });
               linha.appendChild(botao);
            });
            chips.appendChild(linha);
         });
         if (soTurno && escondidos) {
            var outros = document.createElement('button');
            outros.type = 'button';
            outros.className = 'link-pilula chips-outros-turnos';
            outros.textContent = 'Mostrar os outros turnos';
            outros.addEventListener('click', function () {
               delete form.dataset.soTurno;
               desenharChips();
            });
            chips.appendChild(outros);
         }
      }
      // Pelo botão "Nova reserva" (sem horário escolhido), todos os turnos de novo
      document.querySelectorAll('[data-abrir-modal="modal-novo"]').forEach(function (botao) {
         botao.addEventListener('click', function () {
            if (form.dataset.soTurno && form.closest('#modal-novo')) {
               delete form.dataset.soTurno;
               desenharChips();
            }
         });
      });
      function mostrarMotivo(texto) {
         if (!linhaMotivo) return;
         linhaMotivo.textContent = texto ? texto.charAt(0).toUpperCase() + texto.slice(1) + '.' : '';
         linhaMotivo.hidden = !texto;
      }
      function escolherChip(id) {
         var marcados = selects().map(function (s) { return s.value; });
         // Edição (um horário só) ou o primeiro toque: fica só este
         if (!caixaExtras || !escolhaManual) {
            escolhaManual = true;
            if (caixaExtras) caixaExtras.innerHTML = '';
            horario.value = id;
            desenharHorarios();
            horario.dispatchEvent(new Event('change'));
            return;
         }
         var i = marcados.indexOf(id);
         if (i === -1) {
            adicionarLinha(id);
         } else if (marcados.length > 1) {
            if (i === 0) {
               // Tirou o principal: o primeiro adicional passa a ser o principal
               var primeiroExtra = caixaExtras.querySelector('select');
               horario.value = primeiroExtra.value;
               primeiroExtra.parentNode.remove();
            } else {
               selects()[i].parentNode.remove();
            }
         }
         desenharHorarios();
         horario.dispatchEvent(new Event('change'));
      }

      function adicionarLinha(valor) {
         var linha = document.createElement('div');
         linha.className = 'horario-extra';
         var select = document.createElement('select');
         select.name = 'horarios_extras';
         select.className = 'lista-horarios';
         select.setAttribute('aria-label', 'Horário adicional');
         if (valor) select.appendChild(new Option('', valor, true, true));
         select.addEventListener('change', desenharHorarios);
         var remover = document.createElement('button');
         remover.type = 'button';
         remover.className = 'botao botao-pequeno botao-remover';
         remover.textContent = '×';
         remover.setAttribute('aria-label', 'Remover este horário');
         remover.addEventListener('click', function () {
            linha.remove();
            desenharHorarios();
            botaoAdicionar.focus();
         });
         linha.appendChild(select);
         linha.appendChild(remover);
         caixaExtras.appendChild(linha);
         return select;
      }

      if (caixaExtras && botaoAdicionar) {
         botaoAdicionar.addEventListener('click', function () {
            var select = adicionarLinha();
            desenharHorarios();
            if (!select.value) {
               select.parentNode.remove();
               desenharHorarios();
               return;
            }
            select.focus();
         });
         // Ao reabrir o formulário com erro, recria as linhas que já tinham sido adicionadas
         var iniciais = document.getElementById(form.dataset.extras || 'horarios-extras-iniciais');
         if (iniciais) {
            JSON.parse(iniciais.textContent).forEach(function (id) { adicionarLinha(String(id)); });
         }
         // A grade de disponibilidade manda vários horários de uma vez: o primeiro fica no
         // campo principal e os outros viram linhas adicionais
         form.addEventListener('preencher-horarios', function (evento) {
            var ids = (evento.detail && evento.detail.horarios) || [];
            // Os ocupados guardados são do ambiente anterior: esquece até chegar a lista do novo,
            // senão o horário pedido (livre aqui, ocupado lá) era trocado por outro
            ocupados = [];
            escolhaManual = true;  // a Agenda já mandou os horários escolhidos
            caixaExtras.innerHTML = '';
            if (ids.length) horario.value = String(ids[0]);
            ids.slice(1).forEach(function (id) { adicionarLinha(String(id)); });
            desenharHorarios();
         });
      }

      function buscarOcupados() {
         if (!urlOcupados || !data || !ambiente || !data.value || !ambiente.value) {
            ocupados = [];
            desenharHorarios();
            return;
         }
         var pedido = ++pedidoAtual;
         var params = new URLSearchParams({ data: data.value, ambiente: ambiente.value, ignorar: ignorar });
         fetch(urlOcupados + '?' + params.toString(), { headers: { 'Accept': 'application/json' } })
            .then(function (resposta) { return resposta.ok ? resposta.json() : { ocupados: [] }; })
            .then(function (dados) {
               if (pedido !== pedidoAtual) return; // chegou uma resposta mais nova
               ocupados = dados.ocupados || [];
               motivos = dados.motivos || {};
               bloqueio = dados.bloqueado || '';
               mostrarMotivo('');
               desenharHorarios();
            })
            .catch(function () { ocupados = []; motivos = {}; bloqueio = ''; desenharHorarios(); });
      }

      horario.addEventListener('change', desenharHorarios);
      if (data) data.addEventListener('change', buscarOcupados);
      if (ambiente) ambiente.addEventListener('change', buscarOcupados);

      // Sugestão clicada (ambiente ou horário livre): troca o campo e tira o aviso de erro
      form.addEventListener('click', function (evento) {
         var botao = evento.target.closest('[data-usar-campo]');
         if (!botao) return;
         var campo = form.querySelector('[name=' + botao.dataset.usarCampo + ']');
         if (!campo) return;
         campo.value = botao.dataset.valor;
         campo.dispatchEvent(new Event('change'));
         form.querySelectorAll('.campo-erro, .bloco-conflitos, [data-sugestoes]').forEach(function (e) { e.remove(); });
         form.querySelectorAll('.com-erro').forEach(function (e) { e.classList.remove('com-erro'); });
         campo.focus();
      });

      // ----- Ambiente (14/12/2026): no celular, botões grandes com ícone (um clique); no computador, a lista
      // com o ícone pequeno do ambiente escolhido dentro do campo. O <select> é sempre o que vai no envio -----
      var ICONES_AMBIENTE = {
         computador: '<rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M8 20h8M12 16v4"/><path d="m9 9 2 2-2 2M13 13h2"/>',
         palco: '<path d="M3 4h18v3a9 4 0 0 1-18 0z"/><path d="M5 21v-3M19 21v-3M9 21v-2M15 21v-2M12 21v-2"/><path d="M3 15c3 1.5 15 1.5 18 0"/>',
         ideia: '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.6.5 1 1.2 1 2V16h5.2v-.2c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/>',
         agenda: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>'
      };
      // O mesmo desenho das placas com QR (configuracoes._icone_do_ambiente)
      function svgDoAmbiente(nome) {
         return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' +
            ICONES_AMBIENTE[iconeDoAmbiente(nome)] + '</svg>';
      }
      function iconeDoAmbiente(nome) {
         var texto = nome.toLowerCase();
         if (texto.indexOf('lab') !== -1 || texto.indexOf('inform') !== -1) return 'computador';
         if (texto.indexOf('anf') !== -1 || texto.indexOf('audit') !== -1 || texto.indexOf('teatro') !== -1) return 'palco';
         if (texto.indexOf('sala') !== -1 || texto.indexOf('invert') !== -1) return 'ideia';
         return 'agenda';
      }
      var opcoesAmbiente = ambiente ? Array.prototype.filter.call(ambiente.options, function (o) { return o.value; }) : [];
      var botoesAmbiente = null;
      // Com muitos ambientes, a lista continua sendo melhor
      if (ambiente && ambiente.tagName === 'SELECT' && opcoesAmbiente.length >= 2 && opcoesAmbiente.length <= 5) {
         botoesAmbiente = document.createElement('div');
         botoesAmbiente.className = 'chips-ambiente';
         botoesAmbiente.setAttribute('role', 'group');
         botoesAmbiente.setAttribute('aria-label', 'Ambiente');
         opcoesAmbiente.forEach(function (opcao) {
            var botao = document.createElement('button');
            botao.type = 'button';
            botao.className = 'chip-ambiente';
            botao.dataset.valor = opcao.value;
            botao.innerHTML = svgDoAmbiente(opcao.textContent);
            var nome = document.createElement('span');
            nome.textContent = opcao.textContent.trim();
            botao.appendChild(nome);
            botoesAmbiente.appendChild(botao);
         });
         // Computador: a lista continua, dentro de uma caixa com o ícone do escolhido à esquerda
         var caixaLista = document.createElement('div');
         caixaLista.className = 'select-com-icone';
         var iconeEscolhido = document.createElement('span');
         iconeEscolhido.className = 'select-icone';
         ambiente.insertAdjacentElement('beforebegin', caixaLista);
         caixaLista.appendChild(iconeEscolhido);
         caixaLista.appendChild(ambiente);
         caixaLista.insertAdjacentElement('afterend', botoesAmbiente);
         var rotuloAmbiente = form.querySelector('label[for="' + ambiente.id + '"]');
         if (rotuloAmbiente) rotuloAmbiente.addEventListener('click', function (evento) {
            if (!botoesAmbiente.offsetParent) return;  // computador: o rótulo leva à lista, como sempre
            evento.preventDefault();
            var marcado = botoesAmbiente.querySelector('[aria-pressed="true"]') || botoesAmbiente.querySelector('button');
            if (marcado) marcado.focus();
         });
         var marcarAmbiente = function () {
            var escolhida = ambiente.selectedOptions[0];
            iconeEscolhido.innerHTML = escolhida && escolhida.value ? svgDoAmbiente(escolhida.textContent) : '';
            botoesAmbiente.querySelectorAll('.chip-ambiente').forEach(function (b) {
               b.setAttribute('aria-pressed', b.dataset.valor === ambiente.value ? 'true' : 'false');
            });
         };
         botoesAmbiente.addEventListener('click', function (evento) {
            var botao = evento.target.closest('.chip-ambiente');
            if (!botao || botao.dataset.valor === ambiente.value) return;
            ambiente.value = botao.dataset.valor;
            ambiente.dispatchEvent(new Event('change', { bubbles: true }));
         });
         ambiente.addEventListener('change', marcarAmbiente);
         // Sem ambiente escolhido no envio: o navegador não consegue mostrar o aviso num campo escondido
         ambiente.addEventListener('invalid', function () {
            var campo = ambiente.closest('.campo');
            if (campo) campo.classList.add('com-erro');
            var primeiro = botoesAmbiente.querySelector('button');
            if (primeiro && botoesAmbiente.offsetParent) primeiro.focus();
         });
         // A Agenda e o "Limpar" trocam o valor sem o evento "change"
         form.addEventListener('preencher-horarios', function () { setTimeout(marcarAmbiente, 0); });
         form.addEventListener('reset', function () { setTimeout(marcarAmbiente, 0); });
         marcarAmbiente();
      }

      // ----- Observação recolhida (14/12/2026): abre sozinha quando já tem texto -----
      var blocoObservacao = form.querySelector('[data-observacao-recolhida]');
      if (blocoObservacao) {
         var campoObservacao = blocoObservacao.querySelector('textarea, input');
         var abrirSeTiverTexto = function () {
            if (campoObservacao && campoObservacao.value.trim()) blocoObservacao.open = true;
         };
         blocoObservacao.addEventListener('toggle', function () {
            if (blocoObservacao.open && campoObservacao && !campoObservacao.value) campoObservacao.focus();
         });
         form.addEventListener('preencher-horarios', function () { setTimeout(abrirSeTiverTexto, 0); });
         form.addEventListener('reset', function () {
            setTimeout(function () { blocoObservacao.open = !!(campoObservacao && campoObservacao.value.trim()); }, 0);
         });
         abrirSeTiverTexto();
      }

      // ----- Turma: um campo só de busca (combobox); o <select> escondido é o que vai no envio -----
      var turma = form.querySelector('[name=turma]');
      var dadosTurmas = document.getElementById(form.dataset.turmas || 'turmas-dados');
      var indicadorSegmento = form.querySelector('[data-segmento-escolhido]');
      if (turma && dadosTurmas) {
         var segmentos = JSON.parse(dadosTurmas.textContent);
         var segmentoDaTurma = {};
         segmentos.forEach(function (grupo) {
            grupo.turmas.forEach(function (item) { segmentoDaTurma[item.id] = grupo; });
         });
         var turmaDoServidor = turma.value;
         var vazia = turma.querySelector('option[value=""]');
         var dadosRecentes = document.getElementById(form.dataset.recentes || (form.dataset.turmas ? form.dataset.turmas.replace('turmas-dados', 'turmas-recentes') : 'turmas-recentes'));
         var recentes = dadosRecentes ? JSON.parse(dadosRecentes.textContent).map(String) : [];
         var normalizar = function (texto) {
            return String(texto).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
         };
         // O administrador reservando em nome de um professor ligado a turmas: só as turmas dele (10/12/2026)
         var campoProfessor = form.querySelector('[name=para]');
         var dadosProfTurmas = document.getElementById(form.dataset.turmas ? form.dataset.turmas.replace('turmas-dados', 'prof-turmas-dados') : 'prof-turmas-dados');
         var turmasDoProfessor = dadosProfTurmas ? JSON.parse(dadosProfTurmas.textContent) : {};
         var professorDoServidor = campoProfessor ? campoProfessor.value : '';
         var turmasPermitidas = function () {
            var ids = campoProfessor && turmasDoProfessor[campoProfessor.value];
            if (!ids) return null;
            ids = ids.map(String);
            // Na alteração, sem trocar o professor, a turma que a reserva já tem continua na lista
            if (campoProfessor.value === professorDoServidor && turmaDoServidor) ids.push(turmaDoServidor);
            return ids;
         };
         // Só as turmas do ano letivo da data escolhida (a turma de 2026 não serve para uma data de 2027).
         // Sem turmas nesse ano, mostra todas: o servidor explica o erro se a pessoa escolher uma de outro ano.
         // Com termo, só as que têm o texto (sem acento e sem maiúsculas: "7" mostra 70 a 74).
         var blocosDeTurmas = function (termo) {
            var ano = data && /^\d{4}-/.test(data.value) ? parseInt(data.value.slice(0, 4), 10) : null;
            var grupos = segmentos.filter(function (grupo) { return !ano || !grupo.ano || grupo.ano === ano; });
            if (!grupos.length) grupos = segmentos;
            var permitidas = turmasPermitidas();
            var passa = function (item) {
               if (permitidas && permitidas.indexOf(String(item.id)) === -1) return false;
               return !termo || normalizar(item.rotulo).indexOf(termo) !== -1;
            };
            var visiveis = {};
            grupos.forEach(function (grupo) { grupo.turmas.forEach(function (item) { if (passa(item)) visiveis[item.id] = item; }); });
            var blocos = [];
            // As mais usadas primeiro (só as que valem para o ano da data); com filtro, não repete
            var maisUsadas = recentes.map(function (id) { return visiveis[id]; }).filter(Boolean);
            if (maisUsadas.length && !termo) blocos.push({ nome: 'Suas mais usadas', turmas: maisUsadas, recentes: true });
            grupos.forEach(function (grupo) {
               var itens = grupo.turmas.filter(passa);
               if (itens.length) blocos.push({ nome: grupo.nome, turmas: itens });
            });
            return blocos;
         };
         // O <select> leva todas as turmas do ano (sem filtro e sem repetir as mais usadas)
         var montarTurmas = function () {
            var escolhida = turma.value;
            turma.innerHTML = '';
            if (vazia) turma.appendChild(vazia);
            blocosDeTurmas('').filter(function (b) { return !b.recentes; }).forEach(function (bloco) {
               var grupoHtml = document.createElement('optgroup');
               grupoHtml.label = bloco.nome;
               bloco.turmas.forEach(function (item) {
                  // defaultSelected: o form.reset() (Cancelar, grade) volta para a turma que veio do servidor
                  var padrao = String(item.id) === turmaDoServidor;
                  grupoHtml.appendChild(new Option(item.rotulo, item.id, padrao, padrao));
               });
               turma.appendChild(grupoHtml);
            });
            turma.value = escolhida;
            if (turma.value !== escolhida) turma.value = '';  // a escolhida era de outro ano
         };
         montarTurmas();
         var mostrarSegmento = function () {
            if (!indicadorSegmento) return;
            var grupo = segmentoDaTurma[turma.value];
            indicadorSegmento.hidden = !grupo;
            indicadorSegmento.textContent = grupo ? grupo.nome : '';
            indicadorSegmento.className = 'etiqueta etiqueta-turno' + (grupo ? ' etiqueta-cor-' + grupo.cor : '');
         };
         turma.addEventListener('change', mostrarSegmento);

         var combo = form.querySelector('[data-combo-turma]');
         var entrada = combo && combo.querySelector('[role=combobox]');
         var caixaLista = combo && combo.querySelector('[role=listbox]');
         var termoTurma = '';
         var ativa = -1;          // posição da opção destacada (setas)
         var opcoesNaLista = [];  // [{valor, elemento}]
         var textoDaEscolhida = function () {
            var opcao = turma.selectedOptions[0];
            return opcao && opcao.value ? opcao.textContent.trim() : '';
         };
         var destacar = function (posicao) {
            opcoesNaLista.forEach(function (o) { o.elemento.classList.remove('ativa'); });
            if (!opcoesNaLista.length || posicao < 0) { ativa = -1; entrada.removeAttribute('aria-activedescendant'); return; }
            ativa = Math.min(posicao, opcoesNaLista.length - 1);
            var el = opcoesNaLista[ativa].elemento;
            el.classList.add('ativa');
            entrada.setAttribute('aria-activedescendant', el.id);
            if (el.scrollIntoView) el.scrollIntoView({ block: 'nearest' });
         };
         var desenharLista = function () {
            caixaLista.innerHTML = '';
            opcoesNaLista = [];
            var n = 0;
            blocosDeTurmas(normalizar(termoTurma.trim())).forEach(function (bloco) {
               var titulo = document.createElement('li');
               titulo.className = 'combo-grupo';
               titulo.setAttribute('role', 'presentation');
               titulo.textContent = bloco.nome;
               caixaLista.appendChild(titulo);
               bloco.turmas.forEach(function (item) {
                  var li = document.createElement('li');
                  var valor = String(item.id);
                  li.setAttribute('role', 'option');
                  li.id = entrada.id + '-opcao-' + (n++);
                  li.dataset.valor = valor;
                  li.textContent = item.rotulo;
                  li.setAttribute('aria-selected', valor === turma.value ? 'true' : 'false');
                  // mousedown: escolhe antes de o campo perder o foco
                  li.addEventListener('mousedown', function (e) { e.preventDefault(); escolherTurma(valor); });
                  caixaLista.appendChild(li);
                  opcoesNaLista.push({ valor: valor, elemento: li });
               });
            });
            if (!opcoesNaLista.length) {
               var nada = document.createElement('li');
               nada.className = 'combo-vazio';
               nada.setAttribute('role', 'presentation');
               nada.textContent = 'Nenhuma turma com "' + termoTurma.trim() + '"';
               caixaLista.appendChild(nada);
            }
            var atual = opcoesNaLista.findIndex(function (o) { return o.valor === turma.value; });
            destacar(termoTurma.trim() ? 0 : atual);
         };
         var abrirLista = function () {
            if (!caixaLista.hidden) return;
            desenharLista();
            caixaLista.hidden = false;
            entrada.setAttribute('aria-expanded', 'true');
         };
         var fecharLista = function () {
            caixaLista.hidden = true;
            entrada.setAttribute('aria-expanded', 'false');
            entrada.removeAttribute('aria-activedescendant');
         };
         var escolherTurma = function (valor) {
            turma.value = valor;
            turma.dispatchEvent(new Event('change', { bubbles: true }));
            termoTurma = '';
            entrada.value = textoDaEscolhida();
            fecharLista();
         };
         var refazerTurmas = function () {
            montarTurmas();
            mostrarSegmento();
            if (entrada) {
               termoTurma = '';
               entrada.value = textoDaEscolhida();
               if (!caixaLista.hidden) desenharLista();
            }
            atualizarResumo();
         };
         if (entrada && caixaLista) {
            // Com JavaScript: some o <select>, e o rótulo passa a apontar para a busca
            turma.hidden = true;
            combo.hidden = false;
            var rotuloTurma = form.querySelector('label[for="' + turma.id + '"]');
            if (rotuloTurma) rotuloTurma.htmlFor = entrada.id;
            entrada.value = textoDaEscolhida();
            entrada.addEventListener('focus', function () { entrada.select(); abrirLista(); });
            entrada.addEventListener('click', abrirLista);
            entrada.addEventListener('input', function () {
               termoTurma = entrada.value;
               if (caixaLista.hidden) abrirLista(); else desenharLista();
            });
            entrada.addEventListener('keydown', function (e) {
               if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
                  e.preventDefault();
                  if (caixaLista.hidden) { abrirLista(); return; }
                  destacar(Math.max(0, ativa + (e.key === 'ArrowDown' ? 1 : -1)));
               } else if (e.key === 'Enter') {
                  // Enter escolhe a destacada; nunca envia o formulário daqui
                  e.preventDefault();
                  if (!caixaLista.hidden && ativa >= 0) escolherTurma(opcoesNaLista[ativa].valor);
               } else if (e.key === 'Escape' && !caixaLista.hidden) {
                  e.preventDefault();
                  e.stopPropagation();  // fecha a lista, não a janela
                  termoTurma = '';
                  entrada.value = textoDaEscolhida();
                  fecharLista();
               }
            });
            entrada.addEventListener('blur', function () {
               // Saiu digitando (Tab, toque fora): fica a destacada
               if (termoTurma.trim() && ativa >= 0 && opcoesNaLista[ativa]) { escolherTurma(opcoesNaLista[ativa].valor); return; }
               if (!entrada.value.trim() && turma.value) {
                  // Apagou o texto: tira a turma
                  turma.value = '';
                  turma.dispatchEvent(new Event('change', { bubbles: true }));
               }
               termoTurma = '';
               entrada.value = textoDaEscolhida();
               fecharLista();
            });
         }
         if (data) data.addEventListener('change', refazerTurmas);
         if (campoProfessor) campoProfessor.addEventListener('change', refazerTurmas);
         form.addEventListener('preencher-horarios', refazerTurmas);  // a Agenda preenche a data sem o evento "change"
         form.addEventListener('reset', function () { setTimeout(refazerTurmas, 0); });
         mostrarSegmento();
      }

      // ----- Data: dia da semana escrito e atalhos "Hoje", "Amanhã" e "+1 semana" -----
      var diaSemana = form.querySelector('[data-dia-semana]');
      var atalhos = form.querySelector('[data-atalhos-data]');
      // Declarações de função (e não var): o desenho dos horários, lá em cima, já chama o resumo
      function nomeDoDia(d) {
         return ['domingo', 'segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado'][d.getDay()];
      }
      function paraData(texto) {
         var p = /^(\d{4})-(\d{2})-(\d{2})$/.exec(texto || '');
         return p ? new Date(+p[1], +p[2] - 1, +p[3]) : null;
      }
      function paraTexto(d) {
         return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
      }
      var fechados = (relogio && relogio.diasFechados) || [];
      var proximoAberto = function (d) {
         for (var i = 0; i < 14 && fechados.indexOf(d.getDay()) !== -1; i++) d.setDate(d.getDate() + 1);
         return d;
      };
      function mostrarDiaSemana() {
         if (!diaSemana || !data) return;
         var d = paraData(data.value);
         diaSemana.textContent = d ? '· ' + nomeDoDia(d) : '';
      }
      function datasDosAtalhos() {
         var hoje = paraData(relogio ? relogio.hoje : '') || new Date();
         var amanha = new Date(hoje); amanha.setDate(amanha.getDate() + 1);
         var base = paraData(data && data.value) || hoje;
         var semana = new Date(base); semana.setDate(semana.getDate() + 7);
         return { hoje: hoje, amanha: proximoAberto(amanha), semana: semana, ehAmanha: null };
      }
      function atualizarAtalhos() {
         if (!atalhos || !data) return;
         var datas = datasDosAtalhos();
         var amanhaDeVerdade = paraData(relogio ? relogio.hoje : '') || new Date();
         amanhaDeVerdade.setDate(amanhaDeVerdade.getDate() + 1);
         atalhos.querySelectorAll('[data-atalho-data]').forEach(function (botao) {
            var d = datas[botao.dataset.atalhoData];
            var texto = paraTexto(d);
            botao.dataset.valor = texto;
            if (botao.dataset.atalhoData === 'amanha') {
               // Amanhã a escola fecha: o botão leva ao próximo dia de aula e diz qual é
               botao.textContent = paraTexto(d) === paraTexto(amanhaDeVerdade) ? 'Amanhã' : nomeDoDia(d).replace('-feira', '');
               botao.textContent = botao.textContent.charAt(0).toUpperCase() + botao.textContent.slice(1);
            }
            var foraDoLimite = (data.min && texto < data.min) || (data.max && texto > data.max);
            var fechado = botao.dataset.atalhoData === 'hoje' && fechados.indexOf(d.getDay()) !== -1;
            botao.disabled = !!(foraDoLimite || fechado);
            botao.setAttribute('aria-pressed', texto === data.value ? 'true' : 'false');
         });
      }
      if (atalhos && data) {
         atalhos.hidden = false;
         atalhos.addEventListener('click', function (evento) {
            var botao = evento.target.closest('[data-atalho-data]');
            if (!botao || botao.disabled) return;
            data.value = botao.dataset.valor;
            data.dispatchEvent(new Event('change', { bubbles: true }));
         });
      }
      // Setas ‹ ›: o dia de aula anterior ou o seguinte (pulam os dias em que a escola fecha), dentro do limite de datas
      var setas = form.querySelectorAll('[data-dia-seta]');
      function diaVizinho(passo) {
         var d = paraData(data.value) || paraData(relogio ? relogio.hoje : '') || new Date();
         for (var i = 0; i < 14; i++) {
            d.setDate(d.getDate() + passo);
            if (fechados.indexOf(d.getDay()) === -1) break;
         }
         return paraTexto(d);
      }
      function atualizarSetas() {
         setas.forEach(function (seta) {
            var texto = diaVizinho(+seta.dataset.diaSeta);
            seta.disabled = !!((data.min && texto < data.min) || (data.max && texto > data.max));
         });
      }
      if (data && setas.length) {
         setas.forEach(function (seta) {
            seta.hidden = false;
            seta.addEventListener('click', function () {
               if (seta.disabled) return;
               data.value = diaVizinho(+seta.dataset.diaSeta);
               data.dispatchEvent(new Event('change', { bubbles: true }));
            });
         });
         data.addEventListener('change', atualizarSetas);
         form.addEventListener('preencher-horarios', atualizarSetas);
         form.addEventListener('reset', function () { setTimeout(atualizarSetas, 0); });
         atualizarSetas();
      }
      if (data) {
         data.addEventListener('change', function () { mostrarDiaSemana(); atualizarAtalhos(); atualizarResumo(); });
         form.addEventListener('preencher-horarios', function () { mostrarDiaSemana(); atualizarAtalhos(); });
         form.addEventListener('reset', function () { setTimeout(function () { mostrarDiaSemana(); atualizarAtalhos(); atualizarResumo(); }, 0); });
      }
      mostrarDiaSemana();
      atualizarAtalhos();

      // ----- Resumo no rodapé: o que vai ser reservado, enquanto a pessoa preenche -----
      function atualizarResumo() {
         var resumo = form.querySelector('[data-resumo-reserva]');
         if (!resumo) return;
         var partes = [];
         var d = paraData(data && data.value);
         if (d) {
            var nome = nomeDoDia(d).replace('-feira', '');
            partes.push(nome.charAt(0).toUpperCase() + nome.slice(1) + ', ' +
                        String(d.getDate()).padStart(2, '0') + '/' + String(d.getMonth() + 1).padStart(2, '0'));
         }
         var horas = selects().map(function (s) { return s.value; }).filter(Boolean)
            .map(function (id) { var item = lista.find(function (h) { return String(h.id) === id; }); return item; })
            .filter(Boolean).sort(function (a, b) { return a.inicio - b.inicio; })
            .map(function (item) { return item.rotulo.slice(0, 5); });
         if (horas.length) partes.push(horas.length > 1 ? horas.slice(0, -1).join(', ') + ' e ' + horas[horas.length - 1] : horas[0]);
         if (ambiente && ambiente.selectedOptions[0]) partes.push(ambiente.selectedOptions[0].textContent.trim());
         var campoTurma = form.querySelector('[name=turma]');
         if (campoTurma && campoTurma.value && campoTurma.selectedOptions[0]) partes.push('Turma ' + campoTurma.selectedOptions[0].textContent.trim());
         var para = form.querySelector('[name=para]');
         if (para && para.selectedOptions[0] && para.dataset.voce !== para.value) partes.push('para ' + para.selectedOptions[0].textContent.trim());
         // O que ainda falta (o botão continua ligado: o servidor explica o erro em cada campo)
         var falta = [];
         if (!horas.length) falta.push('horário');
         if (campoTurma && !campoTurma.value) falta.push('turma');
         var campoAula = form.querySelector('[name=aula]');
         if (campoAula && !campoAula.value.trim()) falta.push('aula');
         resumo.innerHTML = '';
         partes.forEach(function (texto) {
            var item = document.createElement('span');
            item.className = 'resumo-item';
            item.textContent = texto;
            resumo.appendChild(item);
         });
         if (falta.length) {
            var aviso = document.createElement('span');
            aviso.className = 'resumo-falta';
            aviso.textContent = 'Falta: ' + (falta.length > 1 ? falta.slice(0, -1).join(', ') + ' e ' + falta[falta.length - 1] : falta[0]);
            resumo.appendChild(aviso);
         }
         resumo.hidden = !partes.length && !falta.length;
      }
      var campoAulaResumo = form.querySelector('[name=aula]');
      if (campoAulaResumo) campoAulaResumo.addEventListener('input', atualizarResumo);
      var campoPara = form.querySelector('[name=para]');
      if (campoPara) { campoPara.dataset.voce = campoPara.value; campoPara.addEventListener('change', atualizarResumo); }
      form.addEventListener('change', function (evento) {
         if (evento.target.matches('[name=ambiente], [name=turma]')) atualizarResumo();
      });
      atualizarResumo();

      // Campos de repetição só aparecem quando há recorrência
      var recorrencia = form.querySelector('[name=recorrencia]');
      var blocoRepeticao = form.querySelector('[data-repeticao]');
      var pularFimDeSemana = form.querySelector('[data-pular-fim-de-semana]');
      function atualizarRecorrencia() {
         if (!recorrencia || !blocoRepeticao) return;
         blocoRepeticao.hidden = recorrencia.value === 'NENHUMA';
         if (pularFimDeSemana) pularFimDeSemana.hidden = recorrencia.value !== 'DIARIA';
      }
      if (recorrencia) recorrencia.addEventListener('change', atualizarRecorrencia);
      atualizarRecorrencia();

      // Cancelar a nova reserva descarta o que foi preenchido, inclusive os horários a mais
      var modal = form.closest('.modal');
      if (modal && caixaExtras) {
         modal.addEventListener('modal-fechado', function () {
            form.reset();
            caixaExtras.innerHTML = '';
            form.querySelectorAll('.campo-erro, .bloco-conflitos, [data-sugestoes]').forEach(function (e) { e.remove(); });
            form.querySelectorAll('.com-erro').forEach(function (e) { e.classList.remove('com-erro'); });
            atualizarRecorrencia();
            desenharHorarios();
            buscarOcupados();
         });
      }

      // Com a janela aberta, o horário que acabou de terminar também fica indisponível
      setInterval(desenharHorarios, 60000);

      desenharHorarios();
      buscarOcupados();
   }

   // Sugestões para a aula (Atividade, Edify Play, Avaliar), 10/12/2026: o placeholder mostra quais são e, enquanto
   // a pessoa digita, o resto da sugestão aparece em cinza dentro do próprio campo ("Av" → "Av|aliar"); Tab (ou a
   // seta para a direita no fim do texto) completa. Sem diferenciar acento e maiúscula. Pelo documento, para valer
   // também na janela de edição, que chega depois. As sugestões vêm no atributo data-completar do campo.
   function semAcento(texto) {
      return String(texto).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
   }
   function sugestaoPara(campo) {
      var texto = semAcento(campo.value);
      if (!texto.trim()) return '';
      var lista = (campo.getAttribute('data-completar') || '').split('|');
      for (var i = 0; i < lista.length; i++) {
         var sugestao = semAcento(lista[i]);
         if (sugestao.length > texto.length && sugestao.indexOf(texto) === 0) return lista[i];
      }
      return '';
   }
   // O "fantasma" fica por cima do campo, com a mesma fonte e o mesmo espaçamento: o que já foi digitado vai
   // transparente (aparece o do campo) e só o resto da sugestão aparece, em cinza
   function fantasmaDe(campo) {
      var fantasma = campo.parentNode.querySelector('.completar-fantasma');
      if (fantasma) return fantasma;
      var embrulho = document.createElement('span');
      embrulho.className = 'campo-completar';
      campo.parentNode.insertBefore(embrulho, campo);
      embrulho.appendChild(campo);
      fantasma = document.createElement('span');
      fantasma.className = 'completar-fantasma';
      fantasma.setAttribute('aria-hidden', 'true');
      embrulho.appendChild(fantasma);
      return fantasma;
   }
   function atualizarFantasma(campo) {
      var sugestao = sugestaoPara(campo);
      var fantasma = campo.parentNode.querySelector('.completar-fantasma');
      if (!sugestao) {
         if (fantasma) fantasma.hidden = true;
         campo.removeAttribute('data-sugestao');
         return;
      }
      fantasma = fantasmaDe(campo);
      var estilo = getComputedStyle(campo);
      ['fontFamily', 'fontSize', 'fontWeight', 'letterSpacing', 'paddingLeft', 'borderLeftWidth']
         .forEach(function (p) { fantasma.style[p] = estilo[p]; });
      fantasma.textContent = '';
      var digitado = document.createElement('span');
      digitado.className = 'completar-digitado';
      digitado.textContent = campo.value;
      fantasma.appendChild(digitado);
      fantasma.appendChild(document.createTextNode(sugestao.slice(campo.value.length)));
      fantasma.hidden = false;
      campo.setAttribute('data-sugestao', sugestao);
   }
   function completar(campo) {
      var sugestao = campo.getAttribute('data-sugestao');
      if (!sugestao) return false;
      campo.value = sugestao;
      campo.dispatchEvent(new Event('input', { bubbles: true }));
      return true;
   }
   document.addEventListener('input', function (evento) {
      if (evento.target.matches && evento.target.matches('input[data-completar]')) atualizarFantasma(evento.target);
   });
   document.addEventListener('keydown', function (evento) {
      var campo = evento.target;
      if (!campo.matches || !campo.matches('input[data-completar]') || !campo.getAttribute('data-sugestao')) return;
      var noFim = campo.selectionStart === campo.value.length && campo.selectionEnd === campo.value.length;
      if ((evento.key === 'Tab' && !evento.shiftKey) || (evento.key === 'ArrowRight' && noFim)) {
         if (completar(campo)) evento.preventDefault();
      } else if (evento.key === 'Escape') {
         var fantasma = campo.parentNode.querySelector('.completar-fantasma');
         if (fantasma) fantasma.hidden = true;
         campo.removeAttribute('data-sugestao');
      }
   });
   document.addEventListener('focusout', function (evento) {
      var campo = evento.target;
      if (!campo.matches || !campo.matches('input[data-completar]')) return;
      var fantasma = campo.parentNode.querySelector('.completar-fantasma');
      if (fantasma) fantasma.hidden = true;
      campo.removeAttribute('data-sugestao');
   });
   // Cancelar e "Nova reserva" limpam o formulário (form.reset): o cinza some junto
   document.addEventListener('reset', function (evento) {
      var campo = evento.target.querySelector && evento.target.querySelector('input[data-completar]');
      if (campo) setTimeout(function () { atualizarFantasma(campo); }, 0);
   }, true);

   document.querySelectorAll('form[data-form-agendamento]').forEach(iniciar);
   // Formulários que chegam depois (janela de edição na página Reservas)
   window.FormAgendamento = { iniciar: iniciar };
})();
