# Distribution

Ten built portable development ZIPs are available in [plugins/packages](../plugins/packages/). Each contains the canonical standalone skill and NOTICE at a host-specific staging path. See package-byte-evidence.json in reports. For a dedicated full framework archive, run `python scripts/build_skill_bundle.py --out dist` in a new output directory. The builder uses a fixed explicit tracked-file allowlist `plugins/full-bundle-files.json`, checks source equality and obvious secrets, and refuses overwrite. It creates standalone, full and ten platform archives. Native host execution outside local repo staging remains `NOT_RUN`. GitHub's source archive is available as an open-source development snapshot under the MIT License ([LICENSE](../LICENSE)). No native third-party plugin certification is implied.

The builder checks manifest entries before output, excludes symlink ancestors and known sensitive paths, verifies archive content hashes and stages all ZIPs. It publishes with a rename that refuses an existing target on Windows and with a hard link on other platforms. The full checkout was built locally on Windows during the research production checkpoint. Earlier build evidence is preserved in `reports/bundle-builder-native-evidence.json`.

Development workflow verifies extracted framework/standalone structure in temporary directories and uploads generated ZIPs as expiring GitHub Actions artifacts (not releases). Actual install on each host remains NOT_RUN.

The academic-product update regenerates all ten tracked archives from `standalone/SKILL.md`. Each archive includes the versioned researcher dialogue, research-board routing, two source products, Arabic review guidance and the author attribution contract. The full framework archive also contains the MCP and local extraction tools. [Latest acceptance evidence](IMPLEMENTATION_TRACKER.md#academic-products-and-research-board-checkpoint)

## Interactive visualization expansion
Canonical root and standalone source instructions include the interactive visual gate. Rebuild and verify all existing archives with the manifest before redistributing; previously committed ZIP files are not updated by a text-source commit. Host UI behavior remains NOT_RUN unless actually tested.

## Phase 1 trigger & packaging sync
Updated canonical `standalone/SKILL.md` and `SKILL.md` with bilingual frontmatter triggers, quick intent-to-action routing, and the Source & Portal Report Protocol; added `.gitattributes` and LF byte normalization in `scripts/build_skill_bundle.py` and `scripts/check_skill_archives.py` so Windows and Linux generate reproducible archive bytes; added `scripts/install_local_skill.py` and staged `.agents/skills/sirag`; added GitHub Pages portal `index.html` + `.nojekyll`; rebuilt tracked platform ZIPs in `plugins/packages/`.

## Phase 4 multi-platform expansion & unified distribution
- Expanded `plugins/platforms.json` and `plugins/packages/` from seven to **ten portable development ZIPs**: `portable`, `codex`, `chatgpt`, `claude-code`, `claude-ai`, `antigravity`, `cursor`, `gemini-cli`, `github-copilot`, and `opencode`.
- Added root marketplace/plugin discovery manifests (`.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, `.cursor-plugin/marketplace.json`, `.github/plugin/marketplace.json`), slash command prompts in `plugins/claude-code/commands/`, and `plugins/opencode/opencode.json`.
- Extended `scripts/install_local_skill.py` with `gemini-cli`, `github-copilot`, `opencode`, `gemini-global`, and `opencode-global` staging targets and documented explicit invocation syntax in `plugins/INSTALL_AR.md`, `plugins/INSTALL_EN.md`, and `docs/PLATFORM_COMPATIBILITY.md`. External client runtime testing remains `NOT_RUN`.
