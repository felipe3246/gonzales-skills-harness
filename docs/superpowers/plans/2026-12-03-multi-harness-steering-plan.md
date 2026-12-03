# Plano de Implementação — Steering Multi-Harness (Claude Code, Codex, Kiro e Antigravity)

> **Para workers agênticos:** executar fase por fase seguindo `ub-mode` (*First Make it Work → Then Make it Right → Practice*) e `verification-planning` antes de alterar `setup.sh` ou contratos de hooks. Respeitar a política do repositório: commit e push apenas quando solicitados.

**Objetivo:** aplicar ao `gonzales-skills-hardness` todos os princípios do artigo da Anthropic (*“Steering Claude Code: when to use CLAUDE.md, skills, hooks, and subagents”*, 18/06/2026) cobrindo as **5 prioridades levantadas**, mantendo **paridade multi-harness honesta** entre **Claude Code**, **Codex**, **Kiro** e **Google Antigravity**, com **`AGENTS.md`** como padrão raiz compartilhado.

**Revisão incorporada:** plano atualizado após revisão técnica do GPT-6.2 Astra (High), corrigindo contratos por cliente, preservação do `CLAUDE.md` local ignorado pelo Git, política Git de atribuição/push, isolamento real de subagentes, compatibilidade com Bash 3.2 e merge concorrente seguro.

**Fora de escopo agora:** empacotamento deste repositório como plugin próprio (`.claude-plugin/plugin.json` / *Agent Plugins 1.0.0*). A distribuição continua centralizada em `setup.sh` (mantendo a instalação opcional de plugins de catálogo de terceiros via `--with-plugins`).

**Arquitetura:** manter fontes canônicas únicas no repositório (`AGENTS.md`, `guidelines/`, `rules/`, `skills/`, `agents/`, `hooks/`) e distribuir para cada cliente usando seu mecanismo nativo (arquivos/symlinks no escopo de projeto; cópias/merge seguro com marcador em `setup.sh` no escopo de usuário). Onde um cliente não suportar nativamente um recurso ou impuser limite de segurança/escopo, registrar explicitamente a limitação na matriz de suporte — nunca declarar paridade sem evidência observável.

**Stack técnica:** Bash compatível com `/bin/bash` 3.2.57 (macOS), Python 3 (declarar versão mínima e inclusão explícita no `PATH` isolado dos testes quando usado pelo instalador; PyYAML opcional/dev para validação YAML completa), e CLIs dos quatro fornecedores (`claude`, `codex`, `kiro-cli`, `agy`) para aceite real. Suporte a Windows (nativo, Git Bash ou WSL) declarado separadamente, pois a suíte atual depende de `pty` e symlinks POSIX.

---

## Matriz de Capacidades e Limitações por Cliente

Para cada capacidade abaixo, distinguir **descoberta**, **ativação** e **efeito observável**. Limitações documentadas ou reproduzidas permanecem explícitas até verificação em contrário.

| Camada (Artigo Anthropic) | Fonte canônica | Claude Code | Codex | Kiro (CLI V3 / IDE) | Google Antigravity |
|---|---|---|---|---|---|
| **Instruções raiz do projeto** | `AGENTS.md` (versionado) | Lê `AGENTS.md` nativamente (v2.1.277+) quando não há `CLAUDE.md`, `.claude/CLAUDE.md` ou `CLAUDE.local.md` no CWD/ancestral. Com `CLAUDE.md` local (ex.: ignorado em `.gitignore`), usar `@AGENTS.md` | Lê `AGENTS.md` da raiz até o CWD no início da sessão | Lê `AGENTS.md` (raiz e subdirs) como steering **sempre incluído** | Lê `AGENTS.md` do workspace até a raiz do repo |
| **Guidelines globais (user)** | `guidelines/AGENTS.md` | `~/.claude/rules/project-guidelines.md` | `~/.codex/AGENTS.md` | `~/.kiro/steering/project-guidelines.md` *(atenção: neste repo, testar se `guidelines/AGENTS.md` aninhado causa duplicação)* | `~/.gemini/AGENTS.md` |
| **Rules por arquivo (`paths:`)** | `rules/*.md` | `.claude/rules/*.md` (`paths:`) — sob demanda ao ler/tocar match | Sem glob-scoped rules nativo; subdirs `AGENTS.md` só carregam se sessão iniciar no subdir. Para arquivos na raiz (`setup.sh`, `README.md`), ponteiro curto no `AGENTS.md` raiz | `.kiro/steering/*.md` (`inclusion: fileMatch`, `fileMatchPattern:`) | `.agents/rules/*.md` (`trigger: glob`, `globs:`) |
| **Skills (procedurais)** | `skills/<name>/SKILL.md` | `.claude/skills/` · `~/.claude/skills/`. Compactação: **até 5.000 tokens/skill, 25.000 tokens total** (mais recentes priorizadas) | `.agents/skills/` · `~/.agents/skills/` | `.kiro/skills/` · `~/.kiro/skills/`. Exclusividade manual garantida só em steering (`inclusion: manual`) | `.agents/skills/` · `~/.gemini/config/skills/`. Teto de **24.000 bytes** por corpo no validador `--strict` |
| **Subagents (isolados)** | `agents/<name>.md` | `.claude/agents/<name>.md` · `~/.claude/agents/` (`tools`, `model`, `skills`) | `.codex/agents/<name>.toml` · `~/.codex/agents/` *(herda sandbox, aprovações e MCP do pai)* | `.kiro/agents/<name>.json` · `~/.kiro/agents/` (`tools`, `permissions`, sujeitos à política do pai) | `.agents/agents/<name>.md` · `~/.gemini/config/agents/` (lista de tools e herança MCP conforme superfície) |
| **Hooks (determinísticos)** | `hooks/scripts/` + manifestos por cliente | `.claude/settings.json` / `~/.claude/settings.json` + frontmatter (`PreToolUse` exit 2 / JSON, `PostToolUse`, `PreCompact`, `Stop`) | `.codex/hooks.json` / `~/.codex/hooks.json` (`apply_patch` em `tool_input.command` multi-arquivo; exige confiança/revisão em `/hooks`) | `.kiro/hooks/` v1 (`PreToolUse`, `PostToolUse`, `Stop`, seletor `shell` Unix+Windows) | `.agents/hooks.json` / `~/.gemini/config/hooks.json` (`PreToolUse` nega via JSON `decision: "deny"`; **`PostToolUse` retorna `{}`** — feedback precisa de canal validado) |
| **Output Styles & System Append** | `docs/steering-modes.md` | Built-in `Proactive`/`Explanatory`/`Learning` (`keep-coding-instructions: true`) + `--append-system-prompt` | Perfis `config.toml` / flags headless | Modos de chat / steering manual | Regras / modo não-interativo |

