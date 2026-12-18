# GitHub tracking adoption

## Initial inventory and authorized boundary - 2026-11-06

The canonical public repository is **Zanark/SubwooferLullabies**, node
`R_kgDOUpmPqg`. The authorized account is Zanark with repository admin access.
The complete initial issue inventory contained zero issues. Existing owner
Projects were BowserBOY and WindowPane, each linked to another repository, so
neither was reused.

The worktree already contained extensive unrelated music/artwork and authoring
changes. This migration uses exact-file writes only. It does not authorize or
perform product changes, commits, pushes, Pages deployments, workflow
activation/dispatch, releases, schedules, history rewriting, or remote secrets.
Historical workstreams are reconstructed from verified commits/documentation;
their issue creation/closure timestamps remain the actual synchronization dates.

## Destination and files

Project: **https://github.com/users/Zanark/projects/3**. GitHub's private default
visibility is retained. The Project is linked to only
`Zanark/SubwooferLullabies`. Default fields and the existing `Todo` and `Done`
options were preserved. The existing in-progress option identity was retained
with canonical spelling `In progress`; Backlog, Ready, and In review were added.

- Tool: `C:\devdesk\homedesk\SubwooferLullabies\scripts\todo_sync.py`
- Configuration: `C:\devdesk\homedesk\SubwooferLullabies\scripts\todo-sync.json`
- Durable mappings: `C:\devdesk\homedesk\SubwooferLullabies\TODO\github-sync-state.json`
- Contributor contract: `C:\devdesk\homedesk\SubwooferLullabies\AGENTS.md`
- This receipt: `C:\devdesk\homedesk\SubwooferLullabies\docs\github-tracking-adoption.md`

Included finite workstreams use permanent IDs `sl-01` through `sl-07`.
`TODO\00_INDEX.todo` and `TODO\08_DEVELOPMENT_LEDGER.todo` are excluded because
they are navigation and perpetual history rather than finite work.

## Commands

Run from `C:\devdesk\homedesk\SubwooferLullabies`. Python's standard library and
`gh` are the only synchronization dependencies.

```powershell
# Read-only inventory and proposed operations.
python "C:\devdesk\homedesk\skill-library\skills\development-documentation-manual\scripts\with_github_token.py" -- python "C:\devdesk\homedesk\SubwooferLullabies\scripts\todo_sync.py"

# Explicit authorized writes plus issue/item/status/backlink read-back.
python "C:\devdesk\homedesk\skill-library\skills\development-documentation-manual\scripts\with_github_token.py" -- python "C:\devdesk\homedesk\SubwooferLullabies\scripts\todo_sync.py" --apply

# Bounded pilot.
python "C:\devdesk\homedesk\skill-library\skills\development-documentation-manual\scripts\with_github_token.py" -- python "C:\devdesk\homedesk\SubwooferLullabies\scripts\todo_sync.py" --apply --only sl-01

# Offline behavior and recovery tests with dummy fixtures.
python -m unittest discover -s "C:\devdesk\homedesk\SubwooferLullabies\scripts\tests" -p test_todo_sync.py -v
```

## Synchronization contract

Preview is the default; `--apply` is required for writes. Stable issue markers are
`<!-- subwooferlullabies:sl-NN:begin -->` and matching end markers. Local TODOs own
the managed title/body section, issue lifecycle, and Project Status. Comments,
labels, body prefix/suffix, and unrelated Project fields are preserved.

| Exact local Status | Issue lifecycle | Project Status |
|---|---|---|
| NOT_STARTED or DEFERRED | Open | Backlog |
| READY | Open | Ready |
| IN_PROGRESS | Open | In progress |
| IN_REVIEW | Open | In review |
| DONE | Closed / completed | Done |
| CANCELLED or SUPERSEDED | Closed / not planned | Backlog |
| BLOCKED | Open | Explicit `Blocked-stage` |

`BLOCKED` also requires a nonempty `Blocker`. Unknown/composite statuses stop.
Managed remote edits, lifecycle changes, board moves, marker loss, duplicate
identities, removed/archived items, and uncertain mutations block rather than
silently overwrite or create replacements. Atomic local state records pending
intent, enabling read-back recovery. Missing configuration or local files never
delete remote content.

The tool reads only configured TODO files. It projects repository paths instead
of personal checkout roots and rejects token-shaped or personal absolute-path
content, but those checks do not replace semantic public-safety review.
Backlinks and mappings remain local until a separately authorized commit/push.

## Verification receipt

### Offline verification

The repository-local suite passed all 22 cases. It covers preview/apply
separation, stable issue and Project-item identities, managed-body preservation,
conflict blocking, duplicate detection, pagination, lifecycle transitions,
partial-operation recovery, uncertain-mutation read-back, atomic local writes,
exclusive locking, credential redaction and public issue projection.

### Complete preview

The retained credential-free preview began from zero repository issues and zero
Project items. It proposed six historical issues as closed/completed with Done
status and the tracking-adoption issue as open with In progress status. It
reported zero blockers. The receipt is:

`C:\Users\mishrad\.copilot\session-state\3bd1eee1-6bd2-4cb0-9744-04fcd8d3bd40\files\subwooferlullabies-todo-sync-preview.txt`

### Bounded pilot and idempotence

Applying only `sl-01` created issue 1 and exactly one issue-containing Project
item. Read-back confirmed the issue was closed with reason `COMPLETED`, Project
Status was `Done`, the managed body matched the local workstream, and the local
backlink/mapping used the same stable identities. An explicit second pilot run
performed no mutation; issue `updatedAt` remained
`2026-11-06T12:45:06Z`.

### Historical backfill

The full apply reused pilot issue 1 and created issues 2 through 7 plus six
additional Project items. Independent GraphQL read-back then confirmed:

- seven repository issues with exact managed workstream markers and bodies;
- seven unique, unarchived, issue-containing Project items;
- issues 1-6 closed with reason `COMPLETED` and Project Status `Done`;
- issue 7 open with Project Status `In progress` while adoption documentation
  and continuity were being finalized;
- seven persistent local stable-ID, issue, item and backlink mappings;
- no duplicate or pending mapping operations.

After these checks, workstream `sl-07` was marked `DONE`. Its bounded apply
reused issue 7 and its existing Project item, updated the managed body, closed
the issue with reason `COMPLETED`, and set Project Status to `Done`.

The immediate complete explicit rerun selected all seven workstreams and
reported:

```text
blocked=0
created=0
reused=7
verified=7
no_op=7
closed=7
open=0
```

Final independent GraphQL reconciliation confirmed seven issues, all
closed/completed; seven unique unarchived issue-containing Project items, all
Done; exact markers `sl-01` through `sl-07`; and zero archived items. Local
verification confirmed seven exact stable IDs/backlinks, seven mapping entries,
and zero pending operations.

A nonzero exit or `BLOCKED` still means a future synchronization is incomplete
even if an earlier mutation succeeded.

### Publication boundary

The migration created tracking metadata only. It did not commit, push, deploy,
dispatch or activate a workflow, release, schedule, modify product behavior,
persist a remote secret, rewrite history, or change global Git identity. The
existing Pages workflow remains restricted to `deployment/pages`.
