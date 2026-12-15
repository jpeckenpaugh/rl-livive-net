# CI evidence (scored commit)

Recorded to support an AI Atlas rescan for the scored revision. No workflow
files or triggers were changed.

- Scored commit: `c885e3644de59acf026767d8cc3ddc9768b334c3` (`c885e36`)
- Current HEAD / `origin/main` at verification: same commit; clean working tree
- Workflow: `.github/workflows/ci.yml` (`CI`)
- Trigger: `push` to `main`
- Run: **49091496341** (run #8, attempt 1), `completed` / `success`
- Run URL: https://github.com/jpeckenpaugh/rl-livive-net/actions/runs/49091496341
- Job: `test` (**151008826689**), `success`
- Job URL: https://github.com/jpeckenpaugh/rl-livive-net/actions/runs/49091496341/job/151008826689
- Test step: `Run unit tests` — `node --test tests/*.test.mjs`
- Node version: `actions/setup-node@v4` requested `20`; log reports `node: v20.20.2`
- Test totals from the job log: `1..36`, `# tests 36`, `# pass 36`, `# fail 0`,
  `# cancelled 0`, `# skipped 0`, `# todo 0`
- Test files in repository: 8 (`tests/*.test.mjs`)
- Local reproduction on Node `v26.12.0`: `node --test tests/*.test.mjs` → 36 pass, 0 fail

The log includes a warning that `actions/checkout@v4` and
`actions/setup-node@v4` target Node.js 20 and are being forced onto Node.js 24;
this concerns the action runtime, not the test runtime, which used Node 20.20.2.

Atlas reported “No test run recognized” for this revision. The completed green
run above on the exact scored SHA, with 36 passing tests on Node 20, is the
evidence for a rescan. No duplicate workflow is needed.
