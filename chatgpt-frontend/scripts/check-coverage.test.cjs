const assert = require('node:assert/strict');
const { join, resolve } = require('node:path');
const { test } = require('node:test');
const { checkCoverage, sourceModules } = require('./check-coverage.cjs');

const entry = join('src', 'index.js');

function report(coveredLines, totalLines, coveredBranches = 17) {
  const measures = {
    lines: { covered: coveredLines, total: totalLines },
    branches: { covered: coveredBranches, total: 20 },
  };
  return { total: measures, [resolve(entry)]: measures };
}

test('require more than 90% of lines using raw counts even near a rounding boundary', () => {
  assert.throws(() => checkCoverage(report(9, 10), [entry]), /must exceed 90%/);
  checkCoverage(report(9001, 10001), [entry]);
});

test('85% of branches passes and fewer covered branches fail', () => {
  checkCoverage(report(10, 10, 17), [entry]);
  assert.throws(
    () => checkCoverage(report(10, 10, 16), [entry]),
    /must reach 85%/,
  );
});

test('missing source entries cannot hide behind perfect totals', () => {
  const files = [entry, 'src/unimported.js'];
  assert.throws(() => checkCoverage(report(10, 10), files), /unimported.js/);
});

test('incomplete reports and invalid totals fail closed', () => {
  assert.throws(() => checkCoverage(report(10, 10), []), /No browser source/);
  for (const summary of [
    report(11, 10),
    report(-1, 10),
    report(null, 10),
    report(0, 0),
  ]) {
    assert.throws(() => checkCoverage(summary, [entry]));
  }
});

test('startup is included while test files and setup stay outside the metric', () => {
  const files = sourceModules();
  assert.ok(files.includes(entry));
  assert.ok(
    !files.some(
      (file) => file.includes('.test.') || file.includes('setupTests.'),
    ),
  );
});
