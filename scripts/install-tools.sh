#!/usr/bin/env bash
# =============================================================================
# Vajra — user-space security tool installer (no sudo).
#
# Installs the external binaries Vajra's unified MCP engine wraps, using
# pipx / go / gem / GitHub releases / git (all under $HOME).
# Idempotent: anything already on PATH is skipped.
#
# Heavy / apt-only tools (metasploit, ghidra, wireless suites, sleuthkit…)
# are intentionally NOT installed; their engine wrappers were pruned.
# =============================================================================
set -uo pipefail

BIN="$HOME/.local/bin"; TOOLS="$HOME/tools"
export PATH="$BIN:$HOME/.local/go/bin:$PATH"
export PIPX_HOME="$HOME/.local/share/pipx" PIPX_BIN_DIR="$BIN"
export GOBIN="$BIN" GOPATH="$HOME/.local/go" GOMODCACHE="$HOME/.local/go/pkg/mod" GOCACHE="$HOME/.cache/go-build"
mkdir -p "$BIN" "$TOOLS" "$GOPATH"

have(){ command -v "$1" >/dev/null 2>&1; }
ok(){ printf '  ✓ %s\n' "$*"; }
skip(){ printf '  · %s already present\n' "$*"; }
warn(){ printf '  ! %s\n' "$*"; }

# ---------------------------------------------------------------------------
# 1. pipx (isolated Python tools)
# ---------------------------------------------------------------------------
log(){ printf '\n\033[1;36m-- %s\033[0m\n' "$*"; }
log "pipx tools"
if command -v pipx >/dev/null 2>&1; then
  install_pipx(){
    local pkg="$1" bin="${2:-$1}"
    if have "$bin"; then skip "$bin"; return; fi
    timeout 420 pipx install "$pkg" >/dev/null 2>&1 && ok "$bin" || warn "pipx install $pkg failed"
  }
  for p in wafw00f arjun dirsearch httpie shodan fierce prowler scoutsuite checkov \
           kube-hunter volatility3 ropper ROPgadget smbmap censys pwntools \
           theHarvester sherlock-project social-analyzer; do
    install_pipx "$p"
  done
  # fix common binary-name mismatches
  [ -e "$BIN/ROPgadget" ] && [ ! -e "$BIN/ropgadget" ] && ln -sfn "$BIN/ROPgadget" "$BIN/ropgadget"
  [ -e "$BIN/scout" ] && [ ! -e "$BIN/scout-suite" ] && ln -sfn "$BIN/scout" "$BIN/scout-suite"
  [ -e "$BIN/shodan" ] && [ ! -e "$BIN/shodan-cli" ] && ln -sfn "$BIN/shodan" "$BIN/shodan-cli"
  [ -e "$BIN/censys" ] && [ ! -e "$BIN/censys-cli" ] && ln -sfn "$BIN/censys" "$BIN/censys-cli"
  [ -e "$BIN/one_gadget" ] && [ ! -e "$BIN/one-gadget" ] && ln -sfn "$BIN/one_gadget" "$BIN/one-gadget"
else
  warn "pipx not found — install it (pip install --user pipx) or skip pipx tools"
fi

# ---------------------------------------------------------------------------
# 2. Go tools
# ---------------------------------------------------------------------------
log "Go tools"
if command -v go >/dev/null 2>&1; then
  go_install(){ local pkg="$1" bin="$2"; have "$bin" && { skip "$bin"; return; }; timeout 300 go install "$pkg" >/dev/null 2>&1 && ok "$bin" || warn "go install $pkg failed"; }
  go_install github.com/tomnomnom/anew@latest anew
  go_install github.com/tomnomnom/qsreplace@latest qsreplace
  go_install github.com/hakluke/hakrawler@latest hakrawler
  go_install github.com/jaeles-project/jaeles@latest jaeles
else
  warn "go not found — skipping Go tools (anew, qsreplace, hakrawler, jaeles)"
fi

