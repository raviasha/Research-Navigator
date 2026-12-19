// M6 · R04–R06 · T10. This suite checks deterministic parity, never evidence eligibility.
'use strict'
const { test } = require('node:test')
const assert = require('node:assert/strict')
const { load, rankPair, validateDataset, experiment } = require('./engine.cjs')
const data = load()
const { runs } = require('./reference-run.json')

for (const oracle of runs) {
  test(`${oracle.cap} words · identical paired ranks, hits and per-session sizes`, () => {
    const result = experiment(data, oracle.cap)
    for (const key of Object.keys(oracle)) {
      if (!['times','low','median','high'].includes(key))
        assert.deepEqual(result[key], oracle[key], key)
    }
    assert.equal(result.times.length, 5)
    assert.deepEqual(result.projected, result.times.map(t=>t * (2278/979)))
    assert.equal(result.low, Math.min(...result.projected))
    assert.equal(result.high, Math.max(...result.projected))
    for (const row of data.sample) {
      const {a, b} = rankPair(row.q, row.docs, oracle.cap, true)
      assert.deepEqual(a.lengths, row.docs.map(d=>Math.min(oracle.cap, d[1].length)))
      assert.deepEqual(a.lengths, b.lengths)
    }
  })
}

test('a different valid scoring reference leaves the complete rankings intact', () => {
  const original = data.sample[0]
  const before = rankPair(original.q, original.docs, 128, false)
  const changed = structuredClone(original)
  const oldHit = before.a.ids.slice(0, 5).includes(original.gold)
  changed.gold = before.a.ids[oldHit ? 5 : 0]
  const after = rankPair(changed.q, changed.docs, 128, true)
  assert.deepEqual(after, before)
  assert.notEqual(after.a.ids.slice(0, 5).includes(changed.gold), oldHit)
})

test('reject altered aggregate, role, reference, sample, cap or pass count', () => {
  for (const edit of [
    d=>d.size++, d=>d.eligible--, d=>d.sample[0].docs[0][2]=[],
    d=>d.sample[0].gold='none', d=>d.sample[0].q[0]++, d=>d.sample.push(d.sample[1]),
  ]) {
    const altered = structuredClone(data)
    edit(altered)
    assert.throws(()=>validateDataset(altered))
  }
  assert.throws(()=>experiment(data, 192))
  assert.throws(()=>experiment(data, 128, 6))
})
