# Omarchy Release Notes

Pre-update release notes and breaking/config-change summary right from the Omarchy bar — so you know what changed before running `omarchy-update`.

![Preview](preview.png)

> **Styling:** The popup panel uses a Financial Times-inspired look — paper `#fff1e5`, cards `#fff7ef`, ink `#33302e`, muted `#66605c`, claret `#990f3d`, teal `#0d7680`, rules `#ccc1b7`, and Georgia display headings with clean rules. The bar widget itself stays tasteful and theme-aware, and theme status colours are kept for warning semantics. `preview.png` predates this restyle and is stale until it is recaptured on Omarchy; there is no preview-generation script in this repo.

## Why

Before updating Omarchy, users want to quickly inspect what changed and whether any config files (`shell.json`, `hyprland.conf`, keybindings, or deprecated options) are affected — without hunting through GitHub releases by hand.

## Features

- **Bar status indicator**: Shows whether your installed Omarchy version is up to date, how many releases are ahead, and flags a warning indicator (`!`) when breaking or config-affecting changes are detected.
- **Pre-update summary panel (Left-click)**: Compares your installed Omarchy version against pending GitHub Releases and groups bullets into **Breaking & Config-Affecting Changes**, **User-Facing Highlights**, and **Fixes**.
- **One-click GitHub Releases (Right-click)**: Opens `https://github.com/omacom/omarchy/releases` directly in your browser.
- **Direct update launch**: Trigger `omarchy-update` in a terminal once you've reviewed the notes.
- **Offline-friendly caching**: Caches GitHub API responses with ETag revalidation under `$XDG_CACHE_HOME/omarchy-release-notes/releases.json`.

## Installation

```bash
omarchy plugin add https://github.com/sumoward/omarchy-release-notes
```

Or install locally from a clone:

```bash
./install.sh
```

## CLI Usage

```bash
omarchy-release-notes status
omarchy-release-notes status --json --refresh
omarchy-release-notes open
omarchy-release-notes open --tag v4.6.1
omarchy-release-notes update
```

## Removal

```bash
omarchy plugin remove sumoward.release-notes
```

## Development

```bash
make check
```

## Documentation

- Wiki seed (to be published to the GitHub wiki): [wiki/Home.md](wiki/Home.md); once published: https://github.com/sumoward/omarchy-release-notes/wiki
- Contributing: [CONTRIBUTING.md](CONTRIBUTING.md)
- Security: [SECURITY.md](SECURITY.md)
- Code of conduct: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)

## Licence

MIT — see [LICENSE](LICENSE).

## Styling

Financial Times look and feel: salmon paper (`#fff1e5`), dark ink (`#33302e`), claret (`#990f3d`) and teal (`#0d7680`) accents, clean rules and serif display headings. Status colours for warnings/errors are retained. Preview images may need recapture on Omarchy to reflect the current styling.
