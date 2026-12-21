import { defineConfig } from 'cypress'
import failFastPlugin from 'cypress-fail-fast/plugin'

export default defineConfig({
  e2e: {
    expose: {
      failFastEnabled: false,
      failFastIgnorePerTestConfig: true
    },
    setupNodeEvents(on, config) {
      failFastPlugin(on, config)
      return config
    }
  }
})
