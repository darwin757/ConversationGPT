const { globSync, readFileSync, statSync } = require('node:fs');
const { resolve } = require('node:path');

/** Check the shipped files independently of Jest's imported-module list. */
function sourceModules() {
  const application = globSync('src/**/*.{js,jsx,mjs,cjs,ts,tsx}', {
    exclude: [
      'src/setupTests.*',
      'src/**/__tests__/**',
      'src/**/__mocks__/**',
      'src/**/*.{test,spec}.*',
      'src/**/*.d.ts',
    ],
  });
  return application.concat(globSync('public/**/*.{js,mjs,cjs}'));
}

function readCounts(metric, counts) {
  const { covered, total } = counts ?? {};
  if (
    !Number.isSafeInteger(covered) ||
    !Number.isSafeInteger(total) ||
    covered < 0 ||
    total < covered
  ) {
    throw new Error(`Invalid ${metric} counts in the coverage summary.`);
  }
  return { covered, total };
}

/** Use integer counts so the strict line floor survives percentage rounding. */
function checkCoverage(summary, files) {
  if (!files.length) throw new Error('No browser source modules found.');
  const missing = files.filter(
    (file) => !Object.hasOwn(summary, resolve(file)),
  );
  if (missing.length) {
    throw new Error(`Missing coverage for ${missing.join(', ')}`);
  }

  const lines = readCounts('line', summary.total?.lines);
  const branches = readCounts('branch', summary.total?.branches);
  const failures = [];
  if (lines.covered * 100 <= lines.total * 90) {
    failures.push(`Lines ${lines.covered}/${lines.total} must exceed 90%.`);
  }
  if (branches.covered * 100 < branches.total * 85) {
    failures.push(
      `Branches ${branches.covered}/${branches.total} must reach 85%.`,
    );
  }
  if (failures.length) throw new Error(failures.join(' '));
}

if (require.main === module) {
  try {
    const summary = JSON.parse(
      readFileSync('coverage/coverage-summary.json', 'utf8'),
    );
    for (const report of [
      'coverage/html/index.html',
      'coverage/coverage-final.json',
    ]) {
      if (!statSync(report).size) throw new Error(`Empty report: ${report}`);
    }
    checkCoverage(summary, sourceModules());
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}

module.exports = { checkCoverage, sourceModules };
