const assert = require('node:assert/strict');
const { test } = require('node:test');
const { ESLint } = require('eslint');

const linter = new ESLint();

async function lintDecisions(count, filePath) {
  const branches = Array.from(
    { length: count },
    (unusedValue, status) => `if (status === ${status}) return ${status};`,
  ).join('\n');
  const [result] = await linter.lintText(
    `/** Return the matching status or null. */
    export function classify(status) { ${branches} return null; }`,
    { filePath },
  );
  return result.messages;
}

for (const filePath of [
  'src/sample.js',
  'src/sample.tsx',
  'scripts/sample.cjs',
]) {
  test(`accepts ten paths in ${filePath}`, async () => {
    assert.deepEqual(await lintDecisions(9, filePath), []);
  });

  test(`rejects eleven paths in ${filePath}`, async () => {
    const messages = await lintDecisions(10, filePath);
    assert.equal(messages.length, 1);
    assert.equal(messages[0].ruleId, 'complexity');
    assert.equal(messages[0].severity, 2);
    assert.match(
      messages[0].message,
      /complexity of 11.*Maximum allowed is 10/,
    );
  });
}
