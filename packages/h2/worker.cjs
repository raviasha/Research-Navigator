'use strict'
// Only the server supplies the word cap. Data and protocol are fixed, with no dynamic code or paths.
const { experiment, load } = require('./engine.cjs')
try {
  const [cap, ...extra] = process.argv.slice(2)
  if (extra.length || !['64', '128', '256'].includes(cap)) throw Error('Unknown setting')
  if (process.versions.node.split('.')[0] !== '24') throw Error('Node 24 required')
  const result = experiment(load(), Number(cap))
  process.stdout.write(JSON.stringify({ result, runtime: process.version,
    arch: process.arch, platform: process.platform }))
} catch (error) {
  process.stderr.write(error.message)
  process.exitCode = 1
}
