const { test, expect, demoForm } = require('./demo.cjs');

test('a double click sends each filled slot once, including repeats', async ({
  page,
  baseURL,
}) => {
  const form = demoForm(page);
  const chatURL = new URL('/chat', baseURL).href;
  const requests = [];
  const statuses = [];
  page.on('response', (response) => {
    if (response.url() === chatURL) statuses.push(response.status());
  });

  // Keep the first real response pending until both clicks have landed.
  const gate = Promise.withResolvers();
  await page.route(chatURL, async (route) => {
    requests.push(route.request().postDataJSON());
    if (requests.length === 1) await gate.promise;
    await route.fallback();
  });

  await page.goto('/');
  await form.prompt(1).fill('A');
  await form.prompt(2).fill('   ');
  await form.prompt(3).fill('A');
  await form.prompt(5).fill('B');
  try {
    await form.start.dblclick();
    await expect(form.waiting).toBeDisabled();
    await expect.poll(() => requests.length).toBe(1);
  } finally {
    gate.resolve();
  }

  await expect(form.start).toBeEnabled();
  expect(requests).toEqual([{ prompt: 'A' }, { prompt: 'A' }, { prompt: 'B' }]);
  expect(statuses).toEqual([200, 200, 200]);
  await expect(form.replies).toHaveText([
    'Local demo: A',
    'Local demo: A',
    'Local demo: B',
  ]);
  await expect(form.alert).toHaveCount(0);
});
