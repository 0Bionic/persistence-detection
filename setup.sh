#!/usr/bin/env bash
# Installs everything needed for the persistence-detection project.
# Target: Ubuntu 24.04 VM (see docs/VM_SETUP.md).
# Run as your normal user (NOT with sudo). Safe to re-run.
#
# One-shot mode: this file is self-contained, so it also works saved
# standalone on a totally fresh VM with no repo cloned yet — e.g.
#   curl -fsSL https://raw.githubusercontent.com/0Bionic/persistence-detection/integration/setup.sh -o setup.sh
#   bash setup.sh
# It detects it isn't running from inside a git checkout, clones the repo
# itself, then re-execs this same script from inside the clone to do the
# actual setup. Already have the repo? `cd persistence-detection && bash
# setup.sh` skips all of that and behaves exactly as before.
set -euo pipefail

say()  { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m[warn] %s\033[0m\n' "$*"; }
fail() { printf '\033[1;31m[fail] %s\033[0m\n' "$*"; exit 1; }

# --- Preflight -------------------------------------------------------------
[[ $EUID -eq 0 ]] && fail "Run as your normal user, not root/sudo. The script calls sudo itself."
command -v sudo >/dev/null || fail "sudo is not installed."

# --- Bootstrap: clone the repo if we're not already running from inside it -
REPO_URL="https://github.com/0Bionic/persistence-detection.git"
REPO_BRANCH="integration"
DEFAULT_CLONE_DIR="$HOME/persistence-detection"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -d "$SCRIPT_DIR/.git" ]]; then
  say "Not running from inside a git checkout — cloning the repo"
  if ! command -v git >/dev/null; then
    sudo -v
    sudo apt-get update
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y git
  fi

  if [[ -d "$DEFAULT_CLONE_DIR/.git" ]]; then
    say "Repo already exists at $DEFAULT_CLONE_DIR — fetching latest instead of re-cloning"
    git -C "$DEFAULT_CLONE_DIR" fetch origin
    git -C "$DEFAULT_CLONE_DIR" checkout "$REPO_BRANCH"
    git -C "$DEFAULT_CLONE_DIR" pull --ff-only origin "$REPO_BRANCH"
  elif [[ -e "$DEFAULT_CLONE_DIR" ]]; then
    fail "$DEFAULT_CLONE_DIR exists and isn't a git checkout — move it aside and re-run."
  else
    git clone --branch "$REPO_BRANCH" "$REPO_URL" "$DEFAULT_CLONE_DIR"
  fi

  say "Re-running setup.sh from the cloned repo at $DEFAULT_CLONE_DIR"
  exec bash "$DEFAULT_CLONE_DIR/setup.sh" "$@"
fi

REPO_DIR="$SCRIPT_DIR"
cd "$REPO_DIR"

if [[ -r /etc/os-release ]]; then
  . /etc/os-release
  if [[ "${ID:-}" != "ubuntu" || "${VERSION_ID:-}" != "24.04" ]]; then
    warn "Expected Ubuntu 24.04, found ${PRETTY_NAME:-unknown}. Continuing anyway."
  fi
fi

say "Asking for sudo once up front"
sudo -v

# --- Packages --------------------------------------------------------------
say "Installing packages"
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  git curl build-essential \
  python3 python3-pip python3-venv \
  python3-pandas python3-matplotlib \
  auditd audispd-plugins \
  inotify-tools \
  sysstat \
  cron \
  openssh-server \
  jq bc

# --- Services --------------------------------------------------------------
say "Enabling services (cron, auditd, ssh)"
sudo systemctl enable --now cron auditd ssh

# Let systemd --user units keep running after logout (needed for the
# systemd-user-unit implant and for running user-level detectors).
loginctl enable-linger "$USER"

# inotify: raise the watch limit so recursive watches on $HOME don't run out.
say "Raising inotify watch limit"
echo 'fs.inotify.max_user_watches=524288' | sudo tee /etc/sysctl.d/99-persistence-detection.conf >/dev/null
sudo sysctl --system >/dev/null

