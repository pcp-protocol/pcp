---
lang: es
title: Portable Context Protocol
description: Un protocolo abierto e independiente para el contexto de IA que es tuyo. Perfil, memoria y conexiones detrás de una sola URL, para cualquier cliente MCP.
---

<div align="center" markdown="1">

<img src="../assets/banner.svg" alt="PCP, el Portable Context Protocol: contexto de IA portátil detrás de una URL que tú controlas" width="100%">

<p>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md"><img src="https://img.shields.io/badge/spec-v0.4--rc1-C8341C?style=flat-square&labelColor=17130E" alt="Especificación v0.4, versión candidata 1"></a>
  <a href="#status"><img src="https://img.shields.io/badge/status-release%20candidate-8A7F6C?style=flat-square&labelColor=17130E" alt="Versión candidata, abierta a comentarios"></a>
  <a href="https://github.com/pcp-protocol/pcp/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/pcp-protocol/pcp/check.yml?branch=main&style=flat-square&labelColor=17130E&label=conformance%20suite" alt="Suite de conformidad sobre el servidor de referencia"></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/built%20on-MCP%20·%20OAuth%202.1%20·%20Markdown-C8341C?style=flat-square&labelColor=17130E" alt="Basado en MCP, OAuth 2.1 y Markdown"></a>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-6F6657?style=flat-square&labelColor=17130E" alt="Apache 2.0"></a>
</p>

<div class="pcp-lang" markdown="1">

[English](../README.md) · **Español** · [Deutsch](../de/index.md) · [Français](../fr/index.md) · [日本語](../ja/index.md) · [한국어](../ko/index.md)

</div>

# Portable Context Protocol

**Un protocolo abierto para el contexto de IA que es tuyo.**

Tu perfil, tu memoria y tus conexiones, detrás de una URL que tú controlas,<br>para cualquier asistente de IA, en cualquier dispositivo y de cualquier proveedor.

