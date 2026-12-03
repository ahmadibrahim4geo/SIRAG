# Distribution

The ten [portable development ZIPs](../plugins/packages/) carry the canonical standalone workflow and NOTICE at host-specific staging paths. Antigravity uses a compact `SKILL.md` and keeps the full canonical text beside it as `WORKFLOW.md`; the other packages place the canonical text in `SKILL.md`. Run `python scripts/build_skill_bundle.py --out dist` in a new output directory to build standalone, framework and ten platform archives. The builder uses [an explicit allowlist](../plugins/full-bundle-files.json), checks source equality and obvious secrets, and refuses to overwrite existing archives. GitHub's source archive is an open-source development snapshot under the [MIT License](../LICENSE). See the [compatibility matrix](PLATFORM_COMPATIBILITY.md) for host-specific acceptance.

The builder checks manifest entries before output, excludes symlink ancestors and known sensitive paths, verifies archive content hashes and stages all ZIPs. It publishes with a rename that refuses an existing target on Windows and with a hard link on other platforms. The full checkout was built locally on Windows during the research production checkpoint. Earlier build evidence is preserved in `reports/bundle-builder-native-evidence.json`.

The development workflow verifies extracted framework and standalone structure in temporary directories and uploads the generated ZIPs as expiring GitHub Actions artifacts. OpenCode Desktop v2.4.3 recognized the project skill from its ZIP and connected to the SIRAG MCP server under an isolated Windows profile. [Native check](../plugins/opencode/README.md#windows-verification)

The academic-product update regenerates all ten tracked archives from `standalone/SKILL.md`. Each archive includes the versioned researcher dialogue, research-board routing, two source products, Arabic review guidance and the author attribution contract. The full framework archive also contains the MCP and local extraction tools. [Latest acceptance evidence](IMPLEMENTATION_TRACKER.md#academic-products-and-research-board-checkpoint)

## Interactive visualization expansion
Canonical root and standalone source instructions include the interactive visual gate. Rebuild and verify all existing archives with the manifest before redistributing; previously committed ZIP files are not updated by a text-source commit. Host UI behavior remains NOT_RUN unless actually tested.

## Phase 1 trigger & packaging sync
Updated canonical `standalone/SKILL.md` and `SKILL.md` with bilingual frontmatter triggers, quick intent-to-action routing, and the Source & Portal Report Protocol; added `.gitattributes` and LF byte normalization in `scripts/build_skill_bundle.py` and `scripts/check_skill_archives.py` so Windows and Linux generate reproducible archive bytes; added `scripts/install_local_skill.py` and staged `.agents/skills/sirag`; added GitHub Pages portal `index.html` + `.nojekyll`; rebuilt tracked platform ZIPs in `plugins/packages/`.

## Phase 4 multi-platform expansion & unified distribution
- Expanded `plugins/platforms.json` and `plugins/packages/` from seven to **ten portable development ZIPs**: `portable`, `codex`, `chatgpt`, `claude-code`, `claude-ai`, `antigravity`, `cursor`, `gemini-cli`, `github-copilot`, and `opencode`.
- Added root marketplace/plugin discovery manifests (`.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, `.cursor-plugin/marketplace.json`, `.github/plugin/marketplace.json`), slash command prompts in `plugins/claude-code/commands/`, and `plugins/opencode/opencode.json`.
- Extended `scripts/install_local_skill.py` with `gemini-cli`, `github-copilot`, `opencode`, `gemini-global`, and `opencode-global` staging targets and documented explicit invocation syntax in `plugins/INSTALL_AR.md`, `plugins/INSTALL_EN.md`, and `docs/PLATFORM_COMPATIBILITY.md`. External client runtime testing remains `NOT_RUN`.
