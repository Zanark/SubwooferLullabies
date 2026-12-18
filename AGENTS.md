# SubwooferLullabies contributor contract

SubwooferLullabies is a static, browser-playable PS1-style 3D cassette archive.
Preserve the authored music/artwork catalogue, Three.js scene, Vite static build,
and GitHub Pages compatibility. Do not introduce a server requirement for core
playback or weaken the `deployment/pages`-only deployment guards.

Read `TODO\00_INDEX.todo`, `TODO\08_DEVELOPMENT_LEDGER.todo`, and the relevant
finite workstream before implementation. Workstreams use all eight fields:
Status, Milestone, Dependencies, Purpose, Tasks, Acceptance criteria, Completion
evidence, and Completion log. Keep observed evidence, environmental
qualification, deployment, and user acceptance distinct.

Use existing TypeScript, Three.js, Vite, catalogue, audio preparation, and asset
generation patterns. Run the smallest relevant checks and `npm run build` for
behavior or production-asset changes. Keep generated asset changes directly tied
to their source music/artwork changes. Update affected documentation, numbered
workstream, and the development ledger with actual evidence.

The worktree can contain large unrelated music/artwork authoring changes. Never
use broad restore, reset, clean, staging, or formatting operations. Do not commit,
push, deploy, dispatch/activate workflows, release, schedule, or change
permissions without explicit authority.

## Developer-only GitHub tracking

Read `docs\github-tracking-adoption.md` and `scripts\todo-sync.json` before
synchronizing. Local numbered finite workstreams own managed issue descriptions,
lifecycle, and Project Status. One configured workstream maps to one issue and
one issue-containing Project item. `00_INDEX.todo` and
`08_DEVELOPMENT_LEDGER.todo` are excluded.

Review public-safe content, run preview, then explicitly apply only when
authorized. Use the shared credential runner and never inspect, copy, print, or
package its credential file. No scheduler, webhook, or Actions synchronization
exists. Preserve comments, labels, unmanaged body text, unrelated Project fields,
stable IDs, and `TODO\github-sync-state.json`. Human conflicts block the affected
item; missing local/configured entries never imply remote deletion.

Future authorized commits must use repository-local `user.name=Zanark` and
`user.email=32354314+Zanark@users.noreply.github.com`; never change global
identity. Verify both effective identities immediately before committing.
Attribution configuration is not commit authority.
