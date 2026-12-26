# daviiiL's OpenCode config managed by OpenCode agents

Global OpenCode config. Agent-facing. Humans: clone, open OpenCode, run
`/bootstrap`.

- Repo: `github.com/daviiiL/opencode`, branch `main`.
- Path: `~/.config/opencode` (or `$XDG_CONFIG_HOME/opencode`).
- Read this file only for setup, verification, or config changes.
  `commands/bootstrap.md` points here.

## Rules

- No commit or push without user confirmation.
- No literal secrets. Use `{env:VAR}` or `{file:~/.secrets/x}`.
- No deleting or overwriting an existing config dir. Back it up.
- No vendored plugin code, no hand-edited plugin specs. Use `opencode plugin`.

## Files

| Path                  | Purpose                                  |
| --------------------- | ---------------------------------------- |
| `opencode.jsonc`      | Server plugins, web search, MCP servers  |
| `cli.json`            | TUI preferences, TUI plugins             |
| `opencode-mem.jsonc`  | opencode-mem settings                    |
| `AGENTS.md`           | Global rules, loaded every session       |
| `commands/`           | Slash commands (`/bootstrap`)            |
| `themes/`             | Themes                                   |
| `.i-have-adhd-always` | Empty flag, i-have-adhd always-on        |

`agents/`, `skills/`, `plugins/`, `tools/` are tracked by default. Add new
paths to this table.

## Bootstrap

Step 1 is manual. `/bootstrap` runs steps 2-5.

1. Install the repo. Back up any existing non-repo config dir first.

   ```sh
   [ -d ~/.config/opencode ] && mv ~/.config/opencode ~/.config/opencode.bak.$(date +%s)
   git clone https://github.com/daviiiL/opencode.git ~/.config/opencode
   ```

2. Plugins. Declared by spec, fetched on load.

   - `opencode.jsonc`: `opencode-mem@latest`,
     `superpowers@git+https://github.com/obra/superpowers.git`,
     `@rizal72/oc-git`, `github:ayghri/i-have-adhd`,
     `@slkiser/opencode-quota`
   - `cli.json`: `@leohenon/opencode-vim-plugin`

   Run `opencode plugin check`. On failure: `opencode plugin add <spec>`.

3. i-have-adhd always-on. See upstream
   [INSTALL.md](https://github.com/ayghri/i-have-adhd/blob/main/INSTALL.md),
   OpenCode section. If the flag file exists, the plugin injects its ruleset
   every turn. The flag is tracked. Create only if missing. Leave it empty.

   ```sh
   touch "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/.i-have-adhd-always"
   ```

   - No-op without the plugin.
   - `stop adhd mode` or `normal mode`: off for the current session.
   - Permanent off: delete the flag. Only on user request.

4. Verify.

   ```sh
   opencode service status
   opencode plugin check
   ```

   Report each plugin as loaded or failed. User checks that `/` in the TUI
   lists `i-have-adhd` and `bootstrap`.

5. Print the manual items from Machine-local. Stop.

## Machine-local

Gitignored. Do not commit.

- `service.json`, `auth.json`: re-auth via `/connect`.
- `node_modules/`, `package.json`, lockfiles: regenerated.
- `~/.opencode-mem/data`: created on first run.
- MCP servers: `opencode mcp add <name> --global ...`, per machine.

## Changes

1. Edit the tracked file.
2. Touched plugin specs: run `opencode plugin check`.
3. New path: update Files.
4. Show `git status` and the diff. Commit and push after confirmation.
