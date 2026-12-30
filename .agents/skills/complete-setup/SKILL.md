---
name: complete-setup
description: Install or verify the local Resilio environment on macOS with safe, gated validation. Use for explicit software setup, dependency installation, or recovery. Use first-session for an athlete asking how to get started with training.
---

# Complete Setup (macOS only)

## Scope

This skill performs safe environment setup for beginners on **macOS only**.

If the platform is not macOS, stop and explain that non-macOS setup is deferred in this iteration.

Python support target: `>=3.11,<4.0`.

## Safety Rules (hard)

Never do these during onboarding:

- Replace or delete system Python binaries/symlinks
- Change OS-managed default Python interpreter mapping
- Require global shell aliases for `python3`
- Use `sudo pip`
- Advance to the next phase before validation passes

Always prefer explicit interpreter usage (`python3.12` or `python3.11`) over system mutation.

## Workflow Checklist

Copy and update this checklist while running setup:

```text
Setup Progress:
- [ ] Phase 1: Detection gates passed
- [ ] Phase 2: Python available (>=3.11)
- [ ] Phase 3: Package installed and `resilio` runnable
- [ ] Phase 4: Config initialized
- [ ] Phase 5: Final verification
```

## Phase 1: Detection Gates (must run in order)

### Gate 1: Repo root

```bash
if [ ! -f pyproject.toml ] || [ ! -d resilio ]; then
  echo "Not in repo root. cd into resilio and retry."
  exit 1
fi
```

### Gate 2: Platform

```bash
uname
```

- `Darwin` -> continue
- anything else -> stop with defer message

### Gate 3: Interpreter selection (safe)

```bash
PYTHON_CMD=""
if command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)'; then
  PYTHON_CMD="python3"
elif command -v python3.12 >/dev/null 2>&1; then
  PYTHON_CMD="python3.12"
elif command -v python3.11 >/dev/null 2>&1; then
  PYTHON_CMD="python3.11"
fi
```

- `PYTHON_CMD` set -> Python gate passed
- empty -> run Phase 2

### Gate 4: Install path discovery

```bash
poetry --version >/dev/null 2>&1
```

- success -> Poetry path available
- failure -> venv path

### Gate 5: Package runnable check

```bash
RESILIO_CMD=()
if resilio --help >/dev/null 2>&1; then
  RESILIO_CMD=(resilio)
elif poetry run resilio --help >/dev/null 2>&1; then
  RESILIO_CMD=(poetry run resilio)
fi
```

- nonempty command -> package runnable
- empty command -> run Phase 3

### Gate 6: Config check (only after package runnable)

Check for both local files created by `resilio init` from the repository root.

```bash
test -f config/settings.yaml && test -f .env.local
```

- success -> local config initialized
- either file missing -> run Phase 4

## Phase 2: Python setup (macOS)

Run only when `PYTHON_CMD` is empty.

### Primary path: Homebrew

1. Ensure Homebrew exists (`which brew`)
2. Install Python (prefer 3.12, accept 3.11)

```bash
brew install python@3.12 || brew install python@3.11
```

3. Re-run interpreter selection (Gate 3)

### Fallback path: pyenv (fallback only)

Use only if Homebrew/system install is blocked (managed device, no admin rights, persistent conflicts).

```bash
brew install pyenv
pyenv install 3.12.8
pyenv local 3.12.8
PYTHON_CMD="$(pyenv which python)"
```

### Phase 2 validation

```bash
"$PYTHON_CMD" --version
"$PYTHON_CMD" -m pip --version
```

Do not continue unless both succeed.

## Phase 3: Package installation

Run only when package is not runnable.

### Path A: Poetry available

```bash
poetry install
poetry run resilio --help
RESILIO_CMD=(poetry run resilio)
```

### Path B: venv (explicit interpreter)

```bash
"$PYTHON_CMD" -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e .
resilio --help
RESILIO_CMD=(resilio)
```

Validation gate: `"${RESILIO_CMD[@]}" --help` must pass before Phase 4.

## Phase 4: Config initialization

Run only when config is missing.

```bash
"${RESILIO_CMD[@]}" init
```

Repeat Gate 6 after initialization.

## Phase 5: Final verification

```bash
"$PYTHON_CMD" --version
"${RESILIO_CMD[@]}" --help
```

Repeat Gate 6 before reporting that local config is initialized.

Successful completion message should include:

- Python ready (`>=3.11`)
- `resilio` runnable
- config initialized

Stop here when the user requested software setup only. If they also asked
to start training, continue with the
[first-session sport check](../first-session/SKILL.md#identify-the-sport-first).
That workflow determines whether account and profile setup are needed.

## References

- `references/environment_checks.md`
- `references/python_setup.md`
- `references/package_installation.md`
- `references/troubleshooting.md`
- `examples/example_macos_homebrew.md`
- `evaluations/`
