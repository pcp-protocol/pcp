---
lang: fr
title: Portable Context Protocol
description: Un protocole ouvert et indépendant pour un contexte IA qui vous appartient. Profil, mémoire et connexions derrière une seule URL, pour tout client MCP.
---

<div align="center" markdown="1">

<img src="../assets/banner.svg" alt="PCP, le Portable Context Protocol : un contexte IA portable derrière une seule URL que vous contrôlez" width="100%">

<p>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md"><img src="https://img.shields.io/badge/spec-v0.4--rc1-C8341C?style=flat-square&labelColor=17130E" alt="Spécification v0.4, release candidate 1"></a>
  <a href="#status"><img src="https://img.shields.io/badge/status-release%20candidate-8A7F6C?style=flat-square&labelColor=17130E" alt="Release candidate, ouverte aux commentaires"></a>
  <a href="https://github.com/pcp-protocol/pcp/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/pcp-protocol/pcp/check.yml?branch=main&style=flat-square&labelColor=17130E&label=conformance%20suite" alt="Suite de conformité sur le serveur de référence"></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/built%20on-MCP%20·%20OAuth%202.1%20·%20Markdown-C8341C?style=flat-square&labelColor=17130E" alt="Construit sur MCP, OAuth 2.1 et Markdown"></a>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-6F6657?style=flat-square&labelColor=17130E" alt="Apache 2.0"></a>
</p>

<div class="pcp-lang" markdown="1">

[English](../README.md) · [Español](../es/index.md) · [Deutsch](../de/index.md) · **Français** · [日本語](../ja/index.md) · [한국어](../ko/index.md)

</div>

# Portable Context Protocol

**Un protocole ouvert pour un contexte IA qui vous appartient.**

Votre profil, votre mémoire, vos connexions, derrière une seule URL que vous contrôlez,<br>utilisables par n'importe quel assistant IA, sur n'importe quel appareil, de n'importe quel fournisseur.

