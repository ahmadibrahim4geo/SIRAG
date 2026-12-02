# SIRAG — OpenAI ChatGPT Adapter

- **ChatGPT Agent Skills:** Upload [sirag-chatgpt-dev.zip](../packages/sirag-chatgpt-dev.zip) where ChatGPT custom skills are enabled, and invoke in chat with `@sirag`.
- **ChatGPT Custom GPT / Projects (Web/App):** Paste [custom-gpt-instructions.md](./custom-gpt-instructions.md) into the Custom GPT or Project instructions, and optionally import [openapi-actions.json](./openapi-actions.json) in **Configure -> Actions** for live unauthenticated OpenAlex open-science metadata lookups (`https://api.openalex.org/works`).
- **Official Reference:** https://learn.chatgpt.com/docs/build-skills
- **Verification Status:** OpenAlex endpoint schema aligned to verified Phase 2 adapter (`scripts/literature_discovery.mjs`); live ChatGPT UI import remains `NOT_RUN`.
