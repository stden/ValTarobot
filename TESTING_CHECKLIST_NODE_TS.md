# TESTING_CHECKLIST_NODE_TS.md

## Before merge
- [ ] `npm test` / `pnpm test` / project equivalent passes
- [ ] `npm run lint` passes where configured
- [ ] `npm run build` passes for apps/libraries
- [ ] New logic has tests
- [ ] Bug fixes include regression tests
- [ ] Core user flows covered by E2E only when high-value
- [ ] No brittle selector / sleep-based E2E hacks

## Node/TS-specific best practices
- [ ] Use Vitest/Jest for unit and integration tests
- [ ] Use Playwright for E2E where browser flows matter
- [ ] Mock HTTP / DB / time boundaries, not internal domain logic
- [ ] Prefer data-driven tests for validators and transformations
- [ ] Keep React/Vue/Svelte component tests behavior-focused
- [ ] Avoid snapshot overuse; prefer explicit assertions
- [ ] Separate fast unit tests from slow E2E suites
- [ ] Ensure async tests await real completion conditions

## CI minimum
- [ ] install
- [ ] lint
- [ ] build
- [ ] unit/integration tests
- [ ] E2E only for critical apps
