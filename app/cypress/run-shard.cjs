const fs = require('fs')
const path = require('path')
const cypress = require('cypress')

function listSpecs(directory) {
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap(entry => {
    const filename = path.join(directory, entry.name)
    if (entry.isDirectory()) return listSpecs(filename)
    return entry.isFile() && entry.name.endsWith('.cy.js') ? [filename] : []
  })
}

async function main() {
  const shard = Number(process.env.BROWSER_SHARD ?? 0)
  const shardCount = Number(process.env.BROWSER_SHARD_COUNT ?? 4)
  if (!Number.isInteger(shardCount) || shardCount < 1 ||
      !Number.isInteger(shard) || shard < 0 || shard >= shardCount) {
    throw new Error('Invalid browser shard configuration')
  }
  const inventory = listSpecs('cypress/e2e').sort()
  const assigned = inventory.filter((filename, index) => index % shardCount === shard)
  if (!assigned.length) throw new Error('No browser specifications assigned')
  console.log('Assigned browser specifications:', assigned)
  const results = await cypress.run({
    browser: 'chrome',
    spec: assigned.join(',')
  })
  const runs = Array.isArray(results.runs) ? results.runs : []
  const expected = new Set(assigned.map(filename => path.resolve(filename)))
  const actual = runs.map(run => path.resolve(run.spec.absolute || run.spec.relative))
  const executed = new Set(actual)
  const missing = [...expected].filter(filename => !executed.has(filename))
  const unexpected = actual.filter(filename => !expected.has(filename))
  const report = {
    shard, shardCount, inventoryCount: inventory.length,
    assigned,
    executed: actual.map(filename => path.relative(process.cwd(), filename)),
    missing, unexpected,
    totalTests: results.totalTests,
    passed: results.totalPassed,
    failed: results.totalFailed,
    pending: results.totalPending,
    skipped: results.totalSkipped,
    status: results.status
  }
  fs.writeFileSync('cypress-results-' + shard + '.json', JSON.stringify(report, null, 2) + '\n')
  console.log('BROWSER_SHARD_RESULT ' + JSON.stringify(report))
  if (results.status === 'failed' || (results.totalTests ?? 0) < 1 ||
      results.totalFailed > 0 || (results.totalPending ?? 0) > 0 ||
      (results.totalSkipped ?? 0) > 0 || missing.length || unexpected.length ||
      actual.length !== assigned.length || executed.size !== assigned.length) {
    throw new Error('Browser tests failed or executed specification coverage is incomplete')
  }
}

main().catch(error => {
  console.error(error)
  process.exitCode = 1
})