# Make sure the per-user persistence locations exist so detectors can watch them.
mkdir -p "$HOME/.config/systemd/user" "$HOME/.config/autostart" "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
touch "$HOME/.ssh/authorized_keys"
chmod 600 "$HOME/.ssh/authorized_keys"

# Passwordless SSH to localhost: Experiment B's "ssh login" activity (and the
# ssh_authorized_keys implant's real trigger) need to log in non-interactively.
# Done here, before any detector baseline is taken, so this key is part of the
# clean state rather than showing up as an implant.
say "Setting up passwordless SSH to localhost"
[[ -f "$HOME/.ssh/id_ed25519" ]] || ssh-keygen -t ed25519 -N '' -C "$USER@persistence-detection-local" -f "$HOME/.ssh/id_ed25519" >/dev/null
grep -qxF "$(cat "$HOME/.ssh/id_ed25519.pub")" "$HOME/.ssh/authorized_keys" \
  || cat "$HOME/.ssh/id_ed25519.pub" >> "$HOME/.ssh/authorized_keys"
if ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o BatchMode=yes \
     -o ConnectTimeout=5 -o LogLevel=ERROR "$USER@localhost" true 2>/dev/null; then
  echo "  ok   passwordless ssh to localhost"
else
  echo "  WARNING: passwordless ssh to localhost failed (is sshd running with pubkey auth?)"
fi

# Add the user to the adm group so they can read /var/log/audit without sudo
# after the next login.
sudo usermod -aG adm "$USER"

mkdir -p implants detectors experiments analysis results

# --- Claude Code CLI ---------------------------------------------------------
# Official native installer (no Node.js needed); "stable" channel so an
# unattended VM setup doesn't pick up a fresh regression. Login is
# interactive (opens a browser for OAuth, or honors ANTHROPIC_API_KEY) —
# intentionally not automated here; run `claude` yourself afterwards.
say "Installing Claude Code CLI"
if command -v claude >/dev/null; then
  say "claude already installed ($(claude --version 2>/dev/null || echo 'version unknown')) — skipping"
else
  curl -fsSL https://claude.ai/install.sh | bash -s stable
fi
# The installer puts the binary in ~/.local/bin; make sure that's on PATH,
# both for this shell (so the check below can find it right away) and for
# future ones.
if ! grep -q '\.local/bin' "$HOME/.bashrc" 2>/dev/null; then
  echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
fi
export PATH="$HOME/.local/bin:$PATH"

# --- Record the environment (proposal section 4.1) -------------------------
say "Recording system info to results/system_info.txt"
{
  echo "recorded_at: $(date -Is)"
  echo "hostname:    $(hostname)"
  echo "os:          $(. /etc/os-release && echo "$PRETTY_NAME")"
  echo "kernel:      $(uname -r)"
  echo "arch:        $(uname -m)"
  echo "cpus:        $(nproc)"
  echo "ram:         $(free -h | awk '/^Mem:/ {print $2}')"
  echo "disk_free:   $(df -h / | awk 'NR==2 {print $4}')"
  echo "virt:        $(systemd-detect-virt 2>/dev/null || echo unknown)"
} > "results/system_info_$(hostname).txt"
cat "results/system_info_$(hostname).txt"

# --- Checks ----------------------------------------------------------------
say "Checks"
ok=1
for cmd in inotifywait pidstat auditctl ausearch python3 gcc crontab jq bc claude; do
  if command -v "$cmd" >/dev/null; then echo "  ok   $cmd"; else echo "  MISSING $cmd"; ok=0; fi
done
for svc in cron auditd ssh; do
  state=$(systemctl is-active "$svc" || true)
  echo "  $svc: $state"; [[ "$state" == active ]] || ok=0
done
python3 -c 'import pandas, matplotlib' 2>/dev/null && echo "  ok   python pandas/matplotlib" || { echo "  MISSING python pandas/matplotlib"; ok=0; }
echo "  date +%s.%N -> $(date +%s.%N)"

if [[ $ok -eq 1 ]]; then
  say "Setup done. Log out and back in once (for the adm group), run 'claude' to log in, then take a VM snapshot named 'clean'."
else
  fail "Some checks failed, see above."
fi