# ---------------------------------------------------------------------------
# 3. GitHub release binaries
# ---------------------------------------------------------------------------
log "GitHub releases (rustscan, x8, trivy, kube-bench, terrascan)"
python3 - <<'PY'
import io, json, os, re, shutil, tarfile, urllib.request, zipfile
from pathlib import Path
BIN = Path.home() / ".local/bin"
REPOS = {"rustscan": "bee-san/RustScan", "x8": "Sh1Yo/x8", "trivy": "aquasecurity/trivy",
         "kube-bench": "aquasecurity/kube-bench", "terrascan": "tenable/terrascan"}
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl"}), timeout=90).read()
for name, repo in REPOS.items():
    if (BIN / name).exists() and os.access(BIN / name, os.X_OK):
        print(f"  · {name} already present"); continue
    try:
        rel = json.loads(get(f"https://api.github.com/repos/{repo}/releases/latest"))
        assets = rel.get("assets", [])
        cands = [a for a in assets if "linux" in a["name"].lower() and any(k in a["name"].lower() for k in ("amd64", "x86_64", "64bit", "linux-x86", "x86_64-linux"))]
        cands.sort(key=lambda a: (a["name"].endswith(".deb"), not (a["name"].endswith(".tar.gz") or a["name"].endswith(".zip") or a["name"].endswith(".gz"))))
        if not cands:
            print(f"  ! {name}: no linux asset"); continue
        a = cands[0]; data = get(a["browser_download_url"]); tmp = Path("/tmp/vajra-dl"); shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
        fn = a["name"]; fp = tmp / fn; fp.write_bytes(data)
        if fn.endswith(".zip"):
            with zipfile.ZipFile(fp) as z: z.extractall(tmp / "x")
            src = next(p for p in (tmp / "x").rglob("*") if p.is_file())
        elif fn.endswith(".tar.gz") or fn.endswith(".tgz"):
            with tarfile.open(fp) as t: t.extractall(tmp / "x")
            files = [p for p in (tmp / "x").rglob("*") if p.is_file()]
            src = next((p for p in files if p.name == name), files[0])
        elif fn.endswith(".gz"):
            import gzip
            out = tmp / name; out.write_bytes(gzip.decompress(data)); src = out
        else:
            src = fp
        shutil.copy(src, BIN / name); os.chmod(BIN / name, 0o755)
        print(f"  ✓ {name}")
    except Exception as e:
        print(f"  ! {name}: {type(e).__name__}: {e}")
PY

# ---------------------------------------------------------------------------
# 4. git repos / scripts
# ---------------------------------------------------------------------------
log "Git repos (libc-database, docker-bench-security, dnsenum, dotdotpwn, exploitdb, ParamSpider, enum4linux-ng)"
clone(){ local url="$1" dir="$2"; [ -d "$TOOLS/$dir" ] && { skip "$dir"; return; }; timeout 300 git clone --depth 1 -q "$url" "$TOOLS/$dir" 2>/dev/null && ok "$dir" || warn "clone $dir failed"; }
clone https://github.com/niklasb/libc-database.git libc-database
clone https://github.com/docker/docker-bench-security.git docker-bench-security
clone https://github.com/fwaeytens/dnsenum.git dnsenum
clone https://github.com/wireghoul/dotdotpwn.git dotdotpwn
clone https://gitlab.com/exploit-database/exploitdb.git exploitdb
clone https://github.com/devanshbatham/ParamSpider.git ParamSpider
clone https://github.com/cddmp/enum4linux-ng.git enum4linux-ng
[ -f "$TOOLS/docker-bench-security/docker-bench-security.sh" ] && ln -sfn "$TOOLS/docker-bench-security/docker-bench-security.sh" "$BIN/docker-bench-security"
[ -f "$TOOLS/dnsenum/dnsenum.pl" ] && { chmod +x "$TOOLS/dnsenum/dnsenum.pl"; ln -sfn "$TOOLS/dnsenum/dnsenum.pl" "$BIN/dnsenum"; }
[ -f "$TOOLS/dotdotpwn/dotdotpwn.pl" ] && { chmod +x "$TOOLS/dotdotpwn/dotdotpwn.pl"; ln -sfn "$TOOLS/dotdotpwn/dotdotpwn.pl" "$BIN/dotdotpwn"; }
[ -f "$TOOLS/exploitdb/searchsploit" ] && { ln -sfn "$TOOLS/exploitdb/searchsploit" "$BIN/searchsploit"; ln -sfn "$TOOLS/exploitdb/searchsploit" "$BIN/exploit-db"; }
[ -f "$TOOLS/enum4linux-ng/enum4linux-ng.py" ] && { chmod +x "$TOOLS/enum4linux-ng/enum4linux-ng.py"; ln -sfn "$TOOLS/enum4linux-ng/enum4linux-ng.py" "$BIN/enum4linux-ng"; }
[ -d "$TOOLS/libc-database" ] && ln -sfn "$TOOLS/libc-database" "$HOME/libc-database"

# ---------------------------------------------------------------------------
# 5. Ruby gems
# ---------------------------------------------------------------------------
log "Ruby gems (one_gadget, zsteg)"
if command -v gem >/dev/null 2>&1; then
  for g in one_gadget zsteg; do have "$g" && { skip "$g"; continue; }; timeout 180 gem install --no-document --bindir "$BIN" "$g" >/dev/null 2>&1 && ok "$g" || warn "gem $g failed"; done
fi

# ---------------------------------------------------------------------------
# 6. quick summary
# ---------------------------------------------------------------------------
log "Summary — tools visible on PATH"
for b in wafw00f arjun dirsearch ffuf feroxbuster httpx katana nuclei dalfox sqlmap nmap \
         trivy prowler scout checkov kube-hunter kube-bench terrascan rustscan x8 \
         hakrawler anew qsreplace jaeles searchsploit; do have "$b" && printf '  ✓ %s\n' "$b"; done
echo "Done. Re-check: vajra doctor"
