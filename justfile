archify := env_var_or_default("ARCHIFY", env_var("HOME") + "/.agents/skills/archify")

# List available recipes
[private]
default:
    @just --list

# Run unit tests and full XKB verification (standard + ctrl-preserve)
[group('dev')]
check:
    uv run python -m unittest discover -s tests -v
    uv run colemak-hangul-linux verify
    uv run colemak-hangul-linux verify --ctrl-preserve

# Run unit and integration tests
[group('dev')]
test:
    uv run python -m unittest discover -s tests -v

# Verify generated standard XKB layouts with libxkbcommon and xkbcomp
[group('dev')]
verify:
    uv run colemak-hangul-linux verify

# Verify opt-in COLEMAKP_SWAP XKB layouts (Ctrl+1/Ctrl+[ preserve)
[group('dev')]
verify-ctrl-preserve:
    uv run colemak-hangul-linux verify --ctrl-preserve

# Print the colemakp 47-key SSOT and XKB mapping table
[group('dev')]
keymap:
    uv run colemak-hangul-linux keymap --profile colemakp

# Inspect Linux desktop, IME, and installed XKB health
[group('dev')]
doctor:
    uv run colemak-hangul-linux doctor

# Generate XKB, fcitx5, and kime configs into ./generated without touching $HOME
[group('dev')]
generate:
    uv run colemak-hangul-linux generate --out generated --variant colemakp --ime both

# Remove generated outputs and Python caches
[group('dev')]
clean:
    rm -rf generated .pytest_cache .venv colemak_hangul_linux/__pycache__ tests/__pycache__

# Regenerate Archify light and dark README diagrams
[group('dev')]
readme-diagrams:
    ARCHIFY="{{archify}}" ./scripts/render-readme-diagrams.sh

# Install primary variant (colemakp) with standard XKB and fcitx5
[group('install')]
install:
    uv run colemak-hangul-linux install --variant colemakp --ime fcitx5

# Install colemakp with standard XKB and fcitx5
[group('install')]
install-fcitx5:
    uv run colemak-hangul-linux install --variant colemakp --ime fcitx5

# Install colemakp with standard XKB and kime
[group('install')]
install-kime:
    uv run colemak-hangul-linux install --variant colemakp --ime kime

# Install colemakp with standard XKB and both fcitx5 + kime configs
[group('install')]
install-both:
    uv run colemak-hangul-linux install --variant colemakp --ime both

# Install standard Colemak variant with fcitx5
[group('install')]
install-colemak:
    uv run colemak-hangul-linux install --variant colemak --ime fcitx5

# Install colemakp (CapsLock -> BackSpace) variant with fcitx5
[group('install')]
install-colemakp-caps-bksp:
    uv run colemak-hangul-linux install --variant colemakp_caps_bksp --ime fcitx5

# Install standard Colemak (CapsLock -> BackSpace) variant with fcitx5
[group('install')]
install-colemak-caps-bksp:
    uv run colemak-hangul-linux install --variant colemak_caps_bksp --ime fcitx5

# Install colemakp with opt-in Ctrl+1 / Ctrl+[ preservation (COLEMAKP_SWAP)
[group('install')]
install-ctrl-preserve:
    uv run colemak-hangul-linux install --variant colemakp --ime fcitx5 --ctrl-preserve

# Uninstall managed colemak-hangul-linux files and restore backed-up configs
[group('install')]
uninstall:
    uv run colemak-hangul-linux uninstall --ime all
