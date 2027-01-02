const assert = require('node:assert/strict');
const { test } = require('node:test');
const { ESLint } = require('eslint');

const linter = new ESLint();

for (const [filePath, source] of [
  ['src/service.js', 'export async function send(prompt) { return prompt; }'],
  ['src/service.ts', 'export const count = (text: string) => text.length;'],
  [
    'src/service.js',
    `/** Keep the last completed reply. */
     export class Transcript {
       // A line comment does not document the public contract.
       clear() { this.reply = null; }
     }`,
  ],
]) {
  test(`requires a JSDoc block in ${filePath} for ${source}`, async () => {
    const [result] = await linter.lintText(source, { filePath });
    assert.deepEqual(
      result.messages.map(({ ruleId, severity }) => [ruleId, severity]),
      [['require-jsdoc', 2]],
    );
  });
}

test('accepts a documented service and its public method', async () => {
  const [result] = await linter.lintText(
    `/** Keep the last completed reply. */
     export class Transcript {
       /** Forget the reply when the user starts a new run. */
       clear() { this.reply = null; }
     }`,
    { filePath: 'src/service.js' },
  );
  assert.deepEqual(result.messages, []);
});