---

## Restrições Globais

1. **Zero perda de dados do usuário e merge seguro:**
   - Toda alteração em arquivos compartilhados (`~/.claude/settings.json`, `~/.codex/hooks.json`, `~/.gemini/config/hooks.json`, `~/.codex/AGENTS.md`, `~/.gemini/AGENTS.md`, etc.) deve usar apenas campos válidos no schema do cliente, identificar entradas gerenciadas sem corromper entradas de terceiros no mesmo evento, detectar modificação concorrente desde a leitura (comparação de stat/conteúdo antes da publicação), recusar destinos ambíguos (hard links, tipo inválido, JSON/marcadores malformados) e publicar via escrita atômica (`mktemp` + `mv`) preservando symlinks, permissões e `mtime` quando sem mudança.
   - Publicar scripts de hooks em disco **antes** de registrar as entradas de hook que apontam para eles.
2. **Orçamentos reais de contexto e payload:**
   - `AGENTS.md` raiz < 150 linhas (meta do artigo: < 200 linhas).
   - `guidelines/AGENTS.md` enxuto (< 120 linhas, bem abaixo de 32 KiB do Codex e do orçamento de 20k tokens de rules do Antigravity).
   - Todo `skills/*/SKILL.md` com corpo UTF-8 ≤ 24.000 bytes (Antigravity `--strict`) **e** instruções essenciais no topo dentro da janela de **≤ 5.000 tokens/skill** (orçamento compartilhado de **25.000 tokens** na compactação do Claude Code).
3. **Semântica clara das flags de `setup.sh`:**
   - `--dry-run`: zero mutações no disco, zero chamadas às CLIs externas; resume apenas as operações planejadas sem despejar configurações pessoais do usuário.
   - `--no-plugins`: instala todo o conteúdo local selecionado (skills, guidelines e demais camadas habilitadas) e dispensa chamadas às CLIs de catálogo dos fornecedores.
   - Compatibilidade mantida com `/bin/bash` 3.2.57 (macOS) sob `set -euo pipefail` (nunca expandir arrays vazios sem guarda).
4. **Verificação honesta:** nenhuma camada é marcada como suportada em um cliente sem evidência observável (descoberta, ativação e efeito); o que depender de sessão autenticada/interativa fica registrado como pendente no `README.md`.

---

## Sequência de Fases e Mapeamento para as 5 Prioridades

