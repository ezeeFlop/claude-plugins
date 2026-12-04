# Keyseal for Claude Code and Codex

Configure a product from its source repository, maintain imported Lemon Squeezy products and distribute the project's official builds through Keyseal. Both clients install the same publisher code. Python 3.11 is selected by `uv`; the server uses the Python standard library.

## Claude Code

```sh
claude plugin marketplace add ezeeFlop/claude-plugins
claude plugin install keyseal@sponge-theory
```

## Codex

```sh
codex plugin marketplace add https://github.com/ezeeFlop/claude-plugins.git
codex plugin add keyseal-codex@sponge-theory-codex
```

Start a new session in the product repository. If the marketplace is already installed, refresh its snapshot first. Use `claude plugin marketplace update sponge-theory` or `codex plugin marketplace upgrade sponge-theory-codex`.

## Authentication

Use a Keyseal API key scoped to the organization and environment, with `catalog` and `files` rights. The server reads `KEYSEAL_API_KEY` from the launching environment or the default Keyseal CLI profile at `$XDG_CONFIG_HOME/keyseal/config.toml` (default `~/.config/keyseal/config.toml`, mode 0600). `KEYSEAL_PROFILE` selects a named profile. Only the official https://keyseal.io origin receives the credential. Keep it out of source control and client applications. A configured workstation can onboard subsequent products directly from the agent.

To use an existing key for one terminal session with bash or zsh, enter it in the hidden prompt, then launch the client from that terminal.

```sh
read -rs KEYSEAL_API_KEY
export KEYSEAL_API_KEY
```

Ask the agent to run `keyseal_context` and verify the publisher and environment before any write. For example, “Set up this application in my Keyseal Test catalogue. Use the website and icon from this repository and preview the offers.” For an existing application, ask it to match the imported product ID and preserve its current licences. After a successful Test run, use a Live credential and authorize the desired changes. A paid checkout becomes available when the offer is public and its price is synchronized with the publisher's Stripe Managed Payments account.

## Tools

| Tool | Result |
| --- | --- |
| `keyseal_context` | Verified organization, environment and scoped product identifiers |
| `keyseal_product` | Preview or apply product and offer changes, with immutable identity checks, purchase URLs and public signing keys |
| `keyseal_image` | Store an official local raster image and assign the Keyseal-hosted visual to its product |
| `keyseal_release` | Hash, upload and publish verified builds with the existing buyer coverage |

When two publishers work on the same release version, finish editing its files before publishing. The plugin checks the file list, digests and download coverage immediately before and after publication. A concurrent change between those checks can be detected after the release becomes visible.

The server never returns management credentials or storage upload tickets. Existing paid licences, historic installations and checkout links can be preserved independently of catalogue enrichment.

## En français

Installez le plugin avec les commandes de votre client ci-dessus. Vérifiez l’organisation et Test ou Live avec `keyseal_context`. Dans le dépôt du produit, demandez par exemple « Prépare la fiche de cette application dans Keyseal Test avec son site et son visuel officiels. Montre-moi les offres avant publication. » Pour une application importée, indiquez son produit existant. Le plugin retrouve ses identifiants, publie les versions construites par le dépôt et restitue les clés publiques à embarquer. Les droits `catalog` et `files` suffisent pour ces opérations. [Guides de la plateforme](https://keyseal.io/fr/docs/).

Si plusieurs personnes préparent la même version, terminez les modifications du brouillon avant sa publication. Le plugin compare les fichiers, les empreintes et les droits de téléchargement avant et après la publication. Une modification simultanée peut donc être signalée une fois la version visible.

An offer can target a single major version with `update_major`. Set `usage_terms` to the French and English contractual limits when selling self-hosted software supplied without machine activation. A product accepts the publisher’s HTTPS `terms_url` and `privacy_url`, displayed before purchase. For a release labeled `spring-stable`, supply its major explicitly. Numeric releases such as `2.7.1` use their own major.

Une offre accepte `update_major` pour limiter les versions couvertes à une majeure. Pour un logiciel livré sans activation, `usage_terms` contient les limites contractuelles en français et anglais. Le produit accepte les liens HTTPS `terms_url` et `privacy_url` affichés avant achat. Indiquez la majeure d’une version nommée `spring-stable`. Une version numérique telle que `2.7.1` détermine sa propre majeure.

When publishing the same build on several channels, pass its original UTC publication day as `released_on` (`YYYY-MM-DD`). Preview returns the proposed day or the existing day. An undated draft reports `null` until publication. Apply returns the day stored by Keyseal. An already published version keeps its date.

Si une version est distribuée sur plusieurs canaux, transmettez son premier jour de publication UTC dans `released_on` (`YYYY-MM-DD`). La prévisualisation renvoie la date proposée ou existante. Un brouillon sans date renvoie `null` jusqu’à sa publication. Après application, l’outil renvoie la date enregistrée par Keyseal. Une version déjà publiée conserve sa date.
