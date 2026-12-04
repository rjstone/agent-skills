# agent-skills

One skill pack shared by several projects and agent harnesses (Claude Code,
opencode, Codex, Cursor and others).

## Instruction files

Everything that is not specific to one harness lives here in `AGENTS.md`:
layout, commands, workflow, conventions. `CLAUDE.md` holds only Claude Code
notes and imports this file with `@AGENTS.md`. Agents other than Claude treat
`CLAUDE.md` as read-only and put their notes here or in their own vendor file.
Keep this paragraph (and its twin in `CLAUDE.md`) when editing either file.

## Public repo: what may be committed (the user, 2026-11-08)

This repository is public. Anything sensitive, too specific to one person or
machine, or half-baked stays out. A new skill (or a change to one) is
committed only when it meets all of these:

1. **Generally useful** to many people, not just one project or one person.
2. **No machine or account details:** no user or account names, hostnames,
   personal email addresses, home-directory paths, private repo names or
   internal URLs. Use placeholders (`<user>`, `~`, `$HOME`, `%USERPROFILE%`,
   `user@example.com`) and paths relative to the skill.
3. **No secrets:** no passwords, tokens, API keys, private keys or
   credentials of any kind, not even expired or "test" ones.
4. **Reasonable quality** by the Agent Skills standard
   (https://agentskills.io/specification) and the obra/superpowers
   `writing-skills` checklist: a "Use when..." trigger description, tested
   against agents with and without the skill, concise, no narrative.
5. **Original to this repo:** skills that started elsewhere (third-party
   packs, even with local edits) stay out. Point to their upstream instead,
   and send improvements there as a PR. Check a skill's frontmatter
   (`metadata.author`, `license`) and footer for its origin before adding it
   (the user, 2026-11-08).

Before committing: run the tests (`tests/test_public_safety.py` catches the
mechanical cases of 2 and 3) **and** read the whole diff for anything the
patterns can't see. When in doubt, leave it out; keep personal or
project-specific skills in that project's own repo.

## Paths: no machine or account details

Everything committed must work for any account on any machine.

- Never write a user name, account name or machine name into the repo.
- Never write an absolute path that starts with a drive letter (`C:`, `D:`,
  ...) or with `/`. Start absolute paths from a standard location variable
  instead:
  - Windows prose: `%USERPROFILE%`, `%APPDATA%`, `%LOCALAPPDATA%`,
    `%ProgramFiles%`
  - PowerShell: `$env:USERPROFILE`, `$env:APPDATA`, `$env:LOCALAPPDATA`,
    `$env:ProgramFiles`, in double quotes (single quotes don't expand)
  - Linux/macOS: `~/`, `$HOME`; in CI, `$RUNNER_TEMP`
- Inside a skill, use paths relative to the skill's folder (`scripts/x.py`,
  `references/y.md`): the skill is installed in different places by
  different harnesses.
- Exceptions:
  - system locations that have no variable (`/Applications/...` on macOS)
  - verbatim upstream copies (`skills/*/references/`), which keep their own
    example paths
  - made-up fixture paths in `tests/`
- `tests/test_public_safety.py` fails on drive-letter paths and on home paths
  with a real-looking account name; other `/` paths need the diff review.

## Layout

Follows the layout of `obra/superpowers` (a popular pack that supports several
vendors' plugin formats):

- `skills/<name>/SKILL.md` - one folder per skill; `<name>` is lowercase with
  hyphens and equals the frontmatter `name`. Optional `references/` (Markdown
  the skill links to), `scripts/` (tools the skill runs; invoke them through
  their interpreter, e.g. `python scripts/x.py`).
- `tests/` - stdlib `python3` `unittest` tests. `test_skills.py` checks every
  skill (the frontmatter standard below, name = folder, single-line
  `description` starting "Use when", every `references/*.md` linked from
  `SKILL.md`, no nested `SKILL.md`); `test_public_safety.py` scans every tracked file for secrets,
  personal emails, account home paths and drive-letter paths; per-skill
  tests are `test_<skill-with-underscores>.py` and must start with
  `if not selected("<skill>"): raise unittest.SkipTest(...)` (from
  `tests/_select.py`; a test enforces it).
- `scripts/ci_changed_skills.py` - CI's selector: maps the files changed
  since the base commit to the skills to test (`skills/<name>/` or
  `tests/test_<name>.py` -> that skill; shared tests, `scripts/`, `.github/`
  -> all; notes -> none) and, with `--check-versions`, fails when an existing
  skill changed without a higher `metadata.version`.
- `scripts/claude_skill.sh` - packages skills as Claude `.skill` files (zip
  with the skill folder at the top level; leaves out `evals/`, caches).
  `scripts/claude_skill.sh [-o OUTDIR] [-l] [SKILL...]`: no names = every skill
  in `../skills` (found from the script's location, not the cwd), else only
  the named ones; output defaults to the cwd; `-l` lists skills. Checks each
  `SKILL.md` frontmatter (`name` = folder, `description` present) and needs
  `zip`. `*.skill` is git-ignored: never commit packages (the user, 2026-11-18).
- `.github/workflows/ci.yml` - runs on pushes to `main` and `skill/**`, and on
  PRs (opened, synchronize, reopened). Always runs the safety scan; runs the
  unit tests and the skills CLI check (`npx skills add . --list`) only for
  the selected skills (`SKILLS=<list>`; unset locally = all). No network in
  the tests.
- README badges (the user, 2026-11-28): generated in CI and served from the orphan branch
  `badges` (`https://raw.githubusercontent.com/rjstone/agent-skills/badges/<name>.svg`), in the
  order version (once there is a release), skills, check, tests, SkillSpector, license. A badge service is used only for
  a figure that only the service has (the skills.sh install count). `scripts/badge_spec.py`
  prints the lines (version = the newest `vX.Y.Z` tag, and no version badge until there is one:
  the README has no version badge yet, the user, 2026-11-28; skills
  = the count of `skills/*/SKILL.md`; tests = summed from the unittest log) and `ci.yml`'s
  `badges` job hands them to `rjstone/plugin-ci`'s reusable `badges.yml` (called at `@main`,
  the same owner; it renders with a locked badge-maker under a read-only token and pushes from a
  job that runs only git). `skillspector.yml` publishes its own badge the same way; both pass
  `keep-others: true` so neither removes the other's files. Only runs on `main` that are not
  pull requests publish. A push to `main` runs every skill's tests, so the tests badge shows
  the whole suite.
- `.github/workflows/bandit.yml` - Bandit security scan, uploaded as SARIF to
  the Security tab: the code with all checks, `tests/` without B105/B603
  (false positives there; the user, 2026-11-18). The header has the same
  commands for a local run. Changing a code-scanning upload `category`
  (renaming or splitting it) leaves the old configuration on GitHub, and
  every PR's check then goes neutral ("1 configuration not found"): after
  the first run under the new names, delete the old one under Security and
  quality, Code scanning, Tool status, the configuration's menu, Delete
  configuration (done for Bandit's first single upload, the user,
  2026-11-18). `codeql.yml` - CodeQL advanced setup (actions,
  python); it only uploads when CodeQL *default* setup is off in the repo's
  Code security settings.
- `.github/workflows/skillspector.yml` - NVIDIA SkillSpector scan of every
  skill (pushes to `main`, PRs to `main`, weekly), SARIF to the Security tab
  (category `skillspector`). `scripts/skillspector_ci.py` (stdlib) scans
  each skill statically (`--no-llm`) from a copy without `__pycache__`/
  `*.pyc` (the scanner flags compiled files), merges the reports into one
  run with `skills/<name>/` paths, and fails on any HIGH/CRITICAL finding
  not in a baseline, a failed scan, or a baseline naming no skill (the
  user, 2026-11-22). Locally: install the scanner with
  `python3 skills/skillspector-install/scripts/install.py --skip-skill`
  (that skill's pin is CI's pin), then
  `python3 scripts/skillspector_ci.py [--skills a,b]`. Baselines live in
  `.skillspector/<skill>.yaml`, outside the skills, so accepting a finding
  needs no version bump and nothing extra ships to users (the user,
  2026-11-22). Upstream refuses `--baseline` on recursive scans, hence one
  scan per skill. Baseline rules: glob rules only (`id`, `path` relative to
  the skill folder, optional `message` glob on the finding text), each with
  a `reason`, added only after reading the finding in context, and
  reviewed by the user in the PR like any other change; no fingerprints
  (they break on every edit). Coverage gaps can't be suppressed as such:
  they appear as AE1 findings, accepted one file at a time
  (`message: "*<file> (partial)*"`), so a new gap still fails.
- `.github/pull_request_template.md` - every PR fills it in: Kind and
  What changed always; Skill and version, Public-repo checklist and
  Testing for skills; Docs touched if it applies; Follow-ups optional
  (the user, 2026-11-17).
- `skills/index.json` - generated opencode HTTP skill catalog (every skill's
  `name`, `metadata.version` and file list). Never hand-edit it:
  `python3 scripts/build_skills_index.py` writes it, `--check` reports a
  missing or stale file. On pushes to `main`, the CI job `skills-index`
  regenerates and commits it when `skills/` changed, it is missing, or it is
  stale (the user, 2026-11-08). opencode re-downloads a skill only when its
  version changes, which "Updating a skill" already requires.
- `docs/plans/` - finished plans (`YYYY-MM-<topic>.md`) for work done
  without the superpowers skills.
- `docs/superpowers/` - specs, plans and other files of work done with the
  superpowers skills (`specs/YYYY-MM-DD-<topic>-design.md`,
  `plans/YYYY-MM-DD-<topic>.md`, ...), at the paths those skills expect.
- `TODO.md` - open work. `BUGS.md` - upstream bugs (create when needed).

Run the tests from the repo root: `python3 -m unittest discover -s tests -v`.

## Skill frontmatter (the user, 2026-11-08)

Format: the Agent Skills specification,
https://agentskills.io/specification.md (index of all its pages:
https://agentskills.io/llms.txt). Every `SKILL.md` in this repo starts with
these fields, in this order:

```yaml
---
name: <skill-name>
description: <triggering conditions only, starting "Use when">
compatibility: <only if the skill needs an atypical environment>
license: MIT
metadata:
  author: Robert Stone
  source: https://github.com/rjstone/agent-skills
  version: "0.1.0"
  credits: "Project A, Project B"   # optional
---
```

- Required here: `name`, `description`, `license`, and `metadata` with
  `author`, `source` and `version`. Add co-authors to `author`, separated
  by commas.
- `version` is a quoted `"X.Y.Z"` string (metadata values are strings).
  New skills start at `"0.1.0"`.
- `compatibility` (1-500 characters) only when it's worthwhile: system
  packages or tools that usually aren't installed (Xvfb, ImageMagick,
  tkinter), network access a script needs, or one intended product. Leave
  it out for things nearly everyone has (Python, git, a shell).
- Optional `metadata.credits`: a short comma-separated list of credited
  projects, names only. Links and roles go in the body's `## Credits`
  (the user, 2026-11-16).
- License and attribution live only in the frontmatter: no license or
  "maintained by" prose in the body. One exception: an optional `## Credits`
  section, last in the file, of one or two plain sentences crediting an
  inspiration or prior idea, or one short line per credited project with its
  link (the user, 2026-11-16); credits, not authorship or license (the user,
  2026-11-08).

## Skills

- `opencode-api`, `opencode-build`, `opencode-cli`, `opencode-console` -
  moved, with their history, to https://github.com/rjstone/opencode-dev-plugin,
  their own plugin repo (the user, 2026-11-28).
- `timestamp` - `/timestamp [start|end|both|on|off]` prints a tool-read
  time with a delta at the start and/or end of each turn.
- `concept-parable` - explains a concept as a fable whose governing
  condition drives the plot, with a late reveal and a mapping.
- `capturing-tk-screenshots-headless` - run a Tk GUI on Xvfb and capture it
  with ImageMagick; `scripts/grab_stable.py` waits until drawing settles.
  App-specific notes (e.g. Thonny config) stay in that app's projects
  (the user, 2026-11-08).
- `pygameturbo` - Pygame Turbo (pgturbo) help and beginner teaching. Its
  `references/` are verbatim copies of the upstream docs sources
  (`doc/*.rst` in Mambouna/pgturbo, LGPL-3.0, license in
  `references/COPYING`, notice in `references/README.md`), pinned to the
  commit in `references/manifest.json` by `scripts/refresh_references.py`
  (stdlib; `--ref <branch|tag|sha>`, `--check`). Never hand-edit them; the
  skill's own text is MIT (the user, 2026-11-10).
- `thonny-plugin` - Thonny IDE plugin authoring: `thonnycontrib`
  discovery, the per-OS plugin folder (from Thonny 5.0.1's
  `thonny/__init__.py` and `misc_utils.py`), UI-thread rule, test ladder,
  and `references/api-5.0.1.md` (every name checked against the 5.0.1
  package). Re-verify against the installed Thonny when it changes
  (the user, 2026-11-10).
- `provider-onboarding` - provider card plus opencode / fast-agent / curl
  snippets for an LLM provider or model; `scripts/lookup.py` reads
  models.dev data merged with `references/providers-overrides.json` (entries
  carry a `verified` date and `source`; re-verify before trusting old ones).
  `--litellm` is the main detailed-pricing source (LiteLLM's price table:
  sources, deprecation dates; the user, 2026-11-18); `--portkey` adds a
  second pricing opinion from `Portkey-AI/models` (cents per token
  upstream): `configs.portkey.ai` first, GitHub raw files as the fallback
  (the user, 2026-11-18). `--type` / `--input-modality` / `--output-modality`
  browse models by models.dev category (decision, image, speech, ...; the
  user, 2026-11-18). `--extra-list` is a last-resort, unverified
  community list (`foisalislambd/all-llm-provider-list`, no license: read at
  run time, never copied), minus its cookie/OAuth/no-auth entries
  (the user, 2026-11-18).
- `docshelf`, `docshelf-build` - moved, with their history, to
  https://github.com/rjstone/docshelf-plugin, their own plugin repo
  (the user, 2026-11-28).
- `sandboxing` - run a nested agent CLI or test harness in a bubblewrap
  sandbox (Linux) that hides the caller's environment, processes and files:
  `scripts/sandbox.py` (`env -i` + bwrap `--clearenv`, `/work` as `HOME`,
  `--ro`/`--rw` binds, placeholder keys via `--setenv`, setpriv to the
  `sandboxer` host user when started as root) and `scripts/leak_test.py`
  (plants a marker, probes for it inside, PASS/FAIL). Stdlib only. Not a
  boundary against hostile code; `references/limits.md` names stronger
  tools (the user, 2026-11-18). Bind sources must be readable by the
  sandbox user (a root-only scratch folder is not).
- `fast-agent` - drive chat models with fast-agent (`fast-agent-mcp`): config with `${VAR}` keys, function tools,
  agent cards, providers (`generic` for any OpenAI-compatible endpoint), quirks, and `references/docs-map.md`
  (every fast-agent.ai page, from its sitemap). `scripts/bwrap_env.py` is a bubblewrap execution environment for
  the agent's shell and file tools (empty env + `--as-pid-1`, file-tool paths as argv, escaping symlinks removed,
  default limits incl. 100 MB per file); `scripts/test_bwrap_env.py` is its 30 escape tests (run with uv and
  fast-agent; `tests/test_fast_agent.py` runs them only with `FAST_AGENT_BWRAP_TESTS=1`). Reasoning models:
  a model overlay with `profile:` (fast-agent >= 0.10.64) echoes `reasoning_content` and sends
  `reasoning_effort`; `scripts/extra_models.py` + `scripts/fa.py` are the fallback for older versions. Tested
  against fast-agent-mcp 0.10.78; baselines without the skill (Opus, Haiku, DeepSeek V4.1 Flash) all built bwrap
  sandboxes that missed the `/proc` and symlink escapes, which is the skill's main value (2026-12-04).
