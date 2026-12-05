# Installation

## Development engine (any machine with Python 3.11+)
```bash
git clone <private repo> && cd heritage-vine-ai-design-studio
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```
Tested on Ubuntu 24.04, Python 3.13 (cloud dev container). **Not yet tested on the Mac.**

## SketchUp backend A: Trimble cloud connector
Enabled as a claude.ai connector on the Heritage account. No local install. Verified 2026-12-05.
Plan limit observed: 30 saves.

## SketchUp backend B: desktop extension (planned)
Not built. Will need: macOS version, chip type, SketchUp version and license (Pro vs Go), and
permission to install a signed extension into SketchUp's Plugins folder. Requirements:
loopback/Unix socket in a user-private directory, a per-session token, whitelisted operations
only, no eval, and writes limited to the project folder.
