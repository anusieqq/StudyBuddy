const test = require('node:test');
const assert = require('node:assert/strict');
global.window = {};
require('../static/challenge-codec.js');
const codec = window.CosmoChallenge;

test('challenge preserves Polish text and limits the card count', () => {
  const cards = Array.from({length:7},(_,i) => ({question:'Pytanie ' + i,answer:'Odpowiedź'}));
  const encoded = codec.encode({topic:'Powtórka',cards});
  const decoded = codec.decode(encoded.fragment);
  assert.equal(encoded.count,5);
  assert.equal(decoded.topic,'Powtórka');
  assert.deepEqual(decoded.cards,cards.slice(0,5));
});

test('empty and oversized challenges are rejected', () => {
  assert.throws(() => codec.encode({topic:'Empty',cards:[]}));
  assert.throws(() => codec.encode({topic:'Long',cards:[{question:'Q',answer:'a'.repeat(7000)}]}));
  assert.throws(() => codec.decode('invalid'));
});