| Fase | Prioridade atendida | Entregas principais | Evidência de conclusão |
|---|---|---|---|
| **Fase 1** | Prioridade 3 (projeto) + Prioridade 4 (testes) | `AGENTS.md` raiz versionado (preservando `CLAUDE.md` local ignorado), rules com escopo real por cliente + ponteiros para raiz, expansão de `tests/test_skill_payloads.py` | Testes de payload para todas as skills + verificação de descoberta em clone limpo, checkout com `CLAUDE.md` local, raiz vs. subdir e glob match/non-match |
| **Fase 2** | Prioridade 1 (Hooks determinísticos) | **Vertical slice ponta a ponta** com 1 hook real antes de generalizar; depois núcleo multi-arquivo (`file_paths[]`) + guardrails Git precisos + validadores concorrente-seguros + `PreCompact`/`Stop` com condição de parada | `tests/test_hooks.py` cobrindo payloads reais dos 4 clientes, coautor humano, push autorizado/negado, concorrência e preservação de hooks de terceiros |
| **Fase 3** | Prioridade 2 (Subagentes canônicos) | `agents/` canônico (`researcher` read-only devolvendo relatório ao pai, `coding-worker`, `verifier` com `ub-mode`, `interface-designer`) + gerador multi-formato + herança explícita de `model` e `effort` | `tests/test_agents.py` + teste real de restrição (ou documentação honesta onde for comportamental) |
| **Fase 4** | Prioridade 3 (global) + Prioridade 4 (Skills & `/reflect`) | Enxugamento de `guidelines/AGENTS.md`, reestruturação de skills para orçamento de 5k/25k tokens + ≤ 24 KB, adaptação de `/reflect` aos 7 métodos + 5 anti-padrões, remoção segura de `EXCLUDE_SKILLS` e atualização de `tests/test_setup.py` + fixture descartável para `agy plugin validate --strict` | `tests/test_skill_payloads.py`, `tests/test_setup.py` e `agy plugin validate --strict` verdes no Bash 3.2 real |
| **Fase 5** | Prioridade 5 (Output Styles, Unattended, `setup.sh` e Docs) | Evolução de `setup.sh` com merge seguro para todas as camadas, `docs/steering-modes.md` (Output Styles vs `--append-system-prompt`), atualização do `README.md` e aceite real nos 4 clientes (incl. Codex) em projeto vazio | `tests/test_setup.py` completo + validação em projeto vazio sem dependência do clone e execução única de hooks entre projeto e perfil |

---

## Fase 1 — `AGENTS.md` Raiz, Rules de Projeto com Escopo e Rede de Testes (Prioridades 3 e 4)

### 1.1 Criar `AGENTS.md` versionado na raiz preservando `CLAUDE.md` local
- **Fato verificado no repo:** [.gitignore:6](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/.gitignore:6) ignora `CLAUDE.md`, e o [CLAUDE.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/CLAUDE.md) existente neste checkout contém a preferência local de atribuição.
- **Ações:**
  - Criar `AGENTS.md` versionado na raiz (< 120 linhas) funcionando como mapa/índice do repositório: fontes canônicas editáveis, árvores de symlinks/gerados, comandos de verificação (`python3 -m unittest discover -s tests`, `bash -n setup.sh`, `./setup.sh --all --dry-run`), ponteiros curtos para regras de arquivos na raiz (`setup.sh`, `README.md` — atendendo o Codex) e referência à política de atribuição de commits/PRs deste repo.
  - **Preservar** o `CLAUDE.md` local do usuário (nunca apagá-lo). Documentar que, no Claude Code v2.1.277+, `AGENTS.md` é lido diretamente em clones limpos sem `CLAUDE.md`, mas se existir `CLAUDE.md`, `.claude/CLAUDE.md` ou `CLAUDE.local.md` no CWD ou em ancestral, o usuário deve incluir `@AGENTS.md` no seu arquivo local (ou optar por versionar uma ponte explicitamente ajustando `.gitignore`).
  - **Verificação:** testar descoberta tanto em **clone limpo** quanto em **checkout com `CLAUDE.md` local**.

### 1.2 Criar `rules/` canônico com escopo honesto por cliente
- **Arquivos:** `rules/*.md` (fonte canônica) + script `scripts/sync_project_configs.py` gerando:
  - `.claude/rules/*.md` (`paths: [...]`)
  - `.agents/rules/*.md` (`trigger: glob`, `globs:`)
  - `.kiro/steering/*.md` (`inclusion: fileMatch`, `fileMatchPattern:`)
- **Tratamento honesto de limitações por cliente:**
  - **Codex:** não tentar simular glob-scoped rules com `skills/AGENTS.md` achando que ele dispara ao abrir a raiz — documentar que subdirs `AGENTS.md` só carregam quando a sessão inicia naquele subdiretório, e manter ponteiros curtos no `AGENTS.md` raiz para `setup.sh` e `README.md`.
  - **Kiro:** verificar em teste real se o existente `guidelines/AGENTS.md` (que é um `AGENTS.md` aninhado!) é carregado automaticamente como steering sempre incluído pelo Kiro ao abrir este repo, duplicando `~/.kiro/steering/project-guidelines.md`. Registrar o achado e mitigar caso ocorra (ex.: documentação ou renomeação controlada de origem se necessário).
