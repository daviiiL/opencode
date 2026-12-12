# OpenCode config bootstrap

> Run this with your OpenCode agent to set up all plugins:
> `set up my opencode config per ~/.config/opencode/AGENTS.md`

Agent: execute this only when asked to set up, bootstrap, or verify this
config. Otherwise ignore it.

Repo: `github.com/daviiiL/opencode` (`main`) → `~/.config/opencode`
(or `$XDG_CONFIG_HOME/opencode`).

## Steps

1. Ensure the repo is in place. If `~/.config/opencode` is not this repo, back
   it up and clone. Do not delete anything.
   ```sh
   [ -d ~/.config/opencode ] && mv ~/.config/opencode ~/.config/opencode.bak.$(date +%s)
   git clone https://github.com/daviiiL/opencode.git ~/.config/opencode
   ```
2. Install plugins. All are declared by spec and fetched on load. Do not vendor
   plugin code.
   - `opencode.jsonc`: `opencode-mem@latest`,
     `superpowers@git+https://github.com/obra/superpowers.git`,
     `@rizal72/oc-git`, `github:ayghri/i-have-adhd`
   - `cli.json`: `@leohenon/opencode-vim-plugin`

   Run `opencode plugin check`. For any plugin that fails to load, run
   `opencode plugin add <spec>`. Do not hand-edit the config.
3. Confirm `.i-have-adhd-always` exists in the config dir; it is the always-on
   flag for i-have-adhd. Leave it as is.
4. Verify:
   ```sh
   opencode service status
   opencode plugin check
   ```
   Report each plugin as loaded or failed. Tell the user to type `/` in the
   TUI and confirm `i-have-adhd` is listed.
5. List what the user still has to do by hand (see below). Stop.

## Machine-local (not synced, do not commit)

- `service.json`, `auth.json`: user signs in again with `/connect`.
- `node_modules/`, `package.json`, lockfiles: regenerated automatically.
- `~/.opencode-mem/data`: created on first run.
- Local MCP servers/connectors: `opencode mcp add <name> --global ...`, per
  machine.

## Rules

- No literal secrets. Use `{env:VAR}` or `{file:~/.secrets/x}`.
- Never commit or push without the user's confirmation.
