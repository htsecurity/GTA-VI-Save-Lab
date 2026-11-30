// End-to-end tests of the real desktop app against a save of your own (see tests/e2e/real-save.spec.mjs).
import { defineConfig } from 'playwright/test';

export default defineConfig({
  testDir: 'tests/e2e',
  workers: 1,
  timeout: 180_000,
  reporter: 'list',
});