- **4 rules iniciais de projeto:**
  1. `skill-authoring` (`skills/*/SKILL.md`): teto UTF-8 de 24.000 bytes, essenciais no topo (orçamento 5k/25k tokens no Claude), `description` concisa, `references/` para tabelas extensas, sincronia com `agents/openai.yaml`.
  2. `setup-installer` (`setup.sh`, `tests/test_setup.py`): compatibilidade `/bin/bash` 3.2.57 (`set -u` sem array vazio não protegido), escrita atômica, semântica de `--dry-run` e `--no-plugins`, preservação byte a byte.
  3. `guidelines-budget` (`guidelines/AGENTS.md`): teto de linhas/bytes (< 120 linhas / < 32 KiB Codex), portabilidade multi-harness.
  4. `docs-parity` (`README.md`, `docs/**`): distinção entre descoberta, ativação e efeito verificado nos 4 clientes.
- **Verificação de escopo (3 cenários separados):** (a) iniciar na raiz, (b) iniciar em subdiretório (`skills/`), (c) ler arquivo correspondente vs. alheio ao glob.

### 1.3 Expandir `tests/test_skill_payloads.py` e alinhar validador de frontmatter
- **Arquivos:** [tests/test_skill_payloads.py](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/tests/test_skill_payloads.py).
- **Mudanças:**
  - Validar **todas** as pastas em `skills/*/SKILL.md` (não apenas `diagram-design` e `skill-creator`).
  - Checar: frontmatter bem formado (`name`, `description` não vazios; usar parser simples sem dependência externa ou declarar PyYAML como dependência de dev explicitamente), corpo UTF-8 ≤ 24.000 bytes, links relativos válidos para `references/` e `scripts/`, e sincronia entre `disable-model-invocation: true` e `agents/openai.yaml`.
  - Registrar também estimativa de tokens do corpo (ex.: aviso acima de ~4.500 tokens) para proteger o orçamento de 5.000 tokens/skill da compactação do Claude Code.
  - Verificar compatibilidade com [skills/skill-creator/scripts/quick_validate.py:35](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/skills/skill-creator/scripts/quick_validate.py:35) antes de introduzir qualquer novo campo de frontmatter (como `hooks`, que hoje seria rejeitado por `ALLOWED_PROPERTIES`).

---

## Fase 2 — Hooks Determinísticos Multi-Harness (Prioridade 1)

### 2.1 Começar por um vertical slice ponta a ponta (antes de generalizar)
- **Sequência obrigatória (Simplicity First):**
  1. Escolher **1 único hook** (`guard_git_policy.py` no evento `PreToolUse`), instalar em perfil descartável e comprovar **disparo único, bloqueio real, atualização idempotente, remoção limpa e preservação de um hook de terceiro no mesmo evento**.
  2. Só depois consolidar a biblioteca compartilhada `hooks/lib/hook_io.py` e os demais hooks.

### 2.2 Contrato de I/O fiel aos 4 clientes (`hooks/lib/hook_io.py`)
- **Identificação explícita do cliente:** passar `--client claude|codex|kiro|antigravity` na invocação do comando de hook (não depender apenas de heurística frágil sobre stdin).
- **Normalização sem perda de dados:**
  - Retornar **`file_paths: list[str]`** (e não um único `file_path`), tratando `apply_patch` do Codex (que chega em `tool_input.command` podendo criar, mover ou editar múltiplos arquivos).
  - Mapear formatos nativos:
    - **Claude Code:** JSON `snake_case`; `PreToolUse` nega via `exit 2` ou JSON estruturado (`permissionDecision: "deny"` / `"ask"`); `PostToolUse` recebe feedback via stderr/JSON; `PreCompact` e `Stop` suportados.
    - **Codex:** `.codex/hooks.json` / `~/.codex/hooks.json`; `PreToolUse` nega via `exit 2`; documentar requisito de confiança e revisão via `/hooks` ao instalar ou alterar definições.
    - **Kiro V3:** formato versionado `v1` em `.kiro/hooks/` / `~/.kiro/hooks/`, gatilho `Stop` e seletor `shell` (cobrindo Unix e Windows).
    - **Antigravity:** `.agents/hooks.json` / `~/.gemini/config/hooks.json` (camelCase); `PreToolUse` usa `{"decision": "deny" | "ask" | "allow", "reason": "..."}`. Como `PostToolUse` documenta retorno `{}`, **não assumir** que stdout/stderr de `PostToolUse` volta automaticamente ao agente sem comprovar o canal exato em teste real (documentar limitação ou usar evento/mecanismo suportado).

