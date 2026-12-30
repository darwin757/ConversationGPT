const { test, expect, demoForm } = require('./demo.cjs');

test('a stalled request stops at the configured 60-second deadline', async ({
  page,
}) => {
  // Native XHR deadlines do not follow the browser's JavaScript clock.
  // Simulate only the timeout event, using the deadline Axios actually set.
  await page.addInitScript(() => {
    window.pendingTurns = [];
    window.XMLHttpRequest.prototype.send = function (body) {
      window.pendingTurns.push(JSON.parse(body).prompt);
      if (this.timeout > 0) {
        window.setTimeout(
          () => this.dispatchEvent(new ProgressEvent('timeout')),
          this.timeout,
        );
      }
    };
  });
  const form = demoForm(page);
  await page.clock.install({ time: new Date('2026-01-01T00:00:00Z') });
  await page.goto('/');
  await form.prompt(1).fill('A');
  await form.prompt(2).fill('B');
  await form.start.focus();
  await page.clock.pauseAt(new Date('2026-01-01T00:01:00Z'));
  await page.keyboard.press('Enter');
  await expect(form.waiting).toBeDisabled();
  await page.clock.fastForward(59_999);
  await expect(form.waiting).toBeDisabled();
  await expect(form.alert).toHaveCount(0);
  await page.clock.fastForward(1);
  await expect(form.alert).toHaveText(/stopped.*retry/i);
  await expect(form.start).toBeEnabled();
  expect(await page.evaluate(() => window.pendingTurns)).toEqual(['A']);
});
