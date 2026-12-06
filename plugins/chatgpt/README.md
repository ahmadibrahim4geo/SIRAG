# SIRAG — OpenAI ChatGPT Adapter

- **ChatGPT Agent Skills:** Upload [sirag-chatgpt-dev.zip](../packages/sirag-chatgpt-dev.zip) where ChatGPT custom skills are enabled, and invoke in chat with `@sirag`.
- **ChatGPT Custom GPT / Projects (Web/App):** Paste [custom-gpt-instructions.md](./custom-gpt-instructions.md) into the Custom GPT or Project instructions, and optionally import [openapi-actions.json](./openapi-actions.json) in **Configure -> Actions** for live unauthenticated OpenAlex open-science metadata lookups (`https://api.openalex.org/works`).
- **Official Reference:** https://learn.chatgpt.com/docs/build-skills
- **Release `4.1.0` Scope:** `sirag-chatgpt-dev.zip` packages the full `61`-skill workflow (`20,263` GeoLex concepts, `30` geographic branches, Groundwater Research, Hydrology/SWMM, GeoAI/EO, read-only IoT), updated `custom-gpt-instructions.md` (`8` mandatory cognitive & domain gates), and OpenAlex Action schema (`4.1.0`).
- **Verification Status:** OpenAlex endpoint schema aligned to verified adapter (`scripts/literature_discovery.mjs`); live ChatGPT UI import for `4.1.0` remains `NOT_RUN`.
