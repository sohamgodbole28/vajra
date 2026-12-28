#!/usr/bin/env bash
# =============================================================================
# Vajra — optional system tools (needs sudo/apt). Best-effort, installs what
# exists on your distro; failures are warnings. Run only if you want the
# heavier tools that are NOT installed by scripts/install-tools.sh.
# =============================================================================
set -uo pipefail
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
log(){ printf '\n\033[1;36m== %s\033[0m\n' "$*"; }

log "apt update"
$SUDO apt-get update -y || true

# tools available in Debian/Kali repositories
log "core + web (Kali/Debian names)"
$SUDO apt-get install -y --no-install-recommends \
  metasploit-framework ghidra exploitdb aircrack-ng kismet \
  sleuthkit autopsy bulk-extractor scalpel outguess \
  medusa patator ophcrack hashcat-utils hash-identifier \
  responder arp-scan nbtscan enum4linux xsser wfuzz hashpump \
  recon-ng spiderfoot stegsolve 2>&1 | tail -5 || true

log "optional pipx/gem fallbacks"
command -v pipx >/dev/null && for p in cloudmapper pacu autorecon uro; do pipx install "$p" >/dev/null 2>&1 || true; done
command -v gem >/dev/null && gem install --no-document --bindir "$HOME/.local/bin" evil-winrm >/dev/null 2>&1 || true

log "done — some packages may not exist on non-Kali distros; check: vajra doctor"
