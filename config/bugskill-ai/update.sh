#!/usr/bin/env bash
# Refresh the vendored BugSkill AI pack without flooding the OpenCode skill catalog.
# Usage: ./update.sh
set -euo pipefail

REPO_DIR=/root/.cache/bugskill-ai
DST=/root/.config/opencode/bugskill-ai

if [ -d "$REPO_DIR/.git" ]; then
  git -C "$REPO_DIR" pull --ff-only
else
  git clone --depth 1 https://github.com/Security-Talent/bugskill-ai.git "$REPO_DIR"
fi

mkdir -p "$DST"
for entry in Awesome-Claude-Code-Agent-Skills Personal-Claude-Code-Agent-Skills \
             search_reports.py hackerone_public.py hackerone_public_reports.json \
             README.md LICENSE requirements.txt; do
  rm -rf "${DST:?}/$entry"
  cp -a "$REPO_DIR/$entry" "$DST/$entry"
done

python3 - "$DST" <<'PY'
import re, sys
from pathlib import Path

root = Path(sys.argv[1])
hidden = 0
for f in sorted(root.rglob('SKILL.md')):
    t = f.read_text(encoding='utf-8')
    if not t.startswith('---\n'):
        title = next((l.lstrip('# ').strip() for l in t.splitlines() if l.strip().startswith('#')), f.parent.name)
        t = ('---\nname: %s\ndescription: "%s"\n---\n\n' % (f.parent.name, title.replace('"', "'")[:180])) + t
    end = t.index('\n---\n', 3)
    head = t[4:end].split('\n')
    body = t[end + 5:]

    clean, i = [], 0
    while i < len(head):
        ln = head[i]
        if ln.strip() == 'opencode/autoinvoke: false':
            i += 1
            continue
        if ln.rstrip() == 'metadata:':
            j = i + 1
            block = []
            while j < len(head) and (head[j].startswith('  ') or head[j].strip() == ''):
                block.append(head[j])
                j += 1
            if all(b.strip() in ('', 'opencode/autoinvoke: false') for b in block):
                i = j
                continue
        clean.append(ln)
        i += 1

    while clean and clean[-1].strip() == '':
        clean.pop()

    out, inserted = [], False
    if any(l.rstrip() == 'metadata:' for l in clean):
        for l in clean:
            out.append(l)
            if not inserted and l.rstrip() == 'metadata:':
                out.append('  opencode/autoinvoke: false')
                inserted = True
    else:
        out = clean + ['metadata:', '  opencode/autoinvoke: false']

    new = '---\n' + '\n'.join(out) + '\n---\n' + body
    new = re.sub(r'^compatibility: (?!["\'])(.*)$',
                 lambda m: 'compatibility: "%s"' % m.group(1).replace('"', "'"),
                 new, flags=re.M)
    if new != t:
        f.write_text(new, encoding='utf-8')
    hidden += 1

print(f'bugskill-ai: {hidden} skills vendored, hidden from catalog, loadable by ID')
PY

echo "Done. Reload OpenCode (/reload) if the skill list looks stale."
