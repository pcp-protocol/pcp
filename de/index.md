---
lang: de
title: Portable Context Protocol
description: Ein offenes, unabhängiges Protokoll für KI-Kontext, der dir gehört. Profil, Gedächtnis und Verbindungen hinter einer URL, für jeden MCP-Client.
---

<div align="center" markdown="1">

<img src="../assets/banner.svg" alt="PCP, das Portable Context Protocol: portabler KI-Kontext hinter einer URL, die du kontrollierst" width="100%">

<p>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md"><img src="https://img.shields.io/badge/spec-v0.4--rc1-C8341C?style=flat-square&labelColor=17130E" alt="Spezifikation v0.4, Release Candidate 1"></a>
  <a href="#status"><img src="https://img.shields.io/badge/status-release%20candidate-8A7F6C?style=flat-square&labelColor=17130E" alt="Release Candidate, offen für Kommentare"></a>
  <a href="https://github.com/pcp-protocol/pcp/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/pcp-protocol/pcp/check.yml?branch=main&style=flat-square&labelColor=17130E&label=conformance%20suite" alt="Konformitätstests auf dem Referenzserver"></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/built%20on-MCP%20·%20OAuth%202.1%20·%20Markdown-C8341C?style=flat-square&labelColor=17130E" alt="Basiert auf MCP, OAuth 2.1 und Markdown"></a>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-6F6657?style=flat-square&labelColor=17130E" alt="Apache 2.0"></a>
</p>

<div class="pcp-lang" markdown="1">

[English](../README.md) · [Español](../es/index.md) · **Deutsch** · [Français](../fr/index.md) · [日本語](../ja/index.md) · [한국어](../ko/index.md)

</div>

# Portable Context Protocol

**Ein offenes Protokoll für KI-Kontext, der dir gehört.**

Dein Profil, dein Gedächtnis, deine Verbindungen, hinter einer URL, die du kontrollierst,<br>nutzbar von jedem KI-Assistenten, auf jedem Gerät, von jedem Anbieter.

