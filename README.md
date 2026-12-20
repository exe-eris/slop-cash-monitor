# SLOP CASH MONITOR

## INSTALL ON UBUNTU

Copy this block into Terminal, then paste this public GitHub repository’s HTTPS URL when prompted.

```bash
(
  set -e
  read -rp 'GitHub repository URL: ' repo
  [[ "$repo" =~ ^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?$ ]] || { echo 'Use the GitHub repository homepage URL.'; exit 1; }
  if ! command -v git >/dev/null; then sudo apt-get update && sudo apt-get install -y git; fi
  src=$(mktemp -d)
  git clone --depth 1 -- "$repo" "$src"
  bash "$src/install.sh"
)
```

Already downloaded? Run `bash install.sh` inside the extracted folder.

## USE

1. Install and sign in to at least one native CLI. Supported commands are `codex`, `codex2` and `agy`. The optional `codex2` command must launch a separate Codex profile.
2. Open **Slop Cash Monitor**. Select a model available to your account.
3. Click **Slop Cash** to open a terminal and start local issue work. The prompt asks the agent to stop before publishing or spending. Review its actions.
4. Close the window to keep monitoring. Choose **Quit** to stop until the next launch or login.

## NOTES

1. Checks weekly and five-hour allowances every 15 minutes. Rows with unused weekly quota turn amber-orange with 72 hours left and red with 24 hours left. Alerts once in the last 24 hours when quota remains and the provider reports a reset time.
2. Installs the monitor, desktop shortcut and login startup entry. Right-click the running dock icon to pin it. Requires Ubuntu Desktop with GNOME. Provider CLIs, GitHub authentication and project toolchains are separate.
3. App and work files live in `~/.local/share/slop-cash-monitor/`. Preferences and alert timestamps live in `~/.local/state/slopcash/`. Quit before reinstalling to update.
4. The installer downloads checksum-verified artwork and fonts from slop.cash. The monitor calls your signed-in CLIs for usage. No account files are bundled.
5. Independent MIT-licensed monitor. Slop branding and third-party fonts retain their own terms.
