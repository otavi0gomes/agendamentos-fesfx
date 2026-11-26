// Testes da lógica da página Reservas ("Carregar mais", lote, atalhos e janela de edição).
// Rodar:  node --test tests_js/reservas.test.js
'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');

const L = require(path.join(__dirname, '..', 'agendamentos', 'static', 'agendamentos', 'js', 'reservas_logica.js'));
const BASE = 'http://localhost:8000/';

test('carregar mais pede só o pedaço da lista, mantendo os filtros', () => {
   assert.equal(L.comParametro('/?busca=lab&page=2', BASE, 'parcial', 'lista'), '/?busca=lab&page=2&parcial=lista');
   assert.equal(L.comParametro('/agendamento/5/editar/', BASE, 'parcial', '1'), '/agendamento/5/editar/?parcial=1');
});

test('o mesmo dia continua no mesmo grupo; dias novos entram no fim', () => {
   assert.deepEqual(L.planoDeJuncao(['2026-10-22', '2026-10-23'], ['2026-10-23', '2026-10-24']), [
      { dia: '2026-10-23', acao: 'juntar' },
      { dia: '2026-10-24', acao: 'acrescentar' },
   ]);
   assert.deepEqual(L.planoDeJuncao([], ['2026-10-22']), [{ dia: '2026-10-22', acao: 'acrescentar' }]);
});

test('lote conta cada reserva, e a série inteira quando agrupada', () => {
   assert.equal(L.totalReservas([]), 0);
   assert.equal(L.totalReservas(['7']), 1);
   assert.equal(L.totalReservas(['7', '12,13,14']), 4);
   assert.equal(L.textoContagem(1), '1 reserva marcada');
   assert.equal(L.textoContagem(3), '3 reservas marcadas');
});

test('lote confirma com o texto certo', () => {
   assert.match(L.textoConfirmacao('excluir', 2, ''), /^Cancelar o horário de 2 reservas\? .*desfazer/);
   assert.equal(L.textoConfirmacao('transferir', 1, 'Ana Ribeiro'),
      'Passar 1 reserva para Ana Ribeiro? As que já aconteceram ficam como estão.');
});

test('atalhos só valem fora dos campos e sem janela aberta', () => {
   assert.equal(L.acaoDoAtalho({ key: '/' }), 'busca');
   assert.equal(L.acaoDoAtalho({ key: 'n' }), 'nova');
   assert.equal(L.acaoDoAtalho({ key: 'N' }), 'nova');
   assert.equal(L.acaoDoAtalho({ key: 'n', digitando: true }), null);
   assert.equal(L.acaoDoAtalho({ key: '/', modalAberto: true }), null);
   assert.equal(L.acaoDoAtalho({ key: 'n', ctrl: true }), null);
   assert.equal(L.acaoDoAtalho({ key: 'x' }), null);
});

test('janela de edição: erro nos campos, salvo ou recusado', () => {
   assert.equal(L.respostaDaJanela('1', null), 'mostrar-erros');
   assert.equal(L.respostaDaJanela(null, { ok: true }), 'recarregar');
   assert.equal(L.respostaDaJanela(null, { erro: 'No modo "Ver como" nada é salvo.' }), 'erro');
});
