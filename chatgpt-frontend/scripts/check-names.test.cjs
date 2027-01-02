const assert = require('node:assert/strict');
const { test } = require('node:test');
const { ESLint } = require('eslint');

// Exercise each file's real ESLint configuration without writing invalid fixtures.
const linter = new ESLint();

for (const [filePath, source] of [
  ['src/sample.js', 'export const x = 1'],
  ['src/sample.jsx', 'export function Row(p) { return <p>{p.text}</p> }'],
  ['src/sample.test.js', 'export const read = ({ x }) => x'],
  ['src/sample.js', 'export const read = ({ value: x }) => x'],
  ['src/sample.js', 'export const read = ({ x = 1 }) => x'],
  ['src/sample.js', 'export const [x] = [1]'],
  ['src/sample.js', 'export const count = (...x) => x.length'],
  ['src/sample.js', 'try {} catch (e) { console.warn(e) }'],
  ['src/sample.js', 'export function f() {}'],
  ['src/sample.js', 'export const render = function f() {}'],
  ['src/sample.js', 'export class C {}'],
  ['src/sample.js', 'export const View = class C {}'],
  ['src/sample.js', 'export class View { m() {} }'],
  ['src/sample.js', 'export const view = { m() {} }'],
  ['src/sample.js', "export const view = { 'm'() {} }"],
  ['src/sample.js', "import R from 'view'; export default R"],
  ['src/sample.mjs', "import { render as r } from 'view'; export default r"],
  ['src/sample.js', "import * as R from 'view'; export default R"],
  ['public/sample.js', 'for (const x of []) console.log(x)'],
  ['scripts/sample.cjs', 'module.exports = [1].map(x => x + 1)'],
  ['src/sample.ts', 'export type X = string'],
  ['src/sample.ts', 'export type Holder<T> = { value: T }'],
  ['src/sample.ts', 'export interface View { m(): void }'],
  ['src/sample.ts', 'export interface View { [x: string]: string }'],
  ['src/sample.ts', 'export type Handler = (x: string) => void'],
  ['src/sample.ts', 'export class View { constructor(public x: string) {} }'],
  ['src/sample.tsx', 'export const F = () => <p />'],
]) {
  test(`rejects a short binding in ${filePath} — ${source}`, async () => {
    const [result] = await linter.lintText(source, { filePath });
    assert.ok(
      result.messages.some(
        ({ severity, ruleId }) =>
          severity === 2 &&
          ['id-length', 'no-restricted-syntax'].includes(ruleId),
      ),
      JSON.stringify(result.messages),
    );
  });
}

test('allows external fields, imported names and JSX tags with descriptive locals', async () => {
  const [result] = await linter.lintText(
    `import { x as offset } from 'coordinates';
     /** Display a point with its horizontal offset. */
     export function Point({ x: horizontal, location }) {
       const point = { x: horizontal + offset, y: location.y };
       return <p>{point.x}, {point.y}</p>;
     }`,
    { filePath: 'src/Point.jsx' },
  );
  assert.deepEqual(result.messages, []);
});
