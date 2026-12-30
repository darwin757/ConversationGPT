const { defineConfig } = require('@playwright/test');

const port = Number(process.env.WEB_PORT ?? 3000);

module.exports = defineConfig({
  testDir: './browser',
  outputDir: '../test-results',
  forbidOnly: true,
  workers: 1,
  timeout: 20_000,
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    serviceWorkers: 'block',
  },
  projects: [
    { name: 'chromium', use: { browserName: 'chromium' } },
    { name: 'firefox', use: { browserName: 'firefox' } },
  ],
});