### 2.3 Conjunto de hooks determinísticos (com escopo preciso)
1. **`guard_git_policy.py` (`PreToolUse` em shell — `Bash` / `run_command` / `shell`):**
   - **Atribuição de IA (escopo de projeto / opt-in):** bloquear **somente** trailers de atribuição de IA (`Co-Authored-By:` com `Claude`, `Anthropic`, `Codex`, `OpenAI`, `Antigravity`, `Kiro`, `Cursor`, `noreply@anthropic.com`, etc.) — **permitir coautoria humana legítima**. No Claude Code, configurar preferencialmente os campos nativos `attribution.commit` e `attribution.pr` em settings e deixar o hook como rede de segurança para mensagens inline, mensagens via `-F <arquivo>` (quando legível) e comandos de criação de PR (`gh pr create`). Explicitar no `README.md` o que o hook cobre e que chamadas via ferramentas MCP de PR fora do shell precisam de matcher próprio se desejado.
   - **Push na branch padrão (`skills/ub-mode/SKILL.md:202`):** inspecionar o **destino real do push** (refspec explícito como `HEAD:main`, `refs/heads/main`, ou upstream/branch atual quando omitido) contra a branch padrão detectada do remoto. **Não** usar variável de ambiente definível pelo próprio agente como “prova” de autorização: retornar decisão **`ask` / `force_ask`** onde o cliente suportar confirmação interativa (Claude/Antigravity) ou bloqueio com instrução clara para o usuário executar/autorizar fora da linha de comando automática.
2. **`guard_canonical_sources.py` (`PreToolUse` — somente escopo de projeto deste repositório):**
   - Impedir edição direta em arquivos gerados (`.claude/rules/`, `.agents/rules/`, `.kiro/steering/`, `.claude/agents/`, `.codex/agents/`, `.kiro/agents/`, `.agents/agents/`) e proteger os symlinks em `.claude/skills/`, `.agents/skills/`, `.kiro/skills/`.
3. **`validate_diagram_output.py` (`PostToolUse` em escrita/edição):**
   - **Pré-requisito de concorrência:** antes de ligar [skills/drawio/scripts/validate-drawio.sh:46](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/skills/drawio/scripts/validate-drawio.sh:46) a hooks automáticos, corrigir os dois caminhos fixos em `/tmp` para diretórios temporários privados (`mktemp -d` com `trap` de limpeza) e resolver XSD/scripts relativos à **instalação instalada** (não ao clone de origem).
   - Para `.html`: rodar [skills/diagram-design/scripts/self_check.py](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/skills/diagram-design/scripts/self_check.py) somente quando o arquivo contiver assinatura inequívoca do template `diagram-design` (zero falso positivo em HTMLs comuns) e resolver assets/fontes a partir da cópia instalada.
   - **Evitar execução duplicada:** registrar o validador **em um único lugar por cliente** (ou no frontmatter da skill — após alinhar `quick_validate.py` — ou no hook de perfil, nunca nos dois simultaneamente).
4. **`precompact_snapshot.py` (`PreCompact` no Claude Code):**
   - Gravar snapshot leve fora do workspace (`$TMPDIR`) com branch, `git status --short` e arquivos tocados, complementando `/handoff` sem inflar o contexto.
5. **`check_scratch_cleanup.py` (`Stop` — Princípio 5):**
   - Definir protocolo claro de registro de scratch da sessão (ex.: arquivo marcador em `$TMPDIR/gonzales-harness-scratch-<session_id>`) e incluir **condição de parada explícita** (ex.: checar `stop_hook_active` / emitir aviso apenas uma vez por turno) para nunca prender o agente em loop infinito de `Stop`.
6. **Template opcional de quality gates (`hooks/templates/ub-mode-post-edit.json`):**
   - Mantido como exemplo opt-in por projeto para formatadores/linters/`crapper`/`dryer`, sem forçar globalmente.

### 2.4 Merge seguro, propriedade e testes (`hooks/install_hooks.py` + `tests/test_hooks.py`)
- Identificar entradas gerenciadas **somente por campos aceitos pelo schema de cada cliente** (ex.: caminho estável do script sob `~/.local/share/gonzales-harness/hooks/` ou chave de hook nomeada no Antigravity / arquivo dedicado `~/.kiro/hooks/gonzales-harness-*.json` no Kiro) — sem injetar metadados fora do schema.
- Suportar instalação, atualização, **remoção limpa apenas das entradas gerenciadas** e preservação de hooks de terceiros no mesmo evento.
- Detectar alteração concorrente do arquivo de destino entre leitura e `rename` atômico (comparando `stat`/hash antes de substituir) e reutilizar as garantias de `setup.sh` (symlink, hard link, permissões, erro sem gravação em JSON inválido, `mtime` inalterado quando idêntico).
- **Testes (`tests/test_hooks.py`):** cobrir os 4 dialetos, `apply_patch` multi-arquivo, coautor humano permitido vs. coautor IA bloqueado, commit via `-F`, push autorizado/negado para remoto local descartável (`HEAD:main` e branch normal), `validate-drawio.sh` sob execuções concorrentes, e `Stop` sem loop infinito.

---

## Fase 3 — Subagentes Canônicos Multi-Harness (Prioridade 2)