[Spezifikation lesen](../SPEC.md) · [Konformitätstests](https://github.com/pcp-protocol/pcp/tree/main/conformance) · [Schemas](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) · [Implementierungen](#implementations) · [Roadmap](../ROADMAP.md) · [Mitmachen](#get-involved)

*Spezifikation, Schemas und Konformitätstests sind auf Englisch. Diese Seite ist eine Übersetzung; wenn sie von der englischen Seite abweicht, gilt die englische.*

</div>

**15** Standard-MCP-Tools · **292** prüfbare Anforderungen · **3** Kontextarten · **1** URL · **0** neue Transporte

PCP ist offen und unabhängig. Es gehört keiner Firma und keinem Produkt. Jeder darf es implementieren, kostenlos, für jeden Zweck, ohne zu fragen. Änderungen werden öffentlich vorgeschlagen und entschieden; siehe [`GOVERNANCE.md`](../GOVERNANCE.md).

---

## Das Problem

Jeder KI-Assistent baut sich ein Gedächtnis über dich auf. Jeder hält es in seinem eigenen Silo. Was Claude über dich weiß, weiß ChatGPT nicht. Was dein Coding-Agent letzte Woche gelernt hat, hat der Assistent auf deinem Handy nie gesehen. Und wenn du den Anbieter wechselst, bleibt dein Kontext zurück.

E-Mail hat das vor Jahrzehnten gelöst: Dank offener Protokolle kannst du jeden Client und jeden Server wählen und zwischen ihnen wechseln. **PCP macht dasselbe für KI-Kontext.**

## So funktioniert es

> Öffne einen beliebigen Assistenten mit MCP-Unterstützung. Füge deine Kontext-URL ein. Wähle auf einem einzigen Zustimmungsbildschirm aus, was du teilen willst. Der Assistent kennt jetzt deine Vorlieben und deinen Verlauf, und du kannst den Zugriff jederzeit widerrufen, prüfen oder woandershin mitnehmen.

Ein PCP-Server meldet sich unter einer Well-known-URL:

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

Danach kann jeder MCP-Client die Standard-Tools nutzen (`context_brief`, `profile_get`, `memory_search`, `memory_write` und weitere), beschränkt auf die Scopes, die du freigegeben hast. Ein Coding-Assistent bekommt `memory:read`; `profile.health` sieht er nie, außer du erlaubst es.

## Reicht MCP nicht?

MCP regelt, wie eine KI ein Tool aufruft. Jeder Client kann die Tools jedes Servers aufrufen, und das Modell passt sich an das Schema an, das es vorfindet. PCP ändert an diesem Aufruf nichts. Es deckt ab, was MCP offenlässt:

- **Umziehen.** Einen ganzen Kontext von einem Server exportieren und in einen anderen importieren, in einem Archiv, das jeder prüfen kann (SPEC §8). MCP sagt nichts über die gespeicherten Daten.
- **Berechtigungen.** Dieselben Scopes, Partitionen, Sensibilitätsstufen und Reviews auf jedem Server (SPEC §5, §7). So kannst du einem fremden Agenten einen Teil deines Gedächtnisses geben und weißt genau, was er lesen kann.
- **Überall dieselbe Bedeutung.** Eine Gedächtnisseite trägt auf jedem Server ihren Typ, ihren Review-Status und ihre Daten. Ein Agent, der PCP kennt, muss nicht jedes Tool neu lernen.

MCP ist der Stecker. PCP legt fest, was die Daten bedeuten, wer sie lesen darf und wie sie umziehen.

## In zwei Minuten ausprobieren

Starte den Referenzserver und lass die komplette Konformitäts-Testsuite dagegen laufen, auf deinem eigenen Rechner:

```bash
git clone https://github.com/pcp-protocol/pcp && cd pcp
python3 -m venv .venv && . .venv/bin/activate
pip install -r conformance/requirements.txt
conformance/run-reference.sh .venv/bin/python
```

Das startet einen kleinen v0.4-Server im Arbeitsspeicher mit einem persönlichen, einem beruflichen und einem Team-Kontext und prüft alle drei. Danach prüft es elf absichtlich kaputte Builds und erwartet, dass jeder davon durchfällt. Anschließend richtest du die Suite auf deinen eigenen Server. Standardmäßig liest sie nur:

```bash
cd conformance
python3 -m pcp_conformance run --endpoint https://ctx.example.com/mcp
```

Python 3.10 oder neuer. Jedes Ergebnis nennt die ID der geprüften Anforderung, ein Bericht liest sich also wie "AUTH-25 pass, SEC-10 fail". Die Optionen für Schreibzugriffe, OAuth und Archivprüfungen findest du bei den [Konformitätstests](https://github.com/pcp-protocol/pcp/tree/main/conformance).

## Was die Spezifikation festlegt

PCP ist eine kleine Spezifikation, die ganz auf Standards aufbaut, die du schon nutzt: [MCP](https://modelcontextprotocol.io), OAuth 2.1 und einfaches Markdown. Ein Kontext kann einer Person gehören (`personal`), dem Berufsleben einer Person (`work`) oder einer Gruppe aus Menschen und Agenten (`team`).

### 01 · Discovery

Ein JSON-Dokument unter `/.well-known/pcp.json` sagt, welche Version ein Server spricht, welche Art von Kontext er bereitstellt, wo sein MCP-Endpoint liegt, welche optionalen Features er nutzt, welche Verbindungstypen der Host anbietet und wer die Daten lesen kann. Was eine Person mit einem persönlichen Kontext verbunden hat, steht nicht darin: Das sind personenbezogene Daten. Ein Host kann viele Kontexte bereitstellen; ein Client ist pro Freigabe an genau einen gebunden. _SPEC §2_

### 02 · Autorisierung und Zustimmung

Aktuelle MCP-Autorisierung auf Basis von OAuth 2.1: Protected Resource Metadata, Client-Registrierung, an die Zielgruppe gebundene Tokens, Step-up, wenn ein Tool mehr Scope braucht, und ein einziger Zustimmungsbildschirm, auf dem die Person Kategorie für Kategorie auswählt, was sie teilt. Organisationen können die Anmeldung für berufliche Kontexte verwalten. _SPEC §3_

### 03 · Profil

Ein strukturiertes `profile.core` für eine Person und `profile.team` für ein Team, dazu Erweiterungs-Namespaces wie `pcp.health`. Sensible Namespaces haben eigene Scopes, wer einen freigibt, gibt also nie die anderen mit frei. _SPEC §4_

### 04 · Gedächtnis

Langzeitgedächtnis als Markdown-Seiten mit YAML-Frontmatter, unter Pfaden, die ein Mensch lesen kann. Partitionen trennen Teile eines Team-Kontexts voneinander, Reviews lassen ein Team freigeben, was Agenten vorschlagen, und Abrufregeln legen fest, was eine Suche liefern muss. Auch ohne Server lesbar. _SPEC §5_

### 05 · Eine einheitliche Tool-Oberfläche

Fünfzehn Standard-Tools, jedes mit Ein- und Ausgabeschema, Titel und Annotationen. So sieht jeder Client auf jedem Server dieselbe Oberfläche.

| Lesen | Schreiben | Verwalten |
|---|---|---|
| `context_brief` · `profile_get` · `memory_search` · `memory_read` · `memory_list` · `memory_changes` · `partition_list` | `profile_update` · `memory_write` · `memory_propose` | `review_list` · `review_resolve` · `audit_list` · `export_create` · `erase_request` |

_SPEC §6 · [`tools.schema.json`](https://github.com/pcp-protocol/pcp/blob/main/schemas/0.4/tools.schema.json)_

### 06 · Scopes, Delegation und Audit

Eine Scope-Grammatik mit klarer Hierarchie und sicheren Standardwerten, Partitionszugriff für Teams, Agenten, die im Namen einer Person handeln und diese Person dabei nennen, und ein Zugriffsprotokoll, das die Person lesen kann. _SPEC §7_

### 07 · Export, Import und Löschung

Ein vollständiger Export ist Pflicht für die Konformität, als Archiv mit prüfbarem Manifest. Für den Import gibt es feste Regeln bei Konflikten und zur Schlüsselverwahrung. Eine Löschung hinterlässt eine Quittung, die nie enthält, was gelöscht wurde. Den Host wechseln heißt: exportieren und importieren. _SPEC §8_

### 08 · Ehrliche Angaben zur Verschlüsselung

Ein kleines Vokabular dafür, wer die Schlüssel hält und wer die Daten lesen kann (`key_custody`, `readable_by`), angegeben in der Discovery und in jedes Archiv übernommen. "Verschlüsselt" bedeutet etwas Prüfbares, kein Werbewort. _SPEC §2.4, §8.4_

## Grundsätze

- **Dein Kontext gehört dir.** Vollständiger Export und Import sind Pflicht für die Konformität. Ein Server, der dir deine Daten nicht zurückgeben kann, ist kein PCP-Server.
- **Zustimmung nach Kategorie, nicht alles oder nichts.** Gesundheits-, Rechts-, Familien- und Finanzdaten liegen in getrennten Namespaces mit eigenen OAuth-Scopes.
- **Eine URL, jeder Client.** Wenn er MCP spricht, kann er deinen Kontext nutzen. Kein SDK, kein neuer Transport.
- **Läuft überall.** Dein Laptop, ein Raspberry Pi neben einem lokalen LLM, ein Heimserver, ein Hosting-Anbieter. Das Übertragungsformat ist identisch, ein Hostwechsel ist also Export + Import.
- **Ehrliche Angaben.** Begriffe wie "verschlüsselt" und "exportierbar" sind in der Spezifikation definiert und prüfbar, kein Marketing.
- **Herstellerneutral von Grund auf.** Nichts in der Spezifikation darf eine bestimmte Cloud, Datenbank, einen bestimmten Modellanbieter oder eine bestimmte Firma voraussetzen. Keine Implementierung wird bevorzugt.

<a id="status"></a>

## Status

**v0.4, Release Candidate 1 (v0.4-rc1).** v0.4 gibt Verbindungen ihre Regeln: was die Discovery preisgibt, stabile IDs, einen Fehler für eine Verbindung, die die Person braucht, und was ein Host aufbewahren darf. Dazu kommen Schlüsselverwahrung pro Partition, ein Änderungs-Feed, Seiten, die weitere Partitionen lesen können, Referenzimporte und eine festgelegte Bedeutung für `pcp_version`. Der Kandidat ist mindestens 14 Tage lang offen für Kommentare, bevor er getaggt wird. Die [Release Notes](../docs/release-notes-0.4.md) sagen, was neu ist, und [SPEC Anhang C](../SPEC.md#appendix-c-migrating-from-v03-informative) sagt, was ein v0.3-Server oder -Client ändern muss.

v0.3 ist die veröffentlichte Version und die erste, gegen die unabhängige Implementierungen bauen und sich gegenseitig testen können: Pinne dafür den Tag [`v0.3`](https://github.com/pcp-protocol/pcp/tree/v0.3). PCP ist noch vor 1.0, eine spätere v0.x kann also noch Dinge ändern, mit Migrationshinweisen.

Jetzt ist der richtige Zeitpunkt, das Protokoll mitzugestalten. Frühes Feedback ändert die Spezifikation; spätes Feedback ändert v2.

Was als Nächstes kommt, Version für Version: [`ROADMAP.md`](../ROADMAP.md).

<a id="implementations"></a>

## Implementierungen

Jeder kann einen PCP-Server oder -Client bauen. Die Liste steht jeder Implementierung offen, ob Open Source oder kommerziell, selbst gehostet oder gehostet, und ist nie eine Empfehlung. Du baust eine? Öffne einen PR, um sie einzutragen.

Noch keine Implementierung beansprucht Konformität. Die [Konformitätstests](https://github.com/pcp-protocol/pcp/tree/main/conformance) prüfen einen Server gegen jede Anforderung in [`docs/conformance.md`](../docs/conformance.md), und SPEC §10 sagt, wie man ein Profil beansprucht.

| Projekt | Rolle | Lizenz | Status |
|---|---|---|---|
| [TomaTío](https://tomatio.ai) | **Referenzimplementierung.** Ein WordPress-Plugin, das Teams aus Menschen und KI-Agenten ein gemeinsames Gedächtnis gibt; stellt `team`-Kontexte bereit, mit PCP-Export und -Import | Open Source (GPL) | Implementiert `team`-Kontexte nach v0.3; v0.4 in Arbeit; Konformität noch nicht beansprucht |
| [MultiPass](https://multipass.host) | Ein gehosteter persönlicher Kontext: Gedächtnis und Profil einer Person, erreichbar von jedem MCP-Client, mit Schlüsseln, die die Person selbst hält | Kommerziell, gehostet | Stellt `personal`-Kontexte nach v0.4 bereit; Konformität noch nicht beansprucht |
| [Refugio](https://github.com/Phantazein-apps/refugio) | Eine lokale KI für den Mac (Ollama), die über MCP deine eigenen Tools erreicht | Open Source (MIT) | PCP-Client geplant; verbindet sich heute nur mit lokalen stdio-MCP-Servern, und Kontexte im Netz brauchen Streamable HTTP mit OAuth (SPEC §3) |

Die Referenzimplementierung ist die, gegen die die Maintainer die Spezifikation zuerst testen. Sie ist eine Implementierung wie jede andere: Ihr gehört PCP nicht, sie hat bei Entscheidungen keine Sonderstellung, und nichts in der Spezifikation hängt von ihr ab.

### Geplant: komplett lokal mit PCP + Refugio

PCP ist die Zuflucht für den *Kontext*; [Refugio](https://github.com/Phantazein-apps/refugio) ist die Zuflucht für die *Rechenleistung*: ein lokales LLM, das deine Daten auf deinem Rechner hält (Websuche und ein Cloud-Modell sind optional). Zusammen sollen sie ein vollständig souveränes Setup ergeben. Durchgängig funktioniert davon noch nichts:

- **Refugio als PCP-Client.** Refugio verbindet sich nur mit MCP-Servern, die es selbst über stdio startet. Ein Kontext, der über das Netz erreichbar ist, etwa ein gehosteter, braucht Streamable HTTP mit OAuth (SPEC §3.1, §3.2), und das implementiert Refugio noch nicht. Damit bekäme dein lokales Modell dasselbe Gedächtnis und Profil wie Claude auf deinem Handy.
- **Ein PCP-Server auf demselben Rechner.** Die Spezifikation hat ein Localhost-Profil (SPEC §9.4), und eine Laufzeitumgebung auf deinem eigenen Gerät darf einen Kontext über stdio bereitstellen (SPEC §3.1), sodass nichts dein Gerät verlassen würde. Refugio stellt noch keinen bereit.
- **Refugios Gedächtnis als PCP-Kontext.** Refugios Gedächtnis-Backends (MemPalace oder eine Markdown-Datei in einem privaten GitHub-Repository) nutzen nicht das Format von PCP, und Refugio hat noch keinen Export. Die Zuordnung ist offene Arbeit.

<a id="get-involved"></a>

## Mitmachen

- **Lies die Spezifikation**: [`SPEC.md`](../SPEC.md). Abschnitt 11 listet offene Fragen.
- **Such dir etwas aus der Roadmap aus**: [`ROADMAP.md`](../ROADMAP.md) listet, was jede Version braucht. Issues mit dem Label [`good first issue`](https://github.com/pcp-protocol/pcp/labels/good%20first%20issue) sind klein und in sich abgeschlossen.
- **Eröffne ein Issue**: Designfragen, Lücken, Dinge, die nicht zu deinem Anwendungsfall passen.
- **Verfolge die Arbeit**: [Das Projektboard](https://github.com/orgs/pcp-protocol/projects/1) zeigt jedes Roadmap-Issue und seinen Status.
- **Frag oder diskutiere mit**: Fragen und Ideen, die noch kein Issue sind, gehören in die [Discussions](https://github.com/pcp-protocol/pcp/discussions).
- **Bau eine Implementierung**: einen Server, einen Client, einen Importer, einen Konformitätstest. Laufender Code hat das meiste Gewicht. Eröffne ein Issue, damit wir die Interoperabilität gemeinsam testen können.
- **Biete es als Hosting an**: Wenn du eine Hosting-Plattform betreibst: PCP ist dafür gedacht, neben E-Mail, Speicher und Websites angeboten zu werden. Ein Kontext pro Kunde, Standard-Export, kein Lock-in. Wir wollen hören, was du von der Spezifikation brauchst.
- **Schreib eine Erweiterung**: neue Profil-Namespaces und Verbindungen: siehe [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions).
- **Mach es robuster**: [`SECURITY.md`](../SECURITY.md) soll der Community gehören. Erfahrungsberichte von Self-Hostern sind besonders willkommen.

Wie du helfen kannst, steht in [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md), wie Änderungen entschieden werden, in [`GOVERNANCE.md`](../GOVERNANCE.md). Alle, die mitmachen, halten sich an den [Verhaltenskodex](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md).

## Aufbau des Repositorys

| Pfad | Inhalt |
|---|---|
| [`SPEC.md`](../SPEC.md) | Die Protokollspezifikation |
| [`ROADMAP.md`](../ROADMAP.md) | Was jede Version braucht und wo du helfen kannst |
| [`schemas/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) | JSON-Schemas für v0.4: Discovery, Protected Resource Metadata, Profile und Erweiterungs-Namespaces, Frontmatter von Gedächtnisseiten, Tools, Verbindungen, Audit-Einträge, Export-Manifest, Löschquittungen. [`schemas/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.3) enthält die Schemas von v0.3, unverändert |
| [`examples/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.4) | Beispiele, die gegen die Schemas validieren (die unter `invalid/` müssen durchfallen). [`examples/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.3) enthält die von v0.3 |
| [`scripts/validate_schemas.py`](https://github.com/pcp-protocol/pcp/blob/main/scripts/validate_schemas.py) | Prüft jedes Schema, jedes Beispiel und jedes Beispielarchiv (`pip install jsonschema pyyaml`) |
| [`conformance/`](https://github.com/pcp-protocol/pcp/tree/main/conformance) | Die Konformitäts-Testsuite, ihr Referenzserver und der Archivprüfer |
| [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions) | Verzeichnis der Erweiterungs-Namespaces und Anleitung zum Schreiben |
| [`docs/`](https://github.com/pcp-protocol/pcp/tree/main/docs) | Die Konformitätsanforderungen, die [Release Notes für v0.4](../docs/release-notes-0.4.md), die [Errata](../docs/errata.md) und informative Anleitungen: [einen Client verbinden](../docs/connect-a-client.md), Interoperabilität mit anderen Gedächtnisformaten, Management-API, Netzwerk, Profil-Bootstrap, Stilprofile |
| [`SECURITY.md`](../SECURITY.md) | Bedrohungsmodell und Best Practices für Self-Hoster und Hosts |
| [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md) | Wie du helfen kannst |
| [`GOVERNANCE.md`](../GOVERNANCE.md) | Wie Änderungen an der Spezifikation vorgeschlagen und entschieden werden |
| [`CODE_OF_CONDUCT.md`](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md) | Wie wir miteinander umgehen |

## Lizenz

Spezifikationstext, Schemas und Beispiele stehen unter der Lizenz [Apache 2.0](https://github.com/pcp-protocol/pcp/blob/main/LICENSE). Jeder darf PCP implementieren, kostenlos, für jeden Zweck. Jede Implementierung, die die Konformitätsanforderungen erfüllt, darf sagen, dass sie PCP implementiert; niemand darf den Eindruck erwecken, das Projekt empfehle sein Produkt.

## Governance

PCP wird offen von seinen Mitwirkenden entwickelt, in der Organisation [`pcp-protocol`](https://github.com/pcp-protocol). Entscheidungen fallen in öffentlichen Issues und Pull Requests, nach technischen Argumenten. Keine Firma und keine Implementierung hat eine Sonderstellung, und keine ist die "offizielle". Die Details stehen in [`GOVERNANCE.md`](../GOVERNANCE.md).

---

<p align="center">
  <em>Dein Kontext, hinter einer URL, die du kontrollierst.</em><br><br>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md">Spezifikation</a> ·
  <a href="https://github.com/pcp-protocol/pcp/tree/main/conformance">Konformität</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/ROADMAP.md">Roadmap</a> ·
  <a href="https://pcp-protocol.github.io/pcp/">Website</a> ·
  <a href="https://github.com/pcp-protocol/pcp/issues">Issues</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/GOVERNANCE.md">Governance</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE">Apache 2.0</a>
</p>
