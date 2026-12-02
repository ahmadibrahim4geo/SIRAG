# Distribution

Seven built portable development ZIPs are available in [plugins/packages](../plugins/packages/). Each contains the canonical standalone skill and NOTICE at a host-specific staging path. See package-byte-evidence.json in reports. For a dedicated full framework archive, run `python scripts/build_skill_bundle.py --out dist` in a new output directory. The builder uses a fixed explicit tracked-file allowlist `plugins/full-bundle-files.json`, checks source equality and obvious secrets, and refuses overwrite. It creates standalone, full and seven platform archives. Native Python execution and host installation remain NOT_RUN. GitHub's source archive is available as a development repository snapshot. No native plugin certification or final license grant.

The hardened builder now checks every manifest file and specialist before output, excludes symlink ancestors and known sensitive paths, verifies archive-entry content hashes, stages all ZIPs and uses exclusive final-path creation. Three native tests passed on a synthetic 54-skill repository. The complete real SIRAG checkout build has not been executed in this environment. Hard-link creation requires a supporting local filesystem. See `reports/bundle-builder-native-evidence.json`.

Development workflow verifies extracted framework/standalone structure in temporary directories and uploads generated ZIPs as expiring GitHub Actions artifacts (not releases). Actual install on each host remains NOT_RUN.

## Interactive visualization expansion
Canonical root and standalone source instructions include the interactive visual gate. Rebuild and verify all existing archives with the manifest before redistributing; previously committed ZIP files are not updated by a text-source commit. Host UI behavior remains NOT_RUN unless actually tested.

## Phase 1 trigger & packaging sync
Updated canonical `standalone/SKILL.md` and `SKILL.md` with bilingual frontmatter triggers, quick intent-to-action routing, and the Source & Portal Report Protocol; added `.gitattributes` and LF byte normalization in `scripts/build_skill_bundle.py` and `scripts/check_skill_archives.py` so Windows and Linux generate reproducible archive bytes; added `scripts/install_local_skill.py` and staged `.agents/skills/sirag`; added GitHub Pages portal `index.html` + `.nojekyll`; rebuilt all seven tracked platform ZIPs in `plugins/packages/`. Host UI invocation outside the repo still requires user verification in each target client.