### 3.1 Fonte canônica em `agents/` e geração multi-formato
- **Arquivos:** `agents/*.md` (frontmatter neutro + corpo Markdown) + geração por `scripts/sync_project_configs.py`:
  - **Claude Code:** `.claude/agents/<name>.md` (`name`, `description`, `tools`, `model`, `effort` se suportado, `skills`).
  - **Antigravity:** `.agents/agents/<name>.md` (lista de tools e herança MCP conforme a superfície documentada).
  - **Codex:** `.codex/agents/<name>.toml` (`name`, `description`, `developer_instructions`, overrides de `model` / `model_reasoning_effort` opcionais; documentando herança de sandbox, aprovações e MCP do pai).
  - **Kiro V3:** `.kiro/agents/<name>.json` (`tools`, `permissions`, `prompt`, respeitando a política do pai).
- **Dois dials separados do artigo (`model` e `effort`):**
  - Padrão inicial: **herdar ambos** do agente pai (evitando amarrar IDs de modelo que mudam por provedor ou assinatura).
  - Documentar e suportar override independente opcional (`model` e `effort`) onde cada cliente oferecer suporte nativo.

### 3.2 Quatro subagentes canônicos (com escopo honesto de escrita)
1. **`agents/researcher.md`** *(somente leitura — sem necessidade de escrita em disco)*:
   - Faz pesquisa em fontes primárias com contexto isolado e **devolve o relatório Markdown pronto ao agente pai para persistência** (elimina o problema de destino de escrita autorizado em subagentes restritos).
   - `skills/research/SKILL.md` passa a acionar `researcher` e gravar o arquivo retornado no local convencional do repo (mantendo fallback caso o subagente não esteja instalado).
2. **`agents/coding-worker.md`**:
   - Incorpora no próprio system prompt o contrato `ub-mode` + Princípio 5 (limpeza de temporários) + escopo cirúrgico, eliminando a cópia manual de parágrafo no brief quando o subagente estiver disponível.
3. **`agents/verifier.md`**:
   - Focado em fechar o *evidence path* de [skills/verification-planning/SKILL.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/skills/verification-planning/SKILL.md) e auditar regressões com contexto limpo.
   - **Preserva o contrato `ub-mode`** (conforme [guidelines/AGENTS.md:31](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/guidelines/AGENTS.md:31): *"implement, fix, refactor, or verify code"*).
   - **Honestidade sobre isolamento de escrita:** como `verifier` precisa de shell para rodar testes, o shell pode escrever em disco caso o sandbox do cliente não imponha read-only. Testar uma tentativa de escrita recusada em arquivo descartável onde houver enforcement real; nos demais clientes, declarar explicitamente a proibição de editar código de produção como **restrição comportamental**.
4. **`agents/interface-designer.md`** *(somente leitura, explicitamente **sem** `ub-mode`)*:
   - Padroniza os 3+ subagentes paralelos de [skills/codebase-design/DESIGN-IT-TWICE.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/skills/codebase-design/DESIGN-IT-TWICE.md) com o vocabulário exato de módulos profundos.

### 3.3 Verificação da Fase 3
- Criar `tests/test_agents.py` validando geração determinística dos 4 formatos, validade sintática (YAML/TOML/JSON), presença do contrato `ub-mode` em `coding-worker` e `verifier`, ausência em `interface-designer`, e lista de ferramentas esperada por cliente.
- Em aceite real: invocar `researcher` (confirmar retorno sem escrita direta) e `verifier` (confirmar execução de checks e verificar se escrita em arquivo descartável é bloqueada ou comportamental por cliente).

---

## Fase 4 — Enxugamento de `guidelines/AGENTS.md`, Compactação de Skills e `/reflect` Multi-Harness (Prioridades 3b e 4)

### 4.1 Enxugar `guidelines/AGENTS.md` (reduzir custo sempre-ativo)
- **Arquivo:** [guidelines/AGENTS.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/guidelines/AGENTS.md) (156 linhas hoje).
- **Mudanças:**
  - Condensar os 4 exemplos longos (linhas 50–130) para pares curtos *Wrong vs. Right* (2–3 linhas cada), economizando ~35–40 linhas carregadas em 100% das sessões.
  - Enxugar o bloco de delegação `ub-mode` (linhas 18–35) referenciando `coding-worker` e `verifier` como caminho padrão e mantendo o resumo mínimo para delegações genéricas.
  - Manter um único arquivo enxuto (~95–110 linhas) como fonte global unificada (evitando fragmentação artificial por extensões de linguagem).

