# Platform compatibility

Official Agent Skills specification and platform documentation reviewed 2026-11-30: https://agentskills.io/specification . Use lowercase folder name `sirag`. Native installation, loading, tool access and host behavior have not been executed.

| Platform | Distribution/staging | Official reference | Actual host test |
|---|---|---|---|
| portable | Manual skill folder: `sirag` | [Documentation](https://agentskills.io/specification) | NOT_RUN |
| codex | Project-local agent skill: `.agents/skills/sirag` | [Documentation](https://developers.openai.com/plugins/concepts/skills) | NOT_RUN |
| chatgpt | Portable skill upload or plugin workflow where account supports it: `sirag` | [Documentation](https://learn.chatgpt.com/docs/build-skills) | NOT_RUN |
| claude-code | Project-local skill: `.claude/skills/sirag` | [Documentation](https://code.claude.com/docs/en/skills) | NOT_RUN |
| claude-ai | Custom skill ZIP upload where supported: `sirag` | [Documentation](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) | NOT_RUN |
| antigravity | Project-local skill: `.agents/skills/sirag` | [Documentation](https://antigravity.google/docs/skills) | NOT_RUN |
| cursor | Project-local skill: `.cursor/skills/sirag` | [Documentation](https://cursor.com/docs/skills) | NOT_RUN |

These are portable package layouts and instructions, not certified platform plugins. Do not upload to a marketplace, select a license, or auto-install. Some hosts require a particular account or permissions; check the current UI before using.
