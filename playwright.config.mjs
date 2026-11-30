// UI tests run the editor page from disk against the fake bridge in tests/ui/fake-bridge.js.
import { defineConfig, devices } from 'playwright/test';

export default defineConfig({
  testDir: 'tests/ui',
  fullyParallel: true,
  reporter: 'list',
  use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 }, locale: 'en-US' },
});