### 4.2 Otimizar Skills para os dois orçamentos reais (5k/25k tokens no Claude + 24 KB no Antigravity)
- **Fato importante:** todas as 15 skills atuais já cabem em 24.000 bytes (Antigravity). O risco real em sessões longas com skills encadeadas (`grilling` → `domain-modeling` → `verification-planning` → `ub-mode` → `codebase-design`) é o limite do **Claude Code** na compactação: **até 5.000 tokens por skill reinjetada e 25.000 tokens no total** (priorizando as mais recentes).
- **Ações:**
  - Colocar **contrato, sequência de trabalho e regras inegociáveis no topo** de cada `SKILL.md`, e mover tabelas/catálogos extensos para `references/` em:
    - [skills/diagram-design/SKILL.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/skills/diagram-design/SKILL.md) (23,0 KB → meta ≤ 14 KB)
    - [skills/drawio/SKILL.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/skills/drawio/SKILL.md) (19,9 KB → meta ≤ 12 KB)
    - [skills/skill-creator/SKILL.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/skills/skill-creator/SKILL.md) (19,6 KB → meta ≤ 14 KB)
    - [skills/ub-mode/SKILL.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/skills/ub-mode/SKILL.md) (7,0 KB → extrair detalhes de ferramentas de quality gates para `references/quality-gates.md`)
  - Enxugar `description`s longas (`diagram-design` ~625 chars e `drawio` ~476 chars → meta ≤ 280–320 chars) mantendo fronteira nítida entre HTML/SVG e `.drawio`/AWS.
  - **Aceite de compactação e validação estrita na própria Fase 4:** montar uma **fixture descartável de validação** (apenas em diretório temporário, seguindo o padrão já usado em `docs/superpowers/specs/2026-12-01-antigravity-kiro-design.md`) para rodar `agy plugin validate --strict --json`, e testar em sessão real a recuperação das instruções essenciais após compactação.

### 4.3 Adaptar e habilitar `skills/reflect/SKILL.md` (sem quebrar o Bash 3.2!)
- **Arquivos:** [skills/reflect/SKILL.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/skills/reflect/SKILL.md), novo `skills/reflect/agents/openai.yaml`, symlinks em `.claude/skills/reflect`, `.agents/skills/reflect`, `.kiro/skills/reflect`, [setup.sh:31](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/setup.sh:31), [setup.sh:311](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/setup.sh:311) e [tests/test_setup.py](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/tests/test_setup.py).
- **Correção crítica de Bash 3.2:** nunca deixar `EXCLUDE_SKILLS=()` com `[[ " ${EXCLUDE_SKILLS[*]} " ... ]]` sob `set -u` (reproduz `EXCLUDE_SKILLS[*]: unbound variable` no `/bin/bash` 3.2.57). Ao habilitar `reflect`, **remover o filtro `EXCLUDE_SKILLS` por completo** e atualizar no mesmo passo os testes em `tests/test_setup.py` (linhas 388, 839 e demais asserções de 14/56 cópias).
- **Fidelidade total ao artigo da Anthropic em `/reflect`:**
  - Substituir o acoplamento ao OpenCode pela árvore de decisão completa dos **7 métodos + “nenhuma mudança”**, **separando explicitamente**:
    1. `AGENTS.md` raiz / subdiretório (fatos permanentes / convenções de pasta)
    2. Rule com `paths:` / `globs:` / `fileMatch` (restrição transversal por arquivo)
    3. Skill (procedimento interativo passo a passo na thread principal)
    4. Subagente (trabalho isolado/paralelo/ruidoso)
    5. Hook determinístico + Permissões (automação ou proibição que não pode falhar)
    6. **Output Style** (mudança persistente de papel/postura, preferindo nativos e exigindo `keep-coding-instructions: true` em código)
    7. **`--append-system-prompt`** (instrução aditiva pontual por invocação, ex.: modo unattended/CI)
    8. **Nenhuma mudança** (evidência fraca ou caso isolado)
  - Embutir os **5 anti-padrões do artigo com exemplos concretos deste repositório** (automação em prosa como `validate-drawio.sh`, proibição só em prompt como `Co-Authored-By:`/push em `main`, procedimento longo na raiz, regra específica sem `paths:`, preferência pessoal versionada como política da equipe).
  - Declarar `disable-model-invocation: true` + `agents/openai.yaml` (`allow_implicit_invocation: false`) e testar tanto `/reflect` quanto um prompt coincidente com a descrição em cada cliente, documentando as variações reais de exclusividade manual (Kiro, Antigravity avulso vs. plugin).

---

## Fase 5 — Output Styles, Modo Unattended, `setup.sh` Multi-Camada e Documentação (Prioridade 5)

### 5.1 Documentar Output Styles, `--append-system-prompt` e os 2 Dials (`docs/steering-modes.md`)
- **Arquivos:** novo `docs/steering-modes.md`, novo `guidelines/unattended-append.md`, atualização do [README.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/README.md).
- **Conteúdo:**
  - Separação clara entre **Output Styles** (persistente; usar nativos `Learning`, `Explanatory`, `Proactive` antes de criar customizados; alerta de `keep-coding-instructions: true`; quando preferir estilo nativo vs. `/teach`) e **`--append-system-prompt`** (aditivo por invocação; receita concreta com `guidelines/unattended-append.md` para headless/CI/`ralph-loop` e equivalentes nos demais clientes).
  - Guia dos dois dials independentes (**modelo** e **esforço**) com herança padrão e overrides por subagente/execução.

