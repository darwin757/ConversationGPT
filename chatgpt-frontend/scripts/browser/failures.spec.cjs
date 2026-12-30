const { test, expect, demoForm } = require('./demo.cjs');

const retryMessage =
  'Conversation stopped because a reply was unavailable. Start again to retry from the beginning.';

test.use({ viewport: { width: 320, height: 640 } });

test('the labeled prompts lead to Start and an empty attempt stays local', async ({
  page,
}) => {
  const form = demoForm(page);
  const submissions = [];
  page.on('request', (request) => {
    if (request.method() === 'POST') submissions.push(request.url());
  });
  await page.goto('/');
  for (let slot = 1; slot <= 5; slot += 1) {
    await page.keyboard.press('Tab');
    await expect(form.prompt(slot)).toBeFocused();
  }
  await page.keyboard.press('Tab');
  await expect(form.start).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(form.alert).toHaveText(
    'Enter at least one character prompt to start.',
  );
  await expect(form.start).toBeFocused();
  expect(submissions).toEqual([]);
});

for (const failure of [
  { name: 'malformed', status: 200, json: { response: 42 } },
  { name: 'blank', status: 200, json: { response: '   ' } },
  {
    name: 'unavailable',
    status: 503,
    json: { detail: 'synthetic diagnostic' },
  },
]) {
  test(`keyboard restart after a second reply is ${failure.name}`, async ({
    page,
  }) => {
    const form = demoForm(page);
    const firstAnswer = 'x'.repeat(100);
    const requests = [];
    const gate = Promise.withResolvers();
    let navigations = 0;
    page.on('framenavigated', (frame) => {
      if (frame === page.mainFrame()) navigations += 1;
    });
    await page.route('/chat', async (route) => {
      const { prompt } = route.request().postDataJSON();
      requests.push(prompt);
      if (requests.length === 2) {
        await gate.promise;
        return route.fulfill({ status: failure.status, json: failure.json });
      }
      const response = requests.length === 1 ? firstAnswer : 'Retry ' + prompt;
      await route.fulfill({ json: { response } });
    });

    await page.goto('/');
    await form.prompt(1).fill('A');
    await form.prompt(2).fill('B');
    await form.prompt(3).fill('C');
    try {
      await form.start.press('Enter');
      await expect(form.replies).toHaveText([firstAnswer]);
      await expect(form.waiting).toBeDisabled();
      for (let slot = 1; slot <= 5; slot += 1) {
        await expect(form.prompt(slot)).toBeDisabled();
      }
    } finally {
      gate.resolve();
    }

    await expect(form.alert).toHaveText(retryMessage);
    await expect(page.locator('body')).not.toContainText(
      'synthetic diagnostic',
    );
    await expect(form.replies).toHaveText([firstAnswer]);
    expect(requests).toEqual(['A', 'B']);
    const overflow = await page.evaluate(() => {
      const root = document.documentElement;
      return root.scrollWidth - root.clientWidth;
    });
    expect(overflow).toBe(0);
    await expect(form.start).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(form.replies).toHaveText(['Retry A', 'Retry B', 'Retry C']);
    await expect(form.alert).toHaveCount(0);
    expect(requests).toEqual(['A', 'B', 'A', 'B', 'C']);
    expect(navigations).toBe(1);
  });
}
