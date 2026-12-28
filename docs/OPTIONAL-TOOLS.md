# Optional & not-installed-by-default tools

Vajra's engine exposes 127 binary checks (`http://127.0.0.1:8888/health`).
`scripts/install-tools.sh` installs the **user-space** set (pipx / go / gem /
GitHub releases / git) that works without sudo. Everything else is optional.

Check what you have at any time:

```bash
vajra doctor                                   # summary (e.g. 80/127 binaries available)
curl -s http://127.0.0.1:8888/health | jq -r '.tools_status | to_entries[] | select(.value==false) | .key'
```

> **No broken tool calls:** every engine MCP wrapper whose binary is not installed
> was **pruned** from `mcp/hexstrike/hexstrike_mcp.py` (19 wrappers removed:
> metasploit_run, msfvenom_generate, ghidra_analysis, angr_symbolic_execution,
> cloudmapper_analysis, pacu_exploitation, clair_vulnerability_scan,
> falco_runtime_monitoring, autorecon_comprehensive, autorecon_scan,
> enum4linux_scan, nbtscan_netbios, arp_scan_discovery,
> responder_credential_harvest, volatility_analyze, pwninit_setup, xsser_scan,
> wfuzz_scan, hashpump_attack, uro_url_filtering). Installing a missing binary
> later does **not** re-enable a pruned wrapper — use the local tool directly
> (`vajra` CLI / shell) or restore the wrapper from
> `mcp/hexstrike/hexstrike_mcp.py.pre-prune.bak` if you ship the original.

## 1. Installed by `scripts/install-tools.sh` (user space, no sudo)

| Group | Tools |
|---|---|
| recon/web | wafw00f, arjun, dirsearch, ffuf, feroxbuster, gobuster, httpx, katana, nuclei, dalfox, sqlmap, nikto, wpscan, amass, subfinder, gau, waybackurls, naabu, dnsx, hakrawler, jaeles, paramspider, x8, anew, qsreplace, rustscan, masscan, nmap, dirb, httpie |
| cloud/k8s | prowler, scout-suite (`scout`), trivy, checkov, kube-hunter, kube-bench, terrascan, docker-bench-security |
| pwn/binary | pwntools (`pwn`), ROPgadget, ropper, one_gadget, checksec, volatility3, libc-database, zsteg, radare2, gdb, binwalk, objdump, strings, xxd |
| osint | theHarvester, sherlock, social-analyzer, shodan, censys, fierce, dnsenum |
| AD/other | smbmap, netexec (`nxc`), enum4linux-ng, searchsploit (exploitdb), dotdotpwn, hydra, john, hashcat |
| forensics | foremost, steghide, exiftool, strings, xxd, file, photorec, testdisk, tshark, wireshark |

Some of these need manual/auth setup: `shodan`/`censys` (API keys), `smbmap`/`nxc`
(credential), `prowler`/`scout` (cloud creds), `docker-bench-security` (docker).
`theHarvester` is installed as `theHarvester` (also symlinked as `theharvester`),
`one_gadget`/`one-gadget`.

## 2. Optional add-ons

| What | Needs | Install |
|---|---|---|
| **Writeup corpus** (metadata.db + index.faiss, ~307 MB) | nothing | `bash scripts/install-writeup-corpus.sh` (downloads GitHub Release asset) or `WRITEUP_DB_DIR=/path` |
| **Semantic writeup search** (FAISS + sentence-transformers + torch CPU ~1.5 GB) | Python | `bash scripts/install-writeup-rag.sh` (keyword/FTS search works without it) |
| **Stealth browser** camofox-browser + Camoufox (~hundreds of MB) | Node ≥ 22 | `bash scripts/install-camofox.sh` (or `./install.sh --with-camofox`); server on :9377, control with `framework/tools/camofox_ctl.sh` |
| **Apt/sudo tools** (below) | sudo/apt | `bash scripts/install-apt-tools.sh` (best-effort) |

## 3. Not installed by default — heavy / apt-only / GUI / requires credentials

| Tool(s) | Why not default | Manual install | What works without it |
|---|---|---|---|
| `metasploit` / `msfconsole` / `msfvenom` | multi-GB, apt repo | `sudo apt install metasploit-framework` (Kali) / Rapid7 installer | all other engine tools |
| `ghidra` | huge (JDK, ~1 GB) | `sudo apt install ghidra` or NSA release | radare2, gdb, objdump, binwalk |
| `angr` | heavy Python solver stack | `pipx install angr` (in a venv) / `pip install angr` | — |
| `clair` | requires Docker daemon + Clair setup | docker-compose from Clair docs | trivy, checkov |
| `falco` | needs kernel eBPF/driver | official Falco install | — |
| `cloudmapper` | unmaintained Python | `pipx install cloudmapper` | prowler/scout |
| `pacu` | AWS exploitation framework | `pipx install pacu` | prowler/scout |
| `autorecon` | needs many nmap/scan deps | `pipx install autorecon` | nmap/rustscan/masscan |
| `enum4linux` (classic) | apt Perl | `sudo apt install enum4linux` | enum4linux-ng (installed) |
| `responder` | needs root + interface | `sudo apt install responder` | — |
| `nbtscan`, `arp-scan` | apt | `sudo apt install nbtscan arp-scan` | nmap/rustscan |
| `evil-winrm` | Ruby, build fails w/o libreadline-dev | `sudo apt install libreadline-dev && gem install evil-winrm` | netexec (`nxc`), smbmap |
| `wfuzz` | PyPI incompatible with Python 3.14 | use `ffuf` (installed) | ffuf/feroxbuster |
| `xsser` | PyPI install fails on 3.14 | `sudo apt install xsser` (Kali) | dalfox (installed) |
| `uro` | Go module layout broken upstream, no release asset | `pipx install uro` / clone | anew, qsreplace |
| `pwninit` | no GitHub release assets | `cargo install pwninit` | pwntools/ROPgadget/ropper |
| `hashpump` | apt/build | `sudo apt install hashpump` | — |
| `hashcat-utils`, `hash-identifier`, `medusa`, `patator`, `ophcrack` | apt-only password tools (hydra/john/hashcat are installed) | `sudo apt install …` | hydra, john, hashcat |
| `volatility` (v2) | legacy | `pip install volatility2` | volatility3 (installed as `vol`/`vol.py`) |
| `aircrack-ng` / `airmon-ng` / `airodump-ng` / `aireplay-ng`, `kismet` | wireless, needs hardware | `sudo apt install aircrack-ng kismet` | — |
| `sleuthkit`, `autopsy`, `bulk-extractor`, `scalpel`, `outguess`, `stegsolve` | apt/GUI forensics | `sudo apt install sleuthkit autopsy bulk-extractor scalpel outguess` | foremost, steghide, exiftool, zsteg |
| `recon-ng`, `spiderfoot` | apt/Kali | `sudo apt install recon-ng spiderfoot` | theHarvester, sherlock, amass, subfinder |
| `maltego`, `postman`, `insomnia` | GUI apps | vendor downloads | curl/httpie, engine API tools |
| `have-i-been-pwned` | no CLI (API only) | use the HIBP API/website | — |
| `api-schema-analyzer`, `graphql-scanner`, `jwt-analyzer` | **health false-negative**: no binary exists — the engine implements them in pure Python/curl. They work; `/health` just looks for a `which` name. | — | MCP tools `api_schema_analyzer`, `graphql_scanner`, `jwt_analyzer` work |

Everything in section 3 is already *optional*: the framework degrades gracefully —
`route.py`/prompts pick the specialist skill and the tools you have. `vajra doctor`
and `/health` show exactly what's present.
