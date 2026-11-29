# agent-skills

[![version](https://raw.githubusercontent.com/rjstone/agent-skills/badges/version.svg)](https://github.com/rjstone/agent-skills/tags)
[![skills](https://raw.githubusercontent.com/rjstone/agent-skills/badges/skills.svg)](https://github.com/rjstone/agent-skills/tree/main/skills)
[![skills.sh](https://skills.sh/b/rjstone/agent-skills)](https://skills.sh/rjstone/agent-skills)
[![check](https://raw.githubusercontent.com/rjstone/agent-skills/badges/check.svg)](https://github.com/rjstone/agent-skills/actions/workflows/ci.yml)
![tests](https://raw.githubusercontent.com/rjstone/agent-skills/badges/tests.svg)
[![SkillSpector](https://raw.githubusercontent.com/rjstone/agent-skills/badges/skillspector.svg)](https://github.com/rjstone/agent-skills/actions/workflows/skillspector.yml)
![license](https://raw.githubusercontent.com/rjstone/agent-skills/badges/license.svg)

Agent skills for coding agents (Claude Code, opencode, Codex, Cursor and others).

Every attempt has been made at keeping these skills well-behaved, including scanning
them with `skillspector`, but they are provided under fhe MIT license with
NO WARRANTY so inspect them carefully before using.

## Skills

- **capturing-tk-screenshots-headless** - run a Tkinter or other Tk GUI on a headless Linux machine or CI and take reliable screenshots of it.
- **concept-parable** - explain a concept as a short fable whose plot carries the concept's real mechanics, followed by a mapping back to it.
- **decisions** - use a cheap decision model (TypeSafe Jev, Perplexity Decider and others) to screen, classify or score many items before an agent reads them: provider setup, a privacy check before any data is sent, calibration on labeled examples, and a stdlib client script.
- **pygameturbo** - help with and teach Pygame Turbo (the Pygame Zero fork) games, from its docs vendored in the skill (LGPL-3.0, see the skill's `references/README.md`).
- **provider-onboarding** - find how to call an LLM provider or model and get ready-to-paste config for it.
- **sandboxing** - run a nested agent CLI or test harness in a bubblewrap sandbox (Linux) that hides your environment variables, processes and files, with a leak self-test (not for hostile code).
- **skillspector-install** - install NVIDIA SkillSpector and its `skill-inspector` skill from one pinned release, to scan agent skills for security problems.
- **thonny-plugin** - write, install and debug Thonny IDE plugins: discovery, the plugin folder that actually loads, the UI-thread rule, a test ladder and a verified Thonny 5.0.1 API reference.
- **timestamp** - toggle time stamps with deltas at the start and/or end of each agent turn.

**opencode-api**, **opencode-build**, **opencode-cli** and **opencode-console** (opencode v2
plugins, CLI, server API and Console) moved to their own plugin:
[rjstone/opencode-dev-plugin](https://github.com/rjstone/opencode-dev-plugin).

**docshelf** and **docshelf-build** (offline DevDocs and Dash/Zeal documentation, and docvol builds
from Sphinx, Doxygen and llms.txt sites) moved to their own plugin:
[rjstone/docshelf-plugin](https://github.com/rjstone/docshelf-plugin).

## Install

With the [skills CLI](https://github.com/vercel-labs/skills) (Node 22.20+), from your project's root:

```bash
# Pick skills and coding agents interactively
npx skills add rjstone/agent-skills

# Only some skills (asks which agents to install for)
npx skills add rjstone/agent-skills --skill decisions sandboxing

# Only some skills, for more than one coding agent
npx skills add rjstone/agent-skills --skill decisions sandboxing -a opencode claude-code

# Into ./.agents/skills only (the shared folder that opencode, Codex, Cursor
# and many others read); there is no free-form path option, the agent picks
# the folder (claude-code -> ./.claude/skills)
npx skills add rjstone/agent-skills --skill sandboxing -a universal

# List the skills without installing
npx skills add rjstone/agent-skills --list
```

- Installs go into the project at ghe current directory; add `-g` to install for your user account instead.
- With more than one agent, the CLI keeps one copy in `./.agents/skills` and
  symlinks the others to it. Add `--copy` for real copies instead, for example
  on Windows without Developer Mode.
- Update installed skills with `npx skills update`; `npx skills check` lists updates.

## License

MIT
