const { test, expect } = require('@playwright/test');

// Keep application traffic on the local demo. Never forward a stray provider request.
test.beforeEach(async ({ context, baseURL }) => {
  const chatURL = new URL('/chat', baseURL).href;
  await context.route('**/*', (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const localRead = url.origin === baseURL && request.method() === 'GET';
    const localTurn = url.href === chatURL && request.method() === 'POST';
    if (localRead || localTurn) return route.continue();
    expect.soft(localRead || localTurn, 'Unexpected demo request').toBe(true);
    return route.abort();
  });
});

function demoForm(page) {
  return {
    prompt: (slot) =>
      page.getByRole('textbox', {
        name: `Character ${slot} Prompt:`,
        exact: true,
      }),
    start: page.getByRole('button', { name: 'Start Conversation' }),
    waiting: page.getByRole('button', { name: /Waiting for replies/ }),
    replies: page.locator('[aria-live="polite"]').getByRole('paragraph'),
    alert: page.getByRole('alert'),
  };
}

module.exports = { test, expect, demoForm };
