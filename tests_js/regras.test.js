// Testes das regras de data e horário usadas nas telas.
// Rodar:  node --test tests_js/regras.test.js
// (também rodam junto com os testes do Django, se o Node estiver instalado)
'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');

const Regras = require(path.join(__dirname, '..', 'agendamentos', 'static', 'agendamentos', 'js', 'regras.js'));

test('chaves de dia e de mês com zero à esquerda', () => {
   assert.equal(Regras.chaveDia(2026, 0, 5), '2026-01-05');
   assert.equal(Regras.chaveDia(2026, 11, 31), '2026-12-31');
   assert.equal(Regras.chaveMes(2026, 9), '2026-10');
});

test('domingo é fechado pelos dias da semana', () => {
   assert.equal(Regras.motivoFechado(2026, 9, 25, [0], {}), 'Fechado'); // 25/10/2026, domingo
   assert.equal(Regras.motivoFechado(2026, 9, 26, [0], {}), null);       // segunda
   assert.equal(Regras.motivoFechado(2026, 9, 24, [0, 6], {}), 'Fechado'); // sábado também fechado
});

test('feriado cadastrado mostra o motivo, mesmo num dia de semana', () => {
   const semAula = { '2026-11-02': 'Finados' };
   assert.equal(Regras.motivoFechado(2026, 10, 2, [0], semAula), 'Finados');
   assert.equal(Regras.motivoFechado(2026, 10, 3, [0], semAula), null);
   assert.equal(Regras.motivoFechado(2026, 10, 3, [0], undefined), null);
});

test('horário de outro dia nunca está encerrado', () => {
   const relogio = { hoje: '2026-10-20', minutos: 23 * 60, bloquearAoIniciar: true };
   assert.equal(Regras.horarioEncerrado({ inicio: 420, fim: 470 }, '2026-10-21', relogio, 0), false);
});

test('hoje: bloqueia quando o horário começa', () => {
   const relogio = { hoje: '2026-10-20', minutos: 13 * 60 + 10, bloquearAoIniciar: true };
   assert.equal(Regras.horarioEncerrado({ inicio: 780, fim: 830 }, '2026-10-20', relogio, 0), true);  // 13:00 já começou
   assert.equal(Regras.horarioEncerrado({ inicio: 830, fim: 880 }, '2026-10-20', relogio, 0), false); // 13:50 ainda não
});

test('hoje: com o bloqueio no fim, aula em andamento ainda vale', () => {
   const relogio = { hoje: '2026-10-20', minutos: 13 * 60 + 10, bloquearAoIniciar: false };
   assert.equal(Regras.horarioEncerrado({ inicio: 780, fim: 830 }, '2026-10-20', relogio, 0), false);
   assert.equal(Regras.horarioEncerrado({ inicio: 720, fim: 770 }, '2026-10-20', relogio, 0), true);
});

test('durante a aula: fecha quando faltam 15 minutos para terminar', () => {
   const aula = { inicio: 780, fim: 830 }; // 13:00 às 13:50
   const as = (h, m) => ({ hoje: '2026-10-20', minutos: h * 60 + m, bloquearAoIniciar: false, minutosAntesDoFim: 15 });
   assert.equal(Regras.horarioEncerrado(aula, '2026-10-20', as(13, 34), 0), false); // faltam 16 minutos
   assert.equal(Regras.horarioEncerrado(aula, '2026-10-20', as(13, 35), 0), true);  // faltam 15: fechou
});

test('o relógio anda enquanto a página fica aberta', () => {
   const relogio = { hoje: '2026-10-20', minutos: 12 * 60 + 55, bloquearAoIniciar: true };
   const aula = { inicio: 780, fim: 830 }; // 13:00
   assert.equal(Regras.horarioEncerrado(aula, '2026-10-20', relogio, 0), false);
   assert.equal(Regras.horarioEncerrado(aula, '2026-10-20', relogio, 6), true); // 6 minutos depois: 13:01
});

test('sem relógio do servidor nada é bloqueado', () => {
   assert.equal(Regras.horarioEncerrado({ inicio: 0, fim: 1 }, '2026-10-20', null, 0), false);
});
