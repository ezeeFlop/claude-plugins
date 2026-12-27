# Sponge Theory — Claude Code plugins

Marketplace of [Claude Code](https://docs.claude.com/en/docs/claude-code)
plugins published by [Sponge Theory](https://sponge-theory.ai).

## Install

```
/plugin marketplace add ezeeFlop/claude-plugins
/plugin install <plugin>@sponge-theory
```

Claude plugins declare their connection settings (API keys, instance URL).
Secret storage depends on the client and plugin: see each plugin README.
Spongram’s Claude code-map hook keeps a private plaintext connection file;
the Codex adapter provides guided macOS setup with Keychain storage.

## Available plugins

| Plugin | Description |
|---|---|
| **spongram** | Persistent cross-session brain for Claude Code — temporal knowledge graph memory, code map, 3D cortex — backed by your [Spongram](https://spongram.sponge-theory.dev) instance (hosted or self-host). On enable, enter your instance URL and your `spt_brain_…` key (shown once in the Spongram admin). |
| **audigeo** | GEO audits, AI-platform monitoring, hallucination detection, and content generation for [AudiGEO.ai](https://audigeo.ai). Requires plan Pro or Agency. On enable, enter your `agk_…` API key (Settings → API Keys). Needs [`uv`](https://docs.astral.sh/uv/) installed — the plugin runs its MCP server via `uvx audigeo-mcp`. |
| **spt-models** | Inference + model catalogue for the [SPT Models](https://models.sponge-theory.dev) GPU stack — chat, image / video / audio / music generation, transcription (verbatim or intended, with word-level timings), music transcription, vocal / accompaniment separation, embeddings, rerank, typed document classification — over an OpenAI-compatible API. On enable, enter your gateway URL and SPT API key (admin UI → Keys). Needs [`uv`](https://docs.astral.sh/uv/) installed — the MCP server is vendored in the plugin and launched via `uv run`. |
| **neorag** | [SPT NeoRAG](https://rag.sponge-theory.dev) enterprise RAG in Claude Code — knowledge bases, document ingestion, semantic + knowledge-graph retrieval (140+ tools), plus `/neorag:kb-list` and `/neorag:query` commands. Works with cloud or self-hosted instances. On enable, enter your instance URL and a NeoRAG API key (created in the API Keys page, shown once). |
| **neokanban** | [NeoKanban](https://kanban.sponge-theory.dev) task, project and board management — plus audio transcription with speaker diarization — directly from Claude Code. On enable, enter your instance URL and an `nk_mcp_…` token (NeoKanban web UI → Settings → Integrations → MCP, shown once at creation). |
| **spt-ai** | Manage the content of your [Sponge-Theory.ai](https://sponge-theory.ai) site from Claude Code — create/edit/translate/share blog posts, products, external-SaaS entries, tiers and digital products, upload media and update site config. Static remote-HTTP plugin (no PyPI). On enable, enter your API base URL (`https://apisaas.sponge-theory.ai`) and a service API key (`spt_…`, created in your site admin → Settings → API keys, shown once). |
| **oriflux** | [Oriflux](https://oriflux.sponge-theory.dev) cookieless web + product + API analytics in Claude Code. From a product's own repository, `/oriflux:onboard` creates the project, its sources and ingest keys (with an administration key), adds the instrumentation on a branch (HTML, Vite, Next.js; FastAPI, Starlette, Express), checks the keys without recording events, then verifies the first events. Ingest keys go straight to your git-ignored env file, never through the conversation. Reading covers traffic, sessions, geography, funnels, retention, revenue, alerts, insights and API health, plus `/oriflux:projects` and `/oriflux:overview`. Static remote-HTTP plugin (no PyPI); works with cloud or self-hosted instances. On enable, enter your API base URL (`https://api.oriflux.sponge-theory.dev`) and a key from the Oriflux dashboard (shown once): `ofx_adm_…` to onboard products and read, or `ofx_read_…` to only read. |
| **rayonne** | [Rayonne](https://rayonne.sponge-theory.dev) marketing autopilot for SaaS in Claude Code — product brief, Bullseye strategy, multi-channel content with its selling kit and media, native publishing or paste-ready Mode C kits, rendered videos and their storyboard workshop, AARRR metrics (168 tools, 12 commands including `/rayonne:rayonne-status`, `/rayonne:rayonne-content` and `/rayonne:rayonne-workspaces`). From a product's own repository, `/rayonne:rayonne-from-code` sets everything up end to end (finds or creates the workspace, writes the product dossier from the code, checks the brief and facts against it, wires the product events, strategy, GEO questions, first contents) and `/rayonne:rayonne-verify` checks everything Rayonne produced against the code, then improves it. A key minted by an organisation admin drives every workspace of that organisation, and with the administration option it creates and deletes them. Requires the Business plan (API access). On enable, enter your `rk_…` API key (Réglages → Clés d'API, shown once) — or leave it empty and install it later without pasting it anywhere: copy it, then `! pbpaste | uvx rayonne-mcp login` and `/reload-plugins` (`/rayonne:rayonne-setup`); it is saved for the user, in `~/.config/rayonne/credentials.json`, never in a repository. Needs [`uv`](https://docs.astral.sh/uv/) installed — the plugin starts its MCP server from its committed lock (`uv run --locked`, rayonne-mcp 0.15.0). |
| **neodicta** | [NeoDicta for Claude Code](plugins/neodicta/README.md) and [NeoDicta for Codex](plugins/neodicta-codex/README.md) read meetings, transcripts and, with separate permission, slides on macOS. The server ships with NeoDicta. Slide tools require version 0.24.0 or later. |

## Oriflux — plugin 0.4.0, SDK 0.2.0

Le [catalogue Oriflux](ORIFLUX_RELEASE.md) regroupe l’installation Claude Code,
le bundle Claude Desktop, le SDK Python publié sur PyPI et le paquet Node
installable depuis les [releases publiques](https://github.com/ezeeFlop/claude-plugins/releases/tag/oriflux-v0.2.0).
Les réglages Codex et VS Code y sont également référencés. Les clés agents
peuvent être limitées par projet, opérations et expiration.

## Layout

```
.claude-plugin/marketplace.json   # marketplace manifest
plugins/<name>/                    # each plugin (self-contained)
```

## Spongram : Claude Code et Codex

Le plugin Claude Code conserve son chemin `plugins/spongram`. L'intégration
Codex est dans [`plugins/spongram-codex`](plugins/spongram-codex/README.md), avec
sa marketplace `.agents/plugins/marketplace.json`. Elles utilisent le cœur
`shared/spongram` : règles mémoire, contexte projet et extracteur de code-map.

Après une modification du cœur : `python3 scripts/build_spongram.py`, puis
`python3 scripts/build_spongram.py --check` et
`python3 -m unittest discover -s tests -p 'test_spongram*.py'`.
Les copies générées dans chaque plugin rendent les archives autonomes ; aucune
référence à un fichier situé hors du plugin n'est nécessaire à l'exécution.
L'extracteur partagé est une copie versionnée de `spongram_codemap` du dépôt
serveur ; mettre à jour cette copie puis régénérer les deux plugins ensemble.

Publication de Spongram : voir [SPONGRAM_RELEASE.md](SPONGRAM_RELEASE.md).
Le contrôle `python3 scripts/check_spongram_release.py` valide les deux adaptateurs
et vérifie les fichiers indexés avant publication ; il ne pousse rien lui-même.

## Rayonne pour Codex

L’adaptateur [`rayonne-codex`](plugins/rayonne-codex/README.md) est disponible
dans la marketplace `sponge-theory-codex` : 168 outils marketing Rayonne, onze
parcours métier — dont `rayonne-from-code` (tout configurer depuis le code du
produit) et `rayonne-verify` (vérifier contre le code ce que Rayonne a produit)
— et configuration sécurisée dans le trousseau macOS. Il utilise le serveur
publié `rayonne-mcp==0.15.0`.

## Codex Keychain update — 2026-10-01

Spongram Codex 0.5.2, Rayonne Codex 0.7.1 and SPT Models Codex 1.13.1 use a
stable native Keychain helper and independent encrypted entries. Update the
marketplace, reinstall the desired Codex plugins and run their setup with
`--migrate` once. See [release details](CODEX_KEYCHAIN_RELEASE.md).
The Claude plugins and their marketplace are unchanged. NeoKanban, NeoRAG,
AudiGEO, Oriflux and SPT-AI do not use these Codex Python credential readers.

## Noctra

Les plugins Claude Code et Codex, les bundles Claude Desktop et les parcours de correction sont décrits dans [NOCTRA_RELEASE.md](NOCTRA_RELEASE.md). La bêta utilise `.dev` ; le service `.ai` n’est pas encore déployé.


## Codeur Automation

[Codeur MCP 0.1.0](CODEUR_RELEASE.md) : plugins Codex et Claude Code,
[MCPB pour Claude Desktop](https://github.com/ezeeFlop/claude-plugins/releases/tag/codeur-mcp-v0.1.0),
163 opérations métier et diagnostic. Authentification par clé API révocable ;
saisie masquée dans Claude Desktop et stockage dédié au trousseau pour Codex sur macOS.

## SPT Models 1.17.0 — TRELLIS image-to-3D

Local PNG/JPG input via `image_path`, detailed gateway errors, and the same
server for Claude Code, Codex and Claude Desktop. See the
[update instructions, MCPB download and complete example](SPT_MODELS_RELEASE.md).

## Keyseal

Configurer et illustrer un produit, reprendre une application importée de Lemon Squeezy et publier des versions pour les clients. [Installation pour Claude Code et Codex](plugins/keyseal/README.md).
