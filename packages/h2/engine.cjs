'use strict'
// M6 · R04–R06 · Port of the supplied pilot/engine.js, RN-BM25-1.0.
// Keep the development labels and server's decision policy out of rankDocs.
const { readFileSync } = require('node:fs')
const { createHash } = require('node:crypto')
const { join } = require('node:path')
const protocol = 'RN-BM25-1.0'
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex')
const sampleHash = '60abae43abce3a77e6ed01b614cd76d264627e7313fc9e67bbc0053d69b50ea2'

function load() {
  const bytes = readFileSync(join(__dirname, 'data.json'))
  if (sha256(bytes) !== 'd5571242ad5f2b6f733c353c0a26a6be812515c54ea42ca7fff1c50699ab69f8')
    throw Error('Pinned data digest mismatch')
  return JSON.parse(bytes)
}

function validateDataset(data) {
  if (data.sample.length !== 20 || data.all !== 56 || data.eligible !== 47 ||
      data.pilotSize !== 979 || data.size !== 2278 || Object.keys(data.excluded).length !== 9 ||
      data.rev !== '98d7416c24c778c2fee6e6f3006e7a073259d48f' || data.split !== 'RN-v1' ||
      data.source !== 'd6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442')
    throw Error('Unexpected coverage manifest')
  const valid = v => Array.isArray(v) && v.length && v.every(t => Number.isSafeInteger(t) && t > 0)
  const ids = new Set()
  const references = new Set()
  let count = 0
  for (const row of data.sample) {
    const sessions = new Set(row.docs.map(d => d[0]))
    if (ids.has(row.id) || !valid(row.q) || sessions.size <= 5 ||
        sessions.size !== row.docs.length || !sessions.has(row.gold) || references.has(row.gold) ||
        row.docs.some(([id, a, b]) => !/^[0-9a-f]{12}$/.test(id) || !valid(a) || !valid(b)))
      throw Error('Check case ID, query, session, reference and both speaker roles')
    ids.add(row.id)
    references.add(row.gold)
    count += row.docs.length
  }
  if (count !== data.pilotSize || data.sha !== sampleHash || sha256(JSON.stringify(data.sample)) !== sampleHash)
    throw Error('Development split integrity check failed')
}

function rankDocs(query, documents, cap, mixed) {
  const terms = [...new Set(query)]
  const N = documents.length
  const lengths = [], freq = [], df = new Map()
  let total = 0
  for (const [, user, reply] of documents) {
    const n = Math.min(cap, user.length)
    const a = mixed ? Math.min(Math.floor(n / 2), reply.length) : 0
    const tf = new Map()
    let length = 0
    function add(word) {
      tf.set(word, (tf.get(word) || 0) + 1)
      length++
    }
    for (let i = 0; i < n - a; i++) add(user[i])
    for (let i = 0; i < a; i++) add(reply[i])
    for (const word of terms) if (tf.has(word)) df.set(word, (df.get(word) || 0) + 1)
    freq.push(tf)
    lengths.push(length)
    total += length
  }
  const avg = total / N
  const sorted = documents.map(([id], i) => {
    const bm = 1.2 * (.25 + .75 * lengths[i] / avg)
    let score = 0
    for (const term of terms) {
      const tf = freq[i].get(term) || 0
      if (!tf) continue
      const hits = df.get(term)
      score += Math.log(1 + (N - hits + .5) / (hits + .5)) * tf * 2.2 / (tf + bm)
    }
    return { id, score }
  }).sort((u,v) => v.score - u.score || (u.id < v.id ? -1 : u.id > v.id ? 1 : 0))
  return { ids: sorted.map(x => x.id), total, lengths }
}

function rankPair(query, docs, cap, mixedFirst) {
  const arm = mixed => rankDocs(query, docs, cap, mixed)
  const first = arm(mixedFirst), second = arm(!mixedFirst)
  if (first.lengths.some((n, i) => n !== second.lengths[i] || n !== Math.min(cap, docs[i][1].length)))
    throw Error('Paired session word counts differ')
  return mixedFirst ? { a: second, b: first } : { a: first, b: second }
}

function experiment(data, cap, passes = 5) {
  if (![64,128,256].includes(cap) || passes !== 5) throw Error('Unsupported protocol')
  validateDataset(data)
  const times = [], cases = []
  let A = 0, B = 0, better = 0, worse = 0, same = 0, tokenCount = 0
  for (let pass = 0; pass < passes; pass++) {
    const started = performance.now()
    for (const [i, row] of data.sample.entries()) {
      const { a, b } = rankPair(row.q, row.docs, cap, Boolean((pass + i) % 2))
      // Gold reference first enters scoring after both complete rankings.
      const rankA = a.ids.indexOf(row.gold) + 1, rankB = b.ids.indexOf(row.gold) + 1
      if (pass === 0) {
        const x = Number(rankA <= 5), y = Number(rankB <= 5)
        A += x
        B += y
        better += Number(y > x)
        worse += Number(y < x)
        same += Number(y === x)
        tokenCount += a.total
        cases.push({ question: row.id, sessions: row.docs.length, words: a.total,
          rankA, rankB, reference: row.gold, topA: a.ids.slice(0,5), topB: b.ids.slice(0,5) })
      } else if (rankA !== cases[i].rankA || rankB !== cases[i].rankB) {
        throw Error('Rank inconsistency across timing repeats')
      }
    }
    times.push(performance.now() - started)
  }
  const projected = times.map(ms => ms * (data.size / data.pilotSize))
  const [low,,median,,high] = [...projected].sort((a,b) => a - b)
  const n = cases.length
  return { protocol, source: data.source, sampleHash, cap, passes, times, projected, low, median, high,
    tokenCount, A, B, n, better, worse, same, delta: 100 * (B - A) / n, cases }
}
module.exports = { load, validateDataset, rankPair, experiment }