### 5.2 Evoluir `setup.sh` para instalar todas as camadas com robustez
- **Arquivos:** [setup.sh](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/setup.sh), `tests/test_setup.py`.
- **Requisitos:**
  - Preservar integralmente flags atuais (`--all`, `--claude`, `--codex`, `--kiro`, `--antigravity`, `--with-plugins`, `--no-plugins`, `--dry-run`, menu `1..5`) e adicionar flags opt-out (`--no-agents`, `--no-hooks`) se o usuário quiser instalar apenas skills/guidelines.
  - Ordem segura de publicação por cliente:
    1. `skills/` (15 skills com `.installed-from`, referências e scripts).
    2. `guidelines/AGENTS.md` (bloco delimitado byte-preservador).
    3. `agents/` (formatos nativos por cliente com marcador/controle de propriedade).
    4. `hooks/` — **primeiro** copiar scripts para destino gerenciado, **depois** executar `hooks/install_hooks.py` (merge seguro por schema, detecção de mudança concorrente, suporte a remoção limpa e resumo enxuto no `--dry-run`).
  - Se `setup.sh` invocar `python3` (para merge de hooks/geração de agentes), declarar a versão mínima de Python 3 no `README.md`, checar sua disponibilidade com diagnóstico claro e incluí-lo explicitamente no `PATH` isolado em [tests/test_setup.py:63](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/tests/test_setup.py:63).
  - Rodar toda a suíte usando **`/bin/bash` 3.2 real** no macOS, cobrindo symlink válido/quebrado, hard link, permissões, interrupção, falha parcial, JSON corrompido e segunda execução sem alteração de `mtime`.

### 5.3 Atualizar documentação e validar coexistência projeto vs. perfil em projeto vazio
- Atualizar [README.md](/Users/felipegonzales/Documents/Projetos/gonzales-skills-hardness/README.md) com a nova árvore (`AGENTS.md`, `guidelines/`, `rules/`, `skills/`, `agents/`, `hooks/`), matriz de suporte honesta por camada nos 4 clientes, linha de `reflect` e ponteiro para `docs/steering-modes.md`.
- **Aceite em projeto vazio (fora do clone de origem):** instalar via `setup.sh` em perfil de teste e abrir um projeto vazio nos **4 clientes (Claude Code, Codex, Kiro V3 e Antigravity)**, confirmando que skills, guidelines, agentes e hooks funcionam sem depender do checkout de origem e que hooks disparam **uma única vez** quando projeto e perfil coexistem.
- *(Nota: empacotamento deste repositório como plugin próprio fica fora de escopo agora e poderá ser avaliado em ciclo futuro com inventário de licenciamento separado.)*

---

## Plano de Verificação e Critérios de Aceite

| Fase | Verificação automatizada (offline / CI) | Verificação real (CLIs / sessões locais) |
|---|---|---|
| **Fase 1** | `python3 -m unittest tests/test_skill_payloads.py tests/test_sync.py` verde para todas as skills | Testar clone limpo vs. checkout com `CLAUDE.md` local; testar iniciar na raiz, iniciar em subdir e abrir arquivo match/non-match nos 4 clientes; verificar se Kiro duplica `guidelines/AGENTS.md` |
| **Fase 2** | `python3 -m unittest tests/test_hooks.py` (4 dialetos, `apply_patch` multi-arquivo, coautor humano vs. IA, `-F`, `HEAD:main`, concorrência em `validate-drawio.sh`, `Stop` limitado) | Vertical slice em perfil descartável: disparo único, atualização, remoção e preservação de hook de terceiro; confirmar canal de feedback de `PostToolUse` no Antigravity e revisão `/hooks` no Codex |
| **Fase 3** | `python3 -m unittest tests/test_agents.py` (`.md`, `.toml`, `.json`, ferramentas, `ub-mode` em `coding-worker` e `verifier`, herança de `model`/`effort`) | Invocar `researcher` (retorno ao pai) e `verifier` (testar escrita recusada em arquivo descartável ou registrar restrição comportamental) nos 4 clientes |
| **Fase 4** | `/bin/bash -n setup.sh`, `python3 -m unittest tests/test_skill_payloads.py tests/test_setup.py` no Bash 3.2 real + `agy plugin validate --strict --json` via fixture descartável | Testar `/reflect` explícito e prompt por descrição nos 4 clientes; testar recuperação de instruções essenciais após compactação no Claude Code |
| **Fase 5** | `python3 -m unittest discover -s tests` (symlink, hard link, permissões, JSON malformado, `--dry-run`, `--no-plugins`, concorrência e `mtime` estável) | Instalar via `setup.sh` e testar em **projeto vazio** nos 4 clientes (**Claude Code, Codex, Kiro V3 e Antigravity**), confirmando zero dependência do clone e execução única de hooks entre projeto e perfil |
