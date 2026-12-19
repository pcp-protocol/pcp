---
lang: ko
title: Portable Context Protocol
description: 내가 소유하는 AI 컨텍스트를 위한 독립적인 개방형 프로토콜입니다. 프로필, 메모리, 연결을 하나의 URL로 묶어 어떤 MCP 클라이언트에서든 사용할 수 있습니다.
---

<div align="center" markdown="1">

<img src="../assets/banner.svg" alt="PCP(Portable Context Protocol): 내가 관리하는 하나의 URL로 제공되는, 어디서나 쓸 수 있는 AI 컨텍스트" width="100%">

<p>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md"><img src="https://img.shields.io/badge/spec-v0.4--rc1-C8341C?style=flat-square&labelColor=17130E" alt="사양 v0.4, 릴리스 후보 1"></a>
  <a href="#status"><img src="https://img.shields.io/badge/status-release%20candidate-8A7F6C?style=flat-square&labelColor=17130E" alt="릴리스 후보, 의견 수렴 중"></a>
  <a href="https://github.com/pcp-protocol/pcp/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/pcp-protocol/pcp/check.yml?branch=main&style=flat-square&labelColor=17130E&label=conformance%20suite" alt="레퍼런스 서버에 대한 적합성 테스트 스위트 결과"></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/built%20on-MCP%20·%20OAuth%202.1%20·%20Markdown-C8341C?style=flat-square&labelColor=17130E" alt="MCP, OAuth 2.1, Markdown 기반"></a>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-6F6657?style=flat-square&labelColor=17130E" alt="Apache 2.0"></a>
</p>

<div class="pcp-lang" markdown="1">

[English](../README.md) · [Español](../es/index.md) · [Deutsch](../de/index.md) · [Français](../fr/index.md) · [日本語](../ja/index.md) · **한국어**

</div>

# Portable Context Protocol

**내가 소유하는 AI 컨텍스트를 위한 개방형 프로토콜입니다.**

내 프로필, 내 메모리, 내 연결을 내가 관리하는 하나의 URL에 두고,<br>어떤 AI 어시스턴트에서든, 어떤 기기에서든, 어떤 벤더의 제품에서든 사용할 수 있습니다.