[Lire la spécification](../SPEC.md) · [Suite de conformité](https://github.com/pcp-protocol/pcp/tree/main/conformance) · [Schémas](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) · [Implémentations](#implementations) · [Feuille de route](../ROADMAP.md) · [Participer](#get-involved)

*La spécification, les schémas et la suite de conformité sont en anglais. Cette page est une traduction ; en cas de différence, c'est la page anglaise qui fait foi.*

</div>

**15** outils MCP standard · **292** exigences testables · **3** types de contexte · **1** URL · **0** nouveau transport

PCP est ouvert et indépendant. Il n'appartient à aucune entreprise ni à aucun produit. Tout le monde peut l'implémenter, gratuitement, pour tout usage, sans demander la permission. Les changements sont proposés et décidés en public ; voir [`GOVERNANCE.md`](../GOVERNANCE.md).

---

## Le problème

Chaque assistant IA se construit une mémoire de vous. Chacun la garde dans son propre silo. Ce que Claude sait de vous, ChatGPT l'ignore. Ce que votre agent de code a appris la semaine dernière, l'assistant de votre téléphone ne l'a jamais vu. Et quand vous quittez un fournisseur, votre contexte reste chez lui.

L'e-mail a résolu ce problème il y a des décennies : grâce à des protocoles ouverts, vous pouvez choisir n'importe quel client et n'importe quel serveur, et passer de l'un à l'autre. **PCP fait la même chose pour le contexte IA.**

## Comment ça marche

> Ouvrez n'importe quel assistant compatible MCP. Collez l'URL de votre contexte. Choisissez ce que vous partagez sur un seul écran de consentement. L'assistant connaît désormais vos préférences et votre historique, et vous pouvez à tout moment révoquer cet accès, le contrôler ou emporter votre contexte ailleurs.

Un serveur PCP s'annonce à une URL bien connue (well-known) :

```http
GET /.well-known/pcp.json
```

```json
{
  "pcp_version": "0.4",
  "kind": "personal",
  "controller_type": "human",
  "mcp_endpoint": "https://ctx.example.com/mcp",
  "resource_metadata": "https://ctx.example.com/.well-known/oauth-protected-resource/mcp",
  "connection_types": ["notes", "mail"],
  "features": ["changes"],
  "export": true,
  "encryption": { "key_custody": "user", "readable_by": ["principals", "host_in_request"] }
}
```

Tout client MCP peut alors utiliser les outils standard (`context_brief`, `profile_get`, `memory_search`, `memory_write` et d'autres), dans la limite des scopes que vous avez accordés. Un assistant de code obtient `memory:read` ; il ne voit jamais `profile.health`, sauf si vous le décidez.

## MCP ne suffit-il pas ?

MCP est la façon dont une IA appelle un outil. N'importe quel client peut appeler les outils de n'importe quel serveur, et le modèle s'adapte au schéma qu'il trouve. PCP ne change pas cet appel. Il couvre ce que MCP laisse ouvert :

- **Déménager.** Exporter un contexte complet depuis un serveur et l'importer dans un autre, dans une archive que chacun peut vérifier (SPEC §8). MCP ne dit rien des données stockées.
- **Permissions.** Les mêmes scopes, partitions, niveaux de sensibilité et la même relecture sur chaque serveur (SPEC §5, §7) : vous pouvez donner à un agent tiers une partie de votre mémoire en sachant exactement ce qu'il peut lire.
- **Le même sens partout.** Une page de mémoire porte son type, son état de relecture et ses dates sur chaque serveur ; un agent qui connaît PCP n'a pas à réapprendre chaque outil.

MCP est la prise. PCP définit ce que signifient les données, qui peut les lire et comment elles se déplacent.

## Essayez-le en deux minutes

Lancez le serveur de référence et toute la suite de conformité contre lui, sur votre propre machine :

```bash
git clone https://github.com/pcp-protocol/pcp && cd pcp
python3 -m venv .venv && . .venv/bin/activate
pip install -r conformance/requirements.txt
conformance/run-reference.sh .venv/bin/python
```

Il démarre un petit serveur v0.4 en mémoire avec un contexte personnel, un contexte professionnel et un contexte d'équipe, vérifie les trois, puis vérifie onze versions volontairement cassées et s'attend à ce que chacune échoue. Pointez ensuite la suite sur votre propre serveur. Par défaut, elle est en lecture seule :

```bash
cd conformance
python3 -m pcp_conformance run --endpoint https://ctx.example.com/mcp
```

Python 3.10 ou plus récent. Chaque résultat indique l'identifiant de l'exigence qu'il vérifie ; un rapport se lit donc ainsi : « AUTH-25 pass, SEC-10 fail ». Consultez la [suite de conformité](https://github.com/pcp-protocol/pcp/tree/main/conformance) pour les options qui autorisent les écritures, OAuth et la vérification des archives.

## Ce que définit la spécification

PCP est une petite spécification construite entièrement sur des standards que vous utilisez déjà : [MCP](https://modelcontextprotocol.io), OAuth 2.1 et du Markdown simple. Un contexte peut appartenir à une personne (`personal`), à la vie professionnelle d'une personne (`work`) ou à un groupe de personnes et d'agents (`team`).

### 01 · Découverte

Un seul document JSON à `/.well-known/pcp.json` indique la version que parle un serveur, le type de contexte qu'il sert, l'adresse de son endpoint MCP, les fonctionnalités optionnelles qu'il utilise, les types de connexion que propose l'hébergeur et qui peut lire les données. Ce qu'une personne a relié à un contexte personnel n'y figure pas : ce sont des données personnelles. Un hébergeur peut servir plusieurs contextes ; un client est lié à un seul par autorisation. _SPEC §2_

### 02 · Autorisation et consentement

L'autorisation MCP actuelle, sur OAuth 2.1 : métadonnées de ressource protégée, enregistrement des clients, tokens liés à une audience, élévation (step-up) quand un outil a besoin d'un scope plus large, et un seul écran de consentement où la personne choisit ce qu'elle partage, catégorie par catégorie. Les organisations peuvent gérer la connexion aux contextes professionnels. _SPEC §3_

### 03 · Profil

Un `profile.core` structuré pour une personne et un `profile.team` pour une équipe, plus des espaces de noms d'extension comme `pcp.health`. Les espaces de noms sensibles ont leurs propres scopes : en accorder un n'accorde jamais les autres. _SPEC §4_

### 04 · Mémoire

Une mémoire à long terme sous forme de pages Markdown avec un en-tête YAML (frontmatter), à des chemins lisibles par une personne. Les partitions séparent les parties d'un contexte d'équipe, la relecture permet à une équipe d'approuver ce que proposent les agents, et des règles de recherche précisent ce qu'une recherche doit renvoyer. Lisible tel quel, sans aucun serveur. _SPEC §5_

### 05 · Une seule surface d'outils

Quinze outils standard, chacun avec un schéma d'entrée et de sortie, un titre et des annotations : chaque client voit la même surface sur chaque serveur.

| Lecture | Écriture | Gouvernance |
|---|---|---|
| `context_brief` · `profile_get` · `memory_search` · `memory_read` · `memory_list` · `memory_changes` · `partition_list` | `profile_update` · `memory_write` · `memory_propose` | `review_list` · `review_resolve` · `audit_list` · `export_create` · `erase_request` |

_SPEC §6 · [`tools.schema.json`](https://github.com/pcp-protocol/pcp/blob/main/schemas/0.4/tools.schema.json)_

### 06 · Scopes, délégation et audit

Une grammaire de scopes avec une hiérarchie claire et des valeurs par défaut sûres, un accès par partition pour les équipes, des agents qui agissent pour une personne en la nommant, et un journal d'accès que la personne peut lire. _SPEC §7_

### 07 · Export, import et effacement

L'export complet est obligatoire pour la conformité, dans une archive avec un manifeste vérifiable. L'import suit des règles définies pour les conflits et la garde des clés. L'effacement laisse un reçu qui ne contient jamais ce qui a été effacé. Changer d'hébergeur, c'est un export plus un import. _SPEC §8_

### 08 · Des promesses de chiffrement honnêtes

Un petit vocabulaire pour dire qui détient les clés et qui peut lire les données (`key_custody`, `readable_by`), déclaré dans la découverte et repris dans chaque archive. « Chiffré » désigne quelque chose de vérifiable, pas un argument marketing. _SPEC §2.4, §8.4_

## Principes

- **Votre contexte vous appartient.** L'export et l'import complets sont obligatoires pour la conformité. Un serveur incapable de vous rendre vos données n'est pas un serveur PCP.
- **Un consentement par catégorie, pas tout ou rien.** Les données de santé, juridiques, familiales et financières vivent dans des espaces de noms séparés, avec leurs propres scopes OAuth.
- **Une URL, n'importe quel client.** S'il parle MCP, il peut utiliser votre contexte. Pas de SDK, pas de nouveau transport.
- **Hébergez-le où vous voulez.** Votre ordinateur portable, un Raspberry Pi à côté d'un LLM local, un serveur domestique, un hébergeur. Le format d'échange est identique : changer d'hébergeur, c'est export + import.
- **Des promesses honnêtes.** Des termes comme « chiffré » et « exportable » sont définis par la spécification et vérifiables, ce ne sont pas des arguments marketing.
- **Neutre vis-à-vis des fournisseurs, par conception.** Rien dans la spécification ne peut exiger un cloud, une base de données, un fournisseur de modèles ou une entreprise en particulier. Aucune implémentation n'est privilégiée.

<a id="status"></a>

## État

**v0.4, release candidate 1 (v0.4-rc1).** La v0.4 donne des règles aux connexions : ce que révèle la découverte, des identifiants stables, une erreur pour une connexion qui a besoin de la personne, et ce qu'un hébergeur peut conserver. Elle ajoute aussi la garde des clés par partition, un flux de changements, des pages lisibles depuis d'autres partitions, des imports par référence et un sens défini pour `pcp_version`. La release candidate reste ouverte aux commentaires pendant au moins 14 jours avant d'être taguée. Les [notes de version](../docs/release-notes-0.4.md) décrivent les nouveautés, et l'[annexe C de la SPEC](../SPEC.md#appendix-c-migrating-from-v03-informative) indique ce qu'un serveur ou un client v0.3 doit changer.

La v0.3 est la version publiée, et la première sur laquelle des implémentations indépendantes peuvent s'appuyer et se tester entre elles : épinglez le tag [`v0.3`](https://github.com/pcp-protocol/pcp/tree/v0.3) pour l'utiliser. PCP n'a pas encore atteint la 1.0 : une v0.x ultérieure peut encore changer des choses, avec des notes de migration.

C'est le bon moment pour façonner le protocole. Les retours précoces changent la spécification ; les retours tardifs changent la v2.

La suite, version par version : [`ROADMAP.md`](../ROADMAP.md).

<a id="implementations"></a>

## Implémentations

Tout le monde peut construire un serveur ou un client PCP. La liste est ouverte à toute implémentation, open source ou commerciale, auto-hébergée ou hébergée, et n'est jamais une recommandation. Vous en construisez une ? Ouvrez une PR pour l'ajouter.

Aucune implémentation ne revendique encore la conformité. La [suite de conformité](https://github.com/pcp-protocol/pcp/tree/main/conformance) vérifie un serveur par rapport à chaque exigence de [`docs/conformance.md`](../docs/conformance.md), et la SPEC §10 explique comment revendiquer un profil.

| Projet | Rôle | Licence | État |
|---|---|---|---|
| [TomaTío](https://tomatio.ai) | **Implémentation de référence.** Un plugin WordPress qui donne aux équipes de personnes et d'agents IA une mémoire partagée ; sert des contextes `team`, avec export et import PCP | Open source (GPL) | Implémente les contextes `team` de la v0.3 ; v0.4 en cours ; conformité pas encore revendiquée |
| [MultiPass](https://multipass.host) | Un contexte personnel hébergé : la mémoire et le profil d'une personne, accessibles depuis n'importe quel client MCP, avec des clés que la personne détient | Commercial, hébergé | Sert des contextes `personal` v0.4 ; conformité pas encore revendiquée |
| [Refugio](https://github.com/Phantazein-apps/refugio) | Une IA locale pour Mac (Ollama) qui accède à vos propres outils via MCP | Open source (MIT) | Client PCP prévu ; il ne se connecte aujourd'hui qu'à des serveurs MCP stdio locaux, et les contextes en réseau exigent Streamable HTTP avec OAuth (SPEC §3) |

L'implémentation de référence est celle sur laquelle les mainteneurs testent la spécification en premier. C'est une implémentation comme les autres : elle ne possède pas PCP, n'a aucun poids particulier dans les décisions, et rien dans la spécification ne dépend d'elle.

### Prévu : entièrement local avec PCP + Refugio

PCP est le refuge du *contexte* ; [Refugio](https://github.com/Phantazein-apps/refugio) est le refuge du *calcul* : un LLM local qui garde vos données sur votre machine (la recherche web et un modèle cloud sont optionnels et à activer vous-même). Ensemble, ils doivent permettre une configuration entièrement souveraine. Rien de cela ne fonctionne encore de bout en bout :

- **Refugio comme client PCP.** Refugio ne se connecte qu'aux serveurs MCP qu'il lance via stdio. Un contexte accessible en réseau, par exemple un contexte hébergé, exige Streamable HTTP avec OAuth (SPEC §3.1, §3.2), que Refugio n'implémente pas encore. Avec cela, votre modèle local aurait la même mémoire et le même profil que Claude sur votre téléphone.
- **Un serveur PCP sur la même machine.** La spécification prévoit un profil localhost (SPEC §9.4), et un runtime sur votre propre appareil peut servir un contexte via stdio (SPEC §3.1) : rien ne quitterait votre appareil. Refugio n'en héberge pas encore.
- **La mémoire de Refugio comme contexte PCP.** Les backends de mémoire de Refugio (MemPalace, ou un fichier Markdown dans un dépôt GitHub privé) n'utilisent pas le format de PCP, et Refugio n'a pas encore d'export. Faire la correspondance reste à faire.

<a id="get-involved"></a>

## Participer

- **Lisez la spécification** : [`SPEC.md`](../SPEC.md). La section 11 liste les questions ouvertes.
- **Choisissez un sujet dans la feuille de route** : [`ROADMAP.md`](../ROADMAP.md) liste ce dont chaque version a besoin. Les issues marquées [`good first issue`](https://github.com/pcp-protocol/pcp/labels/good%20first%20issue) sont petites et autonomes.
- **Ouvrez une issue** : questions de conception, manques, cas d'usage que le protocole ne couvre pas.
- **Suivez le travail** : [le tableau du projet](https://github.com/orgs/pcp-protocol/projects/1) montre chaque issue de la feuille de route et son état.
- **Posez vos questions, discutez** : les questions et idées qui ne sont pas encore une issue ont leur place dans les [Discussions](https://github.com/pcp-protocol/pcp/discussions).
- **Construisez une implémentation** : un serveur, un client, un importeur, un test de conformité. Le code qui tourne pèse le plus. Ouvrez une issue pour que nous testions l'interopérabilité ensemble.
- **Hébergez-le** : si vous gérez une plateforme d'hébergement, PCP est conçu pour être proposé à côté de l'e-mail, du stockage et des sites web : un contexte par client, un export standard, aucun verrouillage. Dites-nous ce dont vous avez besoin dans la spécification.
- **Écrivez une extension** : nouveaux espaces de noms de profil et nouvelles connexions : voir [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions).
- **Renforcez-le** : [`SECURITY.md`](../SECURITY.md) a vocation à appartenir à la communauté. Les retours de terrain des personnes qui auto-hébergent sont particulièrement bienvenus.

Consultez [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md) pour savoir comment aider et [`GOVERNANCE.md`](../GOVERNANCE.md) pour savoir comment les changements sont décidés. Toutes les personnes qui participent respectent le [code de conduite](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md).

## Organisation du dépôt

| Chemin | Contenu |
|---|---|
| [`SPEC.md`](../SPEC.md) | La spécification du protocole |
| [`ROADMAP.md`](../ROADMAP.md) | Ce dont chaque version a besoin, et où aider |
| [`schemas/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) | Les schémas JSON de la v0.4 : découverte, métadonnées de ressource protégée, profils et espaces de noms d'extension, frontmatter des pages de mémoire, outils, connexions, entrées d'audit, manifeste d'export, reçus d'effacement. [`schemas/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.3) conserve les schémas de la v0.3, inchangés |
| [`examples/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.4) | Des exemples qui se valident par rapport aux schémas (ceux de `invalid/` doivent échouer). [`examples/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.3) conserve ceux de la v0.3 |
| [`scripts/validate_schemas.py`](https://github.com/pcp-protocol/pcp/blob/main/scripts/validate_schemas.py) | Vérifie chaque schéma, exemple et archive d'exemple (`pip install jsonschema pyyaml`) |
| [`conformance/`](https://github.com/pcp-protocol/pcp/tree/main/conformance) | La suite de conformité, son serveur de référence et le vérificateur d'archives |
| [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions) | Le registre des espaces de noms d'extension et le guide pour en écrire |
| [`docs/`](https://github.com/pcp-protocol/pcp/tree/main/docs) | Les exigences de conformité, les [notes de version de la v0.4](../docs/release-notes-0.4.md), les [errata](../docs/errata.md) et des guides informatifs : [connecter un client](../docs/connect-a-client.md), interopérabilité avec d'autres formats de mémoire, API de gestion, réseau, amorçage du profil, profils de style |
| [`SECURITY.md`](../SECURITY.md) | Modèle de menaces et bonnes pratiques pour l'auto-hébergement et les hébergeurs |
| [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md) | Comment aider |
| [`GOVERNANCE.md`](../GOVERNANCE.md) | Comment les changements de la spécification sont proposés et décidés |
| [`CODE_OF_CONDUCT.md`](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md) | Comment nous nous traitons les uns les autres |

## Licence

Le texte de la spécification, les schémas et les exemples sont sous licence [Apache 2.0](https://github.com/pcp-protocol/pcp/blob/main/LICENSE). Tout le monde peut implémenter PCP, gratuitement, pour tout usage. Toute implémentation qui satisfait les exigences de conformité peut dire qu'elle implémente PCP ; personne ne peut laisser entendre que le projet recommande son produit.

## Gouvernance

PCP est développé ouvertement par ses contributeurs et contributrices, dans l'organisation [`pcp-protocol`](https://github.com/pcp-protocol). Les décisions se prennent dans des issues et des pull requests publiques, sur des critères techniques. Aucune entreprise ni aucune implémentation n'a de statut particulier, et aucune n'est « l'officielle ». [`GOVERNANCE.md`](../GOVERNANCE.md) donne les détails.

---

<p align="center">
  <em>Votre contexte, derrière une seule URL que vous contrôlez.</em><br><br>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md">Spécification</a> ·
  <a href="https://github.com/pcp-protocol/pcp/tree/main/conformance">Conformité</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/ROADMAP.md">Feuille de route</a> ·
  <a href="https://pcp-protocol.github.io/pcp/">Site web</a> ·
  <a href="https://github.com/pcp-protocol/pcp/issues">Issues</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/GOVERNANCE.md">Gouvernance</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE">Apache 2.0</a>
</p>