- `skillspector-install` - installs NVIDIA SkillSpector (the `skillspector`
  scanner, via `uv tool install`) and its upstream `skill-inspector` skill
  (via a pinned `npx skills@X add`) from one pinned tag, with
  `scripts/install.py` (stdlib; installs uv from its GitHub release if
  missing, `--install-mcp` adds the `[mcp]` extra and `claude mcp add`).
  Only the installer is ours: usage lives in `skill-inspector` upstream,
  which deliberately doesn't install anything, so `SKILL.md` points there.
  Remove this skill if upstream adds its own installer (the user,
  2026-11-22). Bump `DEFAULT_REF`, `SKILLS_CLI` and `UV_VERSION` together
  with `metadata.version`, after a real install and a
  `skillspector scan skills/skillspector-install --no-llm` (0.1.1: CAUTION,
  only subprocess calls and no `allowed-tools`, which is left out so the
  installer's commands still need approval).
- `decisions` - lets an agent use a decision model (System One wire
  format: TypeSafe Jev, Perplexity Decider, Liquid d1 and others) as a cheap
  pre-filter or decision step, for novice and expert users alike.
  `scripts/decide.py` (stdlib, CLI and importable): built-in providers are
  only hosts verified with a live call (opencode, typesafe, openrouter,
  perplexity, and liquid since 0.2.0; ASI Cloud was removed as small and
  experimental; both the user, 2026-11-23); others go in a setup file's `providers` block and are
  marked unverified. A JSON setup file in the user's project holds questions,
  `reference` text (sent with every item), model, same-family fallbacks,
  cutoffs, calibration and privacy confirmations. Rules decided by the user
  (2026-11-23): look for an existing project first (environment memory,
  notes, `*.decisions.json`); new-use-case steps live in
  `references/new-setup.md` (progressive disclosure); settle a lasting
  project folder before the first file write (temporary storage only if the
  user agrees to download the files); in a git folder, ask which files to
  commit every time; say what, where, why (and how) for every file write,
  send and command; calibration is offered every time, never forced;
  declining or a weak calibration needs the user's explicit yes to the
  drawbacks and keeps cautious mode; cutoffs belong to one model family;
  three privacy confirmations before any provider gets real data (data OK
  to send; the user read the provider's current policy at its source, an
  agent summary only with a "may be wrong, the written policy is binding"
  warning; whoever is liable and principally responsible under applicable
  laws agrees), recorded per provider and endpoint, enforced by the script,
  re-checked after 90 days; free or cheap models are
  assumed to retain and train; text only in v1; field extraction is only
  mentioned; other wire formats get sample adapters
  (`scripts/adapters/`), not core code; advanced patterns mostly link to
  TypeSafe's Patterns and Cookbooks docs. Scenario tests in `evals/`
  (baseline and with-skill results; left out of `.skill` packages). Spec and
  plan under `docs/superpowers/`. Write f-strings without `${` in its scripts:
  SkillSpector's parser reads that as shell brace syntax and reports a
  HIGH coverage gap (2026-11-23).

- **Wording beats scanner patterns** (the user, 2026-11-23): word skill
  instructions the way models are most likely to follow them, even when a
  SkillSpector regex flags the phrase (for example EA2 on "never ... without
  asking", which is the opposite of autonomous action). Dismiss such alerts
  as false positives instead of weakening the instruction. Rewording is fine
  only when it says the same thing just as strongly.
- **No `allowed-tools` in skill frontmatter** (the user, 2026-11-23): tool
  names differ between harnesses, so a list written for one would be wrong
  for the others. SkillSpector's LP3 finding ("declares no tool scope") is
  expected for every skill with scripts; dismiss it in the Security tab
  rather than adding the field.

## Testing skills with small models

- Run each model as `opencode run --standalone --archived --auto --format json`
  in the `sandboxing` skill's sandbox, with a copy of the skill in
  `/work/.claude/skills/<name>/` (opencode v2 finds it there) and placeholder
  keys. Grade from the tool calls in the JSON events, not from the model's own
  list of files it opened, which is often wrong (2026-11-21).
- The `--work` folder must be readable by the sandbox user (not a root-only
  scratchpad), and an `opencode` installed outside the system paths (for
  example under `/opt/node22`) needs `--ro <that folder>` plus
  `--setenv PATH=<its bin>:/usr/local/bin:/usr/bin:/bin` (2026-11-23).
- A provider that isn't built in goes in `/work/.config/opencode/opencode.json`
  under `providers`: `{"name", "package": "aisdk:@ai-sdk/openai-compatible",
  "env": ["<KEY_VAR>"], "settings": {"baseURL"}, "models": {"<id>": {}}}`
  (schema: https://opencode.ai/config.json).
- OpenRouter `:free` models hit HTTP 429 under parallel runs; use a paid route
  for the same model (e.g. Nous) before counting a failure (2026-11-21).
- Bandit's code-scanning check flags findings in new files as new alerts even
  when a copy elsewhere already has them (e.g. `hashlib.md5`, `urlopen`):
  fix them in the new file rather than relying on the old copy (2026-11-21).

## Decisions (the user, 2026-11-08)

- **Formats:** ship for skills.sh (`npx skills add rjstone/agent-skills`) first.
  It discovers `skills/<name>/SKILL.md` directly, so no manifest is needed.
  Other formats are in `TODO.md`.
- **One pack**, not a marketplace of separate plugins.
- **No symlinks** (Windows needs admin or Developer Mode for them). Keep one
  real `skills/` tree; a format that needs files elsewhere points its manifest
  at `skills/`, or a script generates the copy. Never link.
- **Tests:** stdlib `python3` `unittest` plus GitHub Actions.
- **Git:** repo-level changes (notes, tests, CI, tooling) go straight to
  `main`; use a branch only for large ones. Skills follow "Adding a skill" and
  "Updating a skill" below.
- **Experiments** on a skill go on `exps/<skill-name>/<topic>`, branched from
  the skill's branch (not `skill/<name>/...`: git can't nest a branch under
  an existing branch name). CI doesn't run on `exps/**`; run the tests
  locally (the user, 2026-11-15).
- **Versioning:** no releases yet; skills.sh installs from the default branch.
  Add versioning with the first plugin format that has a version field.

## Adding a skill (the user, 2026-11-08)

1. Branch `main` to `skill/<skill-name>`.
2. Commit all of the skill's files on that branch, in the locations and
   format this file requires (`skills/<name>/`, its `tests/test_<name>.py` if
   any, the frontmatter standard, the public-repo criteria).
3. Run the tests on the skill (CI also runs on every push to `skill/**`).
4. Ask for review and wait for it.
5. When approved, **squash-merge** `skill/<skill-name>` into `main`: the
   initial add of a skill is the only squash.
6. Delete the merged branch, or ask the user to.

## Updating a skill (the user, 2026-11-08)

1. Branch to `update/<skill-name>`.
2. Always bump `metadata.version` (CI fails a change to an existing skill
   without a higher version). Which part depends on whether the skill has
   scripts (the user, 2026-11-17):
   - **Major:** no hard criteria. Bump for major changes, for changes that
     may break what users expect, or to mark the skill as stable.
   - **Minor:** a skill without scripts: files added (references, a
     refactor into more files) or significant procedural changes. A skill
     with scripts: new features, even when no files are added.
   - **Patch:** a skill without scripts: small procedural changes and fixes.
     A skill with scripts: script fixes that add no feature.
   - **Script versions:** a version a script reports (`VERSION = "x.y.z"`,
     e.g. in `--version`) is written in one place and tests read it from
     there, never as a literal. It may lag `metadata.version` (a change to
     Markdown only bumps SKILL.md) but never pass it: after a script change
     the highest script version equals `metadata.version`, so bump SKILL.md
     to match. `tests/test_skills.py` checks this (the user, 2026-11-17).
3. Commit the changes to the branch.
4. Open a PR for the branch (CI runs on the PR and on each push to it).
5. When done, merge with a **merge commit** (no squash, no fast-forward) and
   delete the branch.

## Formats (status)

- skills.sh (`npx skills`) - **supported** (https://github.com/vercel-labs/skills,
  discovery rules in its `docs/creating-skills.md`).
  `skills.sh.json` at the repo root (hand-written, the user, 2026-11-28) groups the skills on
  the repo's skills.sh page; add a new skill to a group there. skills.sh re-reads the file when
  someone installs from the repo with the `skills` CLI with telemetry on
  (`npx skills add rjstone/agent-skills`), so a change shows only after such an install.
- opencode HTTP skill catalog - **supported**: add
  `https://raw.githubusercontent.com/rjstone/agent-skills/main/skills/` to
  `skills` in `opencode.json(c)`; opencode reads `skills/index.json` there.
  Not `https://github.com/...` (a web page; opencode gets 403 for
  `index.json`). Explicit `skills` entries take precedence over local copies.
- Claude Code plugin (`.claude-plugin/plugin.json` / `marketplace.json`) - TODO.
- Claude desktop/web plugins - TODO.
- opencode v1/v2 plugins - TODO.

## Standing policies

- **Dependencies:** prefer the language's standard library and no install
  step, so any harness, container or fresh machine runs the code as is. Add a
  dependency only when it clearly earns its keep, and note why here.
- **Secrets:** never print, `cat` or otherwise read a key file, token or
  passphrase into context, and never put one in a commit, log or message;
  check existence with `ls -l` or `wc -c` only. If one reaches the context,
  say so at once and tell the user to rotate it. Commit secrets only
  encrypted (e.g. GnuPG symmetric `<name>.pgp` plus a small encrypt/decrypt
  script); decrypted copies are git-ignored and mode 600.
- **Pushes:** if a push is rejected with "fetch first", rebase your unpushed
  commits onto the remote (`git pull --rebase`) and push again. Never
  force-push over someone else's commits.
- **Notes:** when a session finds a new fact, quirk or workaround, write it
  here (or in `CLAUDE.md` if Claude-only) before the session ends. Mark the
  user's decisions with who and when, e.g. "(the user, 2026-11-08)".
- **Subagents:** when launching a subagent, say in chat which model and
  reasoning effort it runs with ("default" when no effort is set)
  (the user, 2026-11-17).
- **Plans:** finished plans go in `docs/plans/YYYY-MM-<topic>.md`.
  "Archiving the plan" means: once the work is done, copy the working plan
  there, remove the original, commit and push. Work done with the
  superpowers skills keeps its specs and plans under `docs/superpowers/`
  (`specs/`, `plans/` and the other subfolders those skills use) and is not
  moved to `docs/plans/`: either location is correct, depending on whether
  the superpowers skills were used (the user, 2026-11-16).