[사양 읽기](../SPEC.md) · [적합성 테스트 스위트](https://github.com/pcp-protocol/pcp/tree/main/conformance) · [스키마](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) · [구현체](#implementations) · [로드맵](../ROADMAP.md) · [참여하기](#get-involved)

*사양, 스키마, 적합성 테스트 스위트는 영어로 제공됩니다. 이 페이지는 번역본이며, 영어 페이지와 내용이 다를 경우 영어 페이지가 기준입니다.*

</div>

표준 MCP 도구 **15**개 · 테스트 가능한 요구사항 **292**개 · 컨텍스트 종류 **3**가지 · URL **1**개 · 새 전송 방식 **0**개

PCP는 개방적이고 독립적인 프로토콜입니다. 어떤 회사나 제품에도 속하지 않습니다. 누구나 허락을 구하지 않고 어떤 목적으로든 무료로 구현할 수 있습니다. 변경 사항은 공개적으로 제안되고 결정됩니다. 자세한 내용은 [`GOVERNANCE.md`](../GOVERNANCE.md)를 참고하십시오.

---

## 문제

모든 AI 어시스턴트가 사용자에 대한 메모리를 쌓고 있습니다. 그런데 각자 자기만의 저장소에 따로 보관합니다. Claude가 아는 내용을 ChatGPT는 모릅니다. 코딩 에이전트가 지난주에 알게 된 내용을 휴대폰의 어시스턴트는 본 적이 없습니다. 그리고 서비스를 떠나면 컨텍스트는 그대로 남겨집니다.

이메일은 수십 년 전에 이 문제를 해결했습니다. 개방형 프로토콜 덕분에 어떤 클라이언트와 어떤 서버든 고를 수 있고, 둘 사이를 옮겨 다닐 수 있습니다. **PCP는 AI 컨텍스트에 같은 일을 합니다.**

## 동작 방식

> MCP를 지원하는 어시스턴트를 엽니다. 내 컨텍스트 URL을 붙여넣습니다. 동의 화면 하나에서 공유할 항목을 고릅니다. 이제 어시스턴트가 내 선호와 이력을 알게 되며, 나는 언제든 접근을 취소하거나, 기록을 확인하거나, 다른 곳으로 옮길 수 있습니다.

PCP 서버는 잘 알려진 URL(well-known URL)에서 자신을 알립니다.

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

그러면 어떤 MCP 클라이언트든 사용자가 허용한 scope 범위 안에서 표준 도구(`context_brief`, `profile_get`, `memory_search`, `memory_write` 등)를 사용할 수 있습니다. 코딩 어시스턴트는 `memory:read`를 받습니다. 사용자가 허용하지 않는 한 `profile.health`는 볼 수 없습니다.

## MCP만으로 충분하지 않을까요?

MCP는 AI가 도구를 호출하는 방법입니다. 어떤 클라이언트든 어떤 서버의 도구든 호출할 수 있고, 모델은 찾은 스키마에 맞춰 동작합니다. PCP는 이 호출 방식을 바꾸지 않습니다. MCP가 정하지 않은 부분을 다룹니다.

- **이전.** 한 서버에서 컨텍스트 전체를 내보내고 다른 서버로 가져옵니다. 누구나 검증할 수 있는 아카이브 형식을 사용합니다(SPEC §8). MCP는 저장된 데이터에 대해서는 아무것도 정하지 않습니다.
- **권한.** 모든 서버에서 같은 scope, 파티션, 민감도, 검토 체계를 사용합니다(SPEC §5, §7). 그래서 서드파티 에이전트에게 메모리의 일부만 주고, 그 에이전트가 무엇을 읽을 수 있는지 정확히 알 수 있습니다.
- **어디서나 같은 의미.** 메모리 페이지는 어느 서버에서든 유형, 검토 상태, 날짜를 함께 가집니다. 그래서 PCP를 아는 에이전트는 도구마다 새로 배울 필요가 없습니다.

MCP는 플러그입니다. PCP는 데이터가 무엇을 뜻하는지, 누가 읽을 수 있는지, 어떻게 옮겨지는지를 정합니다.

## 2분 만에 써 보기

내 컴퓨터에서 레퍼런스 서버를 실행하고 전체 적합성 테스트 스위트를 돌려 봅니다.

```bash
git clone https://github.com/pcp-protocol/pcp && cd pcp
python3 -m venv .venv && . .venv/bin/activate
pip install -r conformance/requirements.txt
conformance/run-reference.sh .venv/bin/python
```

이 스크립트는 개인, 업무, 팀 컨텍스트를 하나씩 가진 작은 인메모리 v0.4 서버를 띄우고 세 가지를 모두 검사합니다. 그다음 일부러 망가뜨린 빌드 열한 개를 검사하고, 각각 실패하는지 확인합니다. 이후 테스트 스위트를 내 서버로 향하게 하면 됩니다. 기본적으로 읽기 전용으로 동작합니다.

```bash
cd conformance
python3 -m pcp_conformance run --endpoint https://ctx.example.com/mcp
```

Python 3.10 이상이 필요합니다. 모든 결과에는 검사한 요구사항 ID가 붙으므로, 보고서는 "AUTH-25 pass, SEC-10 fail"처럼 읽힙니다. 쓰기, OAuth, 아카이브 검사를 허용하는 옵션은 [적합성 테스트 스위트](https://github.com/pcp-protocol/pcp/tree/main/conformance)를 참고하십시오.

## 사양이 정의하는 것

PCP는 이미 쓰고 있는 표준인 [MCP](https://modelcontextprotocol.io), OAuth 2.1, 일반 Markdown 위에 만든 작은 사양입니다. 컨텍스트는 한 사람의 것(`personal`), 한 사람의 업무 생활의 것(`work`), 또는 사람과 에이전트로 이루어진 그룹의 것(`team`)일 수 있습니다.

### 01 · 디스커버리

`/.well-known/pcp.json`의 JSON 문서 하나가 다음을 알려 줍니다. 서버가 사용하는 버전, 제공하는 컨텍스트의 종류, MCP 엔드포인트의 위치, 사용하는 선택 기능, 호스트가 제공하는 연결 유형, 데이터를 읽을 수 있는 주체입니다. 개인 컨텍스트에 연결된 사람이 무엇인지는 여기에 들어가지 않습니다. 그것은 개인 데이터이기 때문입니다. 호스트 하나가 여러 컨텍스트를 제공할 수 있으며, 클라이언트는 권한 부여(grant) 하나당 컨텍스트 하나에 묶입니다. _SPEC §2_

### 02 · 인가와 동의

OAuth 2.1 기반의 최신 MCP 인가 방식을 따릅니다. 보호 리소스 메타데이터, 클라이언트 등록, 대상(audience)이 지정된 토큰, 도구에 더 넓은 scope가 필요할 때의 단계적 인가(step-up), 그리고 사용자가 카테고리별로 공유할 항목을 고르는 동의 화면 하나를 포함합니다. 조직은 업무 컨텍스트의 로그인을 관리할 수 있습니다. _SPEC §3_

### 03 · 프로필

사람에게는 구조화된 `profile.core`, 팀에게는 `profile.team`이 있고, 여기에 `pcp.health` 같은 확장 네임스페이스가 더해집니다. 민감한 네임스페이스는 자체 scope를 가지므로, 하나를 허용해도 다른 것까지 허용되지 않습니다. _SPEC §4_

### 04 · 메모리

장기 메모리는 YAML 프런트매터가 붙은 Markdown 페이지로, 사람이 읽을 수 있는 경로에 저장됩니다. 파티션은 팀 컨텍스트의 영역을 서로 분리하고, 검토 기능으로 팀이 에이전트의 제안을 승인할 수 있으며, 검색 규칙은 검색이 반드시 반환해야 할 내용을 정합니다. 서버 없이도 그 자체로 읽을 수 있습니다. _SPEC §5_

### 05 · 하나의 도구 인터페이스

표준 도구 15개가 각각 입력/출력 스키마, 제목, 어노테이션을 가집니다. 그래서 모든 클라이언트가 어느 서버에서든 같은 인터페이스를 봅니다.

| 읽기 | 쓰기 | 관리 |
|---|---|---|
| `context_brief` · `profile_get` · `memory_search` · `memory_read` · `memory_list` · `memory_changes` · `partition_list` | `profile_update` · `memory_write` · `memory_propose` | `review_list` · `review_resolve` · `audit_list` · `export_create` · `erase_request` |

_SPEC §6 · [`tools.schema.json`](https://github.com/pcp-protocol/pcp/blob/main/schemas/0.4/tools.schema.json)_

### 06 · Scope, 위임, 감사

명확한 계층과 안전한 기본값을 가진 scope 문법, 팀을 위한 파티션 접근, 특정인을 대신해 행동하는 에이전트(그 사람이 명시됨), 그리고 본인이 읽을 수 있는 접근 기록을 정의합니다. _SPEC §7_

### 07 · 내보내기, 가져오기, 삭제

적합성을 인정받으려면 전체 내보내기가 필수이며, 검증 가능한 매니페스트가 포함된 아카이브로 내보냅니다. 가져오기에는 충돌과 키 보관(custody)에 대한 규칙이 정해져 있습니다. 삭제하면 영수증이 남는데, 이 영수증에는 삭제된 내용이 절대 들어가지 않습니다. 호스트를 바꾸는 일은 내보내기와 가져오기로 끝납니다. _SPEC §8_

### 08 · 정직한 암호화 표기

누가 키를 보관하고 누가 데이터를 읽을 수 있는지를 나타내는 작은 어휘(`key_custody`, `readable_by`)를 정의합니다. 이 값은 디스커버리에 선언되고 모든 아카이브에 함께 담깁니다. "암호화됨"은 마케팅 용어가 아니라 검증할 수 있는 의미를 가집니다. _SPEC §2.4, §8.4_

## 원칙

- **컨텍스트는 사용자의 것입니다.** 적합성을 인정받으려면 전체 내보내기와 가져오기가 필수입니다. 데이터를 돌려줄 수 없는 서버는 PCP 서버가 아닙니다.
- **전부 아니면 전무가 아닌, 카테고리별 동의.** 건강, 법률, 가족, 금융 데이터는 각자의 OAuth scope를 가진 별도 네임스페이스에 저장됩니다.
- **URL 하나, 어떤 클라이언트든.** MCP를 지원하면 내 컨텍스트를 사용할 수 있습니다. SDK도, 새 전송 방식도 필요 없습니다.
- **어디서든 실행.** 노트북, 로컬 LLM 옆의 Raspberry Pi, 홈 서버, 호스팅 업체 어디서든 됩니다. 통신 형식이 똑같으므로 호스트를 바꾸는 일은 내보내기 + 가져오기입니다.
- **정직한 표기.** "암호화됨", "내보내기 가능" 같은 용어는 사양이 정의하며 검증할 수 있습니다. 마케팅 문구가 아닙니다.
- **설계부터 벤더 중립.** 사양의 어떤 내용도 특정 클라우드, 데이터베이스, 모델 제공자, 회사를 요구해서는 안 됩니다. 어떤 구현체도 특권을 갖지 않습니다.

<a id="status"></a>

## 현황

**v0.4, 릴리스 후보 1(v0.4-rc1).** v0.4는 연결에 대한 규칙을 정합니다. 디스커버리가 공개하는 내용, 안정적인 ID, 사용자의 조치가 필요한 연결에 대한 오류, 호스트가 보관할 수 있는 정보입니다. 또한 파티션별 키 보관, 변경 피드, 다른 파티션에서도 읽을 수 있는 페이지, 참조 가져오기, 그리고 `pcp_version`의 정의된 의미를 추가합니다. 이 후보는 태그가 붙기 전까지 최소 14일 동안 의견을 받습니다. 새로운 내용은 [릴리스 노트](../docs/release-notes-0.4.md)에, v0.3 서버나 클라이언트가 바꿔야 할 내용은 [SPEC 부록 C](../SPEC.md#appendix-c-migrating-from-v03-informative)에 있습니다.

v0.3은 정식 릴리스된 버전이며, 독립 구현체들이 이를 기준으로 개발하고 서로 테스트할 수 있는 첫 버전입니다. 이 버전을 쓰려면 [`v0.3`](https://github.com/pcp-protocol/pcp/tree/v0.3) 태그에 고정하십시오. PCP는 아직 1.0 이전이므로, 이후 v0.x에서도 마이그레이션 안내와 함께 변경이 있을 수 있습니다.

지금이 프로토콜을 함께 만들어 가기 가장 좋은 때입니다. 이른 피드백은 사양을 바꾸고, 늦은 피드백은 v2를 바꿉니다.

버전별 다음 계획은 [`ROADMAP.md`](../ROADMAP.md)에 있습니다.

<a id="implementations"></a>

## 구현체

누구나 PCP 서버나 클라이언트를 만들 수 있습니다. 오픈 소스든 상용이든, 자체 호스팅이든 호스팅 서비스든 모든 구현체를 목록에 올릴 수 있으며, 목록에 올랐다고 해서 보증하는 것은 아닙니다. 구현체를 만들고 계신가요? PR을 열어 추가해 주십시오.

아직 적합성을 주장하는 구현체는 없습니다. [적합성 테스트 스위트](https://github.com/pcp-protocol/pcp/tree/main/conformance)는 [`docs/conformance.md`](../docs/conformance.md)의 모든 요구사항에 대해 서버를 검사하며, 프로필에 대한 적합성을 주장하는 방법은 SPEC §10에 있습니다.

| 프로젝트 | 역할 | 라이선스 | 상태 |
|---|---|---|---|
| [TomaTío](https://tomatio.ai) | **레퍼런스 구현체.** 사람과 AI 에이전트로 이루어진 팀에 공유 메모리를 제공하는 WordPress 플러그인입니다. `team` 컨텍스트를 제공하며 PCP 내보내기와 가져오기를 지원합니다 | 오픈 소스(GPL) | v0.3 `team` 컨텍스트 구현, v0.4 진행 중, 적합성 미주장 |
| [MultiPass](https://multipass.host) | 호스팅되는 개인 컨텍스트입니다. 한 사람의 메모리와 프로필을 어떤 MCP 클라이언트에서든 사용할 수 있고, 키는 본인이 보관합니다 | 상용, 호스팅 | v0.4 `personal` 컨텍스트 제공, 적합성 미주장 |
| [Refugio](https://github.com/Phantazein-apps/refugio) | MCP로 내 도구에 접근하는 Mac용 로컬 AI(Ollama)입니다 | 오픈 소스(MIT) | PCP 클라이언트 계획 중. 현재는 로컬 stdio MCP 서버에만 연결되며, 네트워크 컨텍스트에는 OAuth를 사용하는 Streamable HTTP가 필요합니다(SPEC §3) |

레퍼런스 구현체는 메인테이너가 사양을 가장 먼저 테스트하는 대상입니다. 그 외에는 다른 구현체와 똑같습니다. PCP를 소유하지 않고, 의사 결정에서 특별한 지위가 없으며, 사양의 어떤 내용도 이 구현체에 의존하지 않습니다.

### 계획: PCP + Refugio로 완전한 로컬 환경

PCP는 *컨텍스트*의 피난처이고, [Refugio](https://github.com/Phantazein-apps/refugio)는 *연산*의 피난처입니다. Refugio는 데이터를 내 컴퓨터에 두는 로컬 LLM입니다(웹 검색과 클라우드 모델은 선택 사항입니다). 둘을 함께 쓰면 완전히 자주적인 환경을 만드는 것이 목표입니다. 아직 처음부터 끝까지 동작하는 부분은 없습니다.

- **PCP 클라이언트로서의 Refugio.** Refugio는 stdio로 직접 실행하는 MCP 서버에만 연결됩니다. 호스팅 컨텍스트처럼 네트워크로 접근하는 컨텍스트에는 OAuth를 사용하는 Streamable HTTP가 필요한데(SPEC §3.1, §3.2), Refugio는 아직 이를 구현하지 않았습니다. 구현되면 로컬 모델도 휴대폰의 Claude와 같은 메모리와 프로필을 쓰게 됩니다.
- **같은 컴퓨터의 PCP 서버.** 사양에는 localhost 프로필(SPEC §9.4)이 있고, 내 기기의 런타임은 stdio로 컨텍스트를 제공할 수 있습니다(SPEC §3.1). 그러면 아무것도 기기 밖으로 나가지 않습니다. Refugio는 아직 이를 호스팅하지 않습니다.
- **PCP 컨텍스트로서의 Refugio 메모리.** Refugio의 메모리 백엔드(MemPalace, 또는 비공개 GitHub 저장소의 Markdown 파일)는 PCP 형식을 사용하지 않으며, Refugio에는 아직 내보내기 기능이 없습니다. 둘을 매핑하는 작업은 열려 있습니다.

<a id="get-involved"></a>

## 참여하기

- **사양 읽기**: [`SPEC.md`](../SPEC.md). 11장에 미해결 질문이 정리되어 있습니다.
- **로드맵에서 작업 고르기**: [`ROADMAP.md`](../ROADMAP.md)에 버전별로 필요한 작업이 있습니다. [`good first issue`](https://github.com/pcp-protocol/pcp/labels/good%20first%20issue) 라벨이 붙은 이슈는 작고 독립적입니다.
- **이슈 열기**: 설계에 대한 질문, 빠진 부분, 내 사용 사례에 맞지 않는 점을 알려 주십시오.
- **진행 상황 보기**: [프로젝트 보드](https://github.com/orgs/pcp-protocol/projects/1)에서 모든 로드맵 이슈와 상태를 볼 수 있습니다.
- **질문과 토론**: 아직 이슈로 만들기 이른 질문과 아이디어는 [Discussions](https://github.com/pcp-protocol/pcp/discussions)에 남겨 주십시오.
- **구현체 만들기**: 서버, 클라이언트, 임포터, 적합성 테스트 무엇이든 좋습니다. 실제로 동작하는 코드가 가장 큰 힘을 가집니다. 이슈를 열어 주시면 함께 상호 운용성을 테스트하겠습니다.
- **호스팅하기**: 호스팅 플랫폼을 운영하신다면, PCP는 이메일, 스토리지, 웹사이트와 나란히 제공되도록 설계되었습니다. 고객당 컨텍스트 하나, 표준 내보내기, 종속 없음. 사양에 무엇이 필요한지 듣고 싶습니다.
- **확장 작성하기**: 새 프로필 네임스페이스와 연결은 [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions)를 참고하십시오.
- **보안 강화하기**: [`SECURITY.md`](../SECURITY.md)는 커뮤니티가 함께 가꾸는 문서입니다. 자체 호스팅 운영자의 현장 보고를 특히 환영합니다.

참여 방법은 [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md)를, 변경 사항이 결정되는 방식은 [`GOVERNANCE.md`](../GOVERNANCE.md)를 참고하십시오. 참여하는 모든 사람은 [행동 강령](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md)을 따릅니다.

## 저장소 구성

| 경로 | 내용 |
|---|---|
| [`SPEC.md`](../SPEC.md) | 프로토콜 사양 |
| [`ROADMAP.md`](../ROADMAP.md) | 버전별로 필요한 작업과 기여할 수 있는 곳 |
| [`schemas/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) | v0.4용 JSON Schema: 디스커버리, 보호 리소스 메타데이터, 프로필과 확장 네임스페이스, 메모리 페이지 프런트매터, 도구, 연결, 감사 항목, 내보내기 매니페스트, 삭제 영수증. [`schemas/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.3)에는 v0.3 스키마가 변경 없이 보존되어 있습니다 |
| [`examples/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.4) | 스키마 검증을 통과하는 예제(`invalid/` 안의 예제는 실패해야 합니다). [`examples/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.3)에는 v0.3 예제가 보존되어 있습니다 |
| [`scripts/validate_schemas.py`](https://github.com/pcp-protocol/pcp/blob/main/scripts/validate_schemas.py) | 모든 스키마, 예제, 예제 아카이브를 검사합니다(`pip install jsonschema pyyaml`) |
| [`conformance/`](https://github.com/pcp-protocol/pcp/tree/main/conformance) | 적합성 테스트 스위트, 레퍼런스 서버, 아카이브 검사기 |
| [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions) | 확장 네임스페이스 레지스트리와 작성 가이드 |
| [`docs/`](https://github.com/pcp-protocol/pcp/tree/main/docs) | 적합성 요구사항, [v0.4 릴리스 노트](../docs/release-notes-0.4.md), [정오표](../docs/errata.md), 참고용 가이드: [클라이언트 연결하기](../docs/connect-a-client.md), 다른 메모리 형식과의 상호 운용, 관리 API, 네트워킹, 프로필 초기 설정, 스타일 프로필 |
| [`SECURITY.md`](../SECURITY.md) | 자체 호스팅 운영자와 호스트를 위한 위협 모델과 모범 사례 |
| [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md) | 기여 방법 |
| [`GOVERNANCE.md`](../GOVERNANCE.md) | 사양 변경을 제안하고 결정하는 방식 |
| [`CODE_OF_CONDUCT.md`](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md) | 서로를 대하는 방식 |

## 라이선스

사양 문서, 스키마, 예제는 [Apache 2.0](https://github.com/pcp-protocol/pcp/blob/main/LICENSE) 라이선스로 제공됩니다. 누구나 어떤 목적으로든 무료로 PCP를 구현할 수 있습니다. 적합성 요구사항을 통과한 구현체는 PCP를 구현했다고 밝힐 수 있습니다. 다만 프로젝트가 자기 제품을 보증하는 것처럼 암시해서는 안 됩니다.

## 거버넌스

PCP는 [`pcp-protocol`](https://github.com/pcp-protocol) 조직에서 기여자들이 공개적으로 개발합니다. 결정은 공개 이슈와 풀 리퀘스트에서 기술적 타당성에 따라 내려집니다. 어떤 회사나 구현체도 특별한 지위를 갖지 않으며, 어느 것도 "공식" 구현체가 아닙니다. 자세한 내용은 [`GOVERNANCE.md`](../GOVERNANCE.md)에 있습니다.

---

<p align="center">
  <em>내 컨텍스트를, 내가 관리하는 하나의 URL로.</em><br><br>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md">사양</a> ·
  <a href="https://github.com/pcp-protocol/pcp/tree/main/conformance">적합성</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/ROADMAP.md">로드맵</a> ·
  <a href="https://pcp-protocol.github.io/pcp/">웹사이트</a> ·
  <a href="https://github.com/pcp-protocol/pcp/issues">이슈</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/GOVERNANCE.md">거버넌스</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE">Apache 2.0</a>
</p>