[Lee la especificación](../SPEC.md) · [Suite de conformidad](https://github.com/pcp-protocol/pcp/tree/main/conformance) · [Esquemas](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) · [Implementaciones](#implementations) · [Hoja de ruta](../ROADMAP.md) · [Participa](#get-involved)

*La especificación, los esquemas y la suite de conformidad están en inglés. Esta página es una traducción; si difiere de la página en inglés, vale la página en inglés.*

</div>

**15** herramientas MCP estándar · **292** requisitos verificables · **3** tipos de contexto · **1** URL · **0** transportes nuevos

PCP es abierto e independiente. No pertenece a ninguna empresa ni a ningún producto. Cualquiera puede implementarlo, gratis, para cualquier fin y sin pedir permiso. Los cambios se proponen y se deciden en público; consulta [`GOVERNANCE.md`](../GOVERNANCE.md).

---

## El problema

Cada asistente de IA está construyendo una memoria sobre ti. Y cada uno la guarda en su propio silo. Lo que Claude sabe de ti, ChatGPT no lo sabe. Lo que tu agente de programación aprendió la semana pasada, el asistente de tu móvil no lo ha visto nunca. Y cuando cambias de proveedor, tu contexto se queda atrás.

El correo electrónico resolvió esto hace décadas: gracias a protocolos abiertos puedes elegir cualquier cliente y cualquier servidor, y pasar de uno a otro. **PCP hace lo mismo con el contexto de IA.**

## Cómo funciona

> Abre cualquier asistente compatible con MCP. Pega la URL de tu contexto. Elige qué compartir en una sola pantalla de consentimiento. El asistente ya conoce tus preferencias y tu historial, y tú puedes revocar el acceso, auditarlo o llevártelo a otro sitio cuando quieras.

Un servidor PCP se anuncia en una URL conocida (well-known):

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

A partir de ahí, cualquier cliente MCP puede usar las herramientas estándar (`context_brief`, `profile_get`, `memory_search`, `memory_write` y más), limitadas a los scopes (permisos) que hayas concedido. Un asistente de programación recibe `memory:read`; nunca ve `profile.health` salvo que tú lo autorices.

## ¿No basta con MCP?

MCP es la forma en que una IA llama a una herramienta. Cualquier cliente puede llamar a las herramientas de cualquier servidor, y el modelo se adapta al esquema que encuentre. PCP no cambia esa llamada. Cubre lo que MCP deja abierto:

- **Mudarte.** Exporta un contexto completo de un servidor e impórtalo en otro, en un archivo que cualquiera puede verificar (SPEC §8). MCP no dice nada sobre los datos en reposo.
- **Permisos.** Los mismos scopes, particiones, niveles de sensibilidad y revisión en todos los servidores (SPEC §5, §7), para que puedas dar a un agente de terceros una parte de tu memoria y saber exactamente qué puede leer.
- **El mismo significado en todas partes.** Una página de memoria lleva su tipo, su estado de revisión y sus fechas en cualquier servidor, así que un agente que conoce PCP no tiene que volver a aprender cada herramienta.

MCP es el enchufe. PCP define qué significan los datos, quién puede leerlos y cómo se mueven.

## Pruébalo en dos minutos

Ejecuta el servidor de referencia y la suite de conformidad completa contra él, en tu propia máquina:

```bash
git clone https://github.com/pcp-protocol/pcp && cd pcp
python3 -m venv .venv && . .venv/bin/activate
pip install -r conformance/requirements.txt
conformance/run-reference.sh .venv/bin/python
```

Arranca un pequeño servidor v0.4 en memoria con un contexto personal, uno de trabajo y uno de equipo, y comprueba los tres. Después comprueba once builds rotas a propósito y espera que cada una falle. Luego apunta la suite a tu propio servidor. Por defecto es de solo lectura:

```bash
cd conformance
python3 -m pcp_conformance run --endpoint https://ctx.example.com/mcp
```

Necesitas Python 3.10 o posterior. Cada resultado indica el id del requisito que comprueba, así que un informe se lee como "AUTH-25 pass, SEC-10 fail". Consulta la [suite de conformidad](https://github.com/pcp-protocol/pcp/tree/main/conformance) para ver las opciones que permiten escrituras, OAuth y comprobaciones de archivos.

## Qué define la especificación

PCP es una especificación pequeña, construida por completo sobre estándares que ya usas: [MCP](https://modelcontextprotocol.io), OAuth 2.1 y Markdown sin más. Un contexto puede pertenecer a una persona (`personal`), a la vida laboral de una persona (`work`) o a un grupo de personas y agentes (`team`).

### 01 · Descubrimiento

Un único documento JSON en `/.well-known/pcp.json` indica qué versión habla un servidor, qué tipo de contexto sirve, dónde está su endpoint MCP, qué funciones opcionales usa, qué tipos de conexión ofrece el host y quién puede leer los datos. Lo que una persona tiene vinculado a un contexto personal no aparece ahí: son datos personales. Un host puede servir muchos contextos; un cliente queda ligado a uno por cada autorización. _SPEC §2_

### 02 · Autorización y consentimiento

La autorización actual de MCP sobre OAuth 2.1: metadatos del recurso protegido, registro de clientes, tokens ligados a su audiencia, step-up cuando una herramienta necesita más scope y una sola pantalla de consentimiento donde la persona elige qué compartir, categoría por categoría. Las organizaciones pueden gestionar el inicio de sesión en los contextos de trabajo. _SPEC §3_

### 03 · Perfil

Un `profile.core` estructurado para una persona y un `profile.team` para un equipo, más espacios de nombres de extensión como `pcp.health`. Los espacios de nombres sensibles tienen sus propios scopes, así que conceder uno nunca concede los demás. _SPEC §4_

### 04 · Memoria

Memoria a largo plazo en forma de páginas Markdown con frontmatter YAML, en rutas que una persona puede leer. Las particiones mantienen separadas partes de un contexto de equipo, la revisión permite que un equipo apruebe lo que proponen los agentes y las reglas de recuperación dicen qué debe devolver una búsqueda. Se puede leer por sí sola, sin ningún servidor. _SPEC §5_

### 05 · Una sola superficie de herramientas

Quince herramientas estándar, cada una con un esquema de entrada y de salida, un título y anotaciones, para que todos los clientes vean la misma superficie en cualquier servidor.

| Lectura | Escritura | Gobierno |
|---|---|---|
| `context_brief` · `profile_get` · `memory_search` · `memory_read` · `memory_list` · `memory_changes` · `partition_list` | `profile_update` · `memory_write` · `memory_propose` | `review_list` · `review_resolve` · `audit_list` · `export_create` · `erase_request` |

_SPEC §6 · [`tools.schema.json`](https://github.com/pcp-protocol/pcp/blob/main/schemas/0.4/tools.schema.json)_

### 06 · Scopes, delegación y auditoría

Una gramática de scopes con una jerarquía clara y valores por defecto seguros, acceso por particiones para equipos, agentes que actúan en nombre de una persona dejando constancia de quién es, y un registro de accesos que la persona puede leer. _SPEC §7_

### 07 · Exportación, importación y borrado

La exportación completa es obligatoria para la conformidad, en un archivo con un manifiesto verificable. La importación tiene reglas definidas para conflictos y custodia. El borrado deja un comprobante que nunca contiene lo borrado. Cambiar de host es exportar e importar. _SPEC §8_

### 08 · Afirmaciones honestas sobre el cifrado

Un vocabulario pequeño para decir quién tiene las claves y quién puede leer los datos (`key_custody`, `readable_by`), declarado en el descubrimiento e incluido en cada archivo. "Cifrado" significa algo verificable, no es una palabra de marketing. _SPEC §2.4, §8.4_

## Principios

- **Tu contexto es tuyo.** La exportación y la importación completas son obligatorias para la conformidad. Un servidor que no puede devolverte tus datos no es un servidor PCP.
- **Consentimiento por categorías, no todo o nada.** Los datos de salud, legales, familiares y financieros viven en espacios de nombres separados, con sus propios scopes de OAuth.
- **Una URL, cualquier cliente.** Si habla MCP, puede usar tu contexto. Sin SDK y sin transporte nuevo.
- **Ejecútalo donde quieras.** Tu portátil, una Raspberry Pi junto a un LLM local, un servidor en casa, un proveedor de hosting. El formato de transmisión es idéntico, así que cambiar de host es exportar + importar.
- **Afirmaciones honestas.** Términos como "cifrado" y "exportable" los define la especificación y se pueden verificar; no son marketing.
- **Neutral respecto a proveedores por diseño.** Nada en la especificación puede exigir una nube, una base de datos, un proveedor de modelos o una empresa concretos. Ninguna implementación tiene privilegios.

<a id="status"></a>
## Estado

**v0.4, versión candidata 1 (v0.4-rc1).** v0.4 da reglas a las conexiones: qué revela el descubrimiento, ids estables, un error para una conexión que necesita a la persona y qué puede conservar un host. También añade custodia de claves por partición, un feed de cambios, páginas que otras particiones pueden leer, importaciones por referencia y un significado definido para `pcp_version`. La versión candidata está abierta a comentarios durante al menos 14 días antes de etiquetarse. Las [notas de la versión](../docs/release-notes-0.4.md) explican las novedades, y el [Apéndice C de la SPEC](../SPEC.md#appendix-c-migrating-from-v03-informative) explica qué cambia un servidor o cliente v0.3.

v0.3 es la versión publicada, y la primera con la que las implementaciones independientes pueden construir y probarse entre sí: fija la etiqueta [`v0.3`](https://github.com/pcp-protocol/pcp/tree/v0.3) para usarla. PCP aún no ha llegado a la 1.0, así que una v0.x posterior todavía puede cambiar cosas, con notas de migración.

Este es el momento de dar forma al protocolo. Los comentarios tempranos cambian la especificación; los tardíos cambian la v2.

Lo que viene, versión a versión: [`ROADMAP.md`](../ROADMAP.md).

<a id="implementations"></a>
## Implementaciones

Cualquiera puede construir un servidor o un cliente PCP. La lista está abierta a todas las implementaciones, de código abierto o comerciales, autoalojadas o alojadas, y nunca supone un respaldo. ¿Estás construyendo una? Abre un PR para añadirla.

Ninguna implementación declara todavía conformidad. La [suite de conformidad](https://github.com/pcp-protocol/pcp/tree/main/conformance) comprueba un servidor frente a cada requisito de [`docs/conformance.md`](../docs/conformance.md), y SPEC §10 explica cómo declarar un perfil.

| Proyecto | Papel | Licencia | Estado |
|---|---|---|---|
| [TomaTío](https://tomatio.ai) | **Implementación de referencia.** Un plugin de WordPress que da a equipos de personas y agentes de IA una memoria compartida; sirve contextos `team`, con exportación e importación PCP | Código abierto (GPL) | Implementa los contextos `team` de v0.3; v0.4 en curso; aún no declara conformidad |
| [MultiPass](https://multipass.host) | Un contexto personal alojado: la memoria y el perfil de una persona, accesibles desde cualquier cliente MCP, con claves que guarda la propia persona | Comercial, alojado | Sirve contextos `personal` de v0.4; aún no declara conformidad |
| [Refugio](https://github.com/Phantazein-apps/refugio) | Una IA local para Mac (Ollama) que accede a tus propias herramientas mediante MCP | Código abierto (MIT) | Cliente PCP previsto; hoy solo se conecta a servidores MCP locales por stdio, y los contextos en red necesitan Streamable HTTP con OAuth (SPEC §3) |

La implementación de referencia es aquella contra la que los mantenedores prueban primero la especificación. Es una implementación como cualquier otra: no es dueña de PCP, no tiene un peso especial en las decisiones y nada en la especificación depende de ella.

### Previsto: todo en local con PCP + Refugio

PCP es el refugio del *contexto*; [Refugio](https://github.com/Phantazein-apps/refugio) es el refugio del *cómputo*: un LLM local que mantiene tus datos en tu máquina (la búsqueda web y un modelo en la nube son opcionales). Juntos están pensados para formar un entorno totalmente soberano. Nada de esto funciona aún de principio a fin:

- **Refugio como cliente PCP.** Refugio solo se conecta a servidores MCP que lanza por stdio. Un contexto accesible por red, como uno alojado, necesita Streamable HTTP con OAuth (SPEC §3.1, §3.2), que Refugio todavía no implementa. Con eso, tu modelo local tendría la misma memoria y el mismo perfil que Claude en tu móvil.
- **Un servidor PCP en la misma máquina.** La especificación tiene un perfil localhost (SPEC §9.4), y un runtime en tu propio dispositivo puede servir un contexto por stdio (SPEC §3.1), así que nada saldría de tu dispositivo. Refugio todavía no aloja ninguno.
- **La memoria de Refugio como contexto PCP.** Los backends de memoria de Refugio (MemPalace, o un archivo Markdown en un repositorio privado de GitHub) no usan el formato de PCP, y Refugio aún no tiene exportación. Mapearlos es trabajo pendiente.

<a id="get-involved"></a>
## Participa

- **Lee la especificación**: [`SPEC.md`](../SPEC.md). La sección 11 recoge las preguntas abiertas.
- **Elige algo de la hoja de ruta**: [`ROADMAP.md`](../ROADMAP.md) recoge lo que necesita cada versión. Los issues con la etiqueta [`good first issue`](https://github.com/pcp-protocol/pcp/labels/good%20first%20issue) son pequeños y autocontenidos.
- **Abre un issue**: preguntas de diseño, huecos, cosas que no encajan con tu caso de uso.
- **Sigue el trabajo**: [el tablero del proyecto](https://github.com/orgs/pcp-protocol/projects/1) muestra cada issue de la hoja de ruta y su estado.
- **Pregunta o debate**: las preguntas e ideas que aún no son un issue van en [Discussions](https://github.com/pcp-protocol/pcp/discussions).
- **Construye una implementación**: un servidor, un cliente, un importador, una prueba de conformidad. El código que funciona es lo que más pesa. Abre un issue para que probemos la interoperabilidad juntos.
- **Alójalo**: si gestionas una plataforma de hosting, PCP está pensado para ofrecerse junto al correo, el almacenamiento y las webs: un contexto por cliente, exportación estándar, sin dependencia del proveedor. Queremos saber qué necesitas de la especificación.
- **Escribe una extensión**: nuevos espacios de nombres de perfil y conexiones: consulta [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions).
- **Refuérzalo**: [`SECURITY.md`](../SECURITY.md) está pensado para que lo mantenga la comunidad. Los informes de campo de quienes lo autoalojan son especialmente bienvenidos.

Consulta [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md) para saber cómo ayudar y [`GOVERNANCE.md`](../GOVERNANCE.md) para saber cómo se deciden los cambios. Todas las personas que participan siguen el [código de conducta](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md).

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| [`SPEC.md`](../SPEC.md) | La especificación del protocolo |
| [`ROADMAP.md`](../ROADMAP.md) | Lo que necesita cada versión y dónde ayudar |
| [`schemas/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) | JSON Schemas de v0.4: descubrimiento, metadatos del recurso protegido, perfiles y espacios de nombres de extensión, frontmatter de las páginas de memoria, herramientas, conexiones, entradas de auditoría, manifiesto de exportación, comprobantes de borrado. [`schemas/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.3) conserva los esquemas de v0.3, sin cambios |
| [`examples/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.4) | Ejemplos que validan contra los esquemas (los de `invalid/` deben fallar). [`examples/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.3) conserva los de v0.3 |
| [`scripts/validate_schemas.py`](https://github.com/pcp-protocol/pcp/blob/main/scripts/validate_schemas.py) | Comprueba cada esquema, ejemplo y archivo de ejemplo (`pip install jsonschema pyyaml`) |
| [`conformance/`](https://github.com/pcp-protocol/pcp/tree/main/conformance) | La suite de conformidad, su servidor de referencia y el verificador de archivos |
| [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions) | Registro de espacios de nombres de extensión y guía para crearlos |
| [`docs/`](https://github.com/pcp-protocol/pcp/tree/main/docs) | Los requisitos de conformidad, las [notas de la versión v0.4](../docs/release-notes-0.4.md), la [fe de erratas](../docs/errata.md) y guías informativas: [conectar un cliente](../docs/connect-a-client.md), interoperabilidad con otros formatos de memoria, API de gestión, redes, arranque del perfil, perfiles de estilo |
| [`SECURITY.md`](../SECURITY.md) | Modelo de amenazas y buenas prácticas para quienes lo autoalojan y para hosts |
| [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md) | Cómo ayudar |
| [`GOVERNANCE.md`](../GOVERNANCE.md) | Cómo se proponen y deciden los cambios en la especificación |
| [`CODE_OF_CONDUCT.md`](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md) | Cómo nos tratamos |

## Licencia

El texto de la especificación, los esquemas y los ejemplos tienen licencia [Apache 2.0](https://github.com/pcp-protocol/pcp/blob/main/LICENSE). Cualquiera puede implementar PCP, gratis, para cualquier fin. Toda implementación que cumpla los requisitos de conformidad puede decir que implementa PCP; nadie puede dar a entender que el proyecto respalda su producto.

## Gobernanza

PCP lo desarrollan en abierto sus colaboradores, en la organización [`pcp-protocol`](https://github.com/pcp-protocol). Las decisiones se toman en issues y pull requests públicos, por mérito técnico. Ninguna empresa ni implementación tiene un peso especial, y ninguna es la "oficial". [`GOVERNANCE.md`](../GOVERNANCE.md) tiene los detalles.

---

<p align="center">
  <em>Tu contexto, detrás de una URL que tú controlas.</em><br><br>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md">Especificación</a> ·
  <a href="https://github.com/pcp-protocol/pcp/tree/main/conformance">Conformidad</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/ROADMAP.md">Hoja de ruta</a> ·
  <a href="https://pcp-protocol.github.io/pcp/">Sitio web</a> ·
  <a href="https://github.com/pcp-protocol/pcp/issues">Issues</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/GOVERNANCE.md">Gobernanza</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE">Apache 2.0</a>
</p>
