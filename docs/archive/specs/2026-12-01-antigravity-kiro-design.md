> Archived record, not maintained. It describes the repository as it was on its date; links and line numbers may no longer match.

# Suporte ao Google Antigravity e plugins do Kiro

Proposta para revisão, baseada no commit `a94144f` e na documentação consultada em 1º de dezembro de 2026. [Revisão do código e das distribuições oficiais](../revisao-antigravity-kiro.md)

## Resultado esperado

Quem abrir este repositório no Antigravity deve conseguir usar as skills do projeto. Quem executar `./setup.sh --antigravity` deve ter as mesmas skills e as regras de desenvolvimento disponíveis em outros projetos. Quem executar `./setup.sh --kiro --with-plugins` deve receber os Powers selecionados e saber se algum deles falhou.

A distribuição continuará usando `skills/` como fonte canônica, cópias globais por aplicativo e os catálogos oficiais para os plugins opcionais. Essa escolha aproveita o instalador existente e atende a quem usa apenas a IDE. Um plugin próprio no padrão Agent Plugins exigiria validar a ativação e os componentes em cada cliente. Importar um perfil Claude inteiro incluiria escolhas pessoais fora do catálogo do projeto. [Instalador atual](../../../setup.sh) · [Descoberta no Antigravity](https://antigravity.google/docs/customization-discovery/) · [Instalação no Kiro](https://kiro.dev/docs/powers/installation/)

## 1. Seleção e instalação

| Entrada | Comportamento exigido |
|---|---|
| `--antigravity` | Selecionar Antigravity na ajuda, na execução e no resumo. Aceitar combinação com `--kiro`, `--claude` e `--codex`. |
| Menu e `--all` | Oferecer os quatro aplicativos. Preservar as escolhas numéricas existentes, inclusive `4` para “Todas”. |
| `--no-plugins` | Instalar apenas skills e guidelines. A instalação básica deve funcionar com a IDE mesmo que a CLI do fornecedor esteja ausente. |
| `--with-plugins` | Instalar skills, guidelines e os plugins selecionados para cada aplicativo, sem pergunta intermediária. |
| Seleção explícita sem opção de plugins | Em terminal interativo, oferecer plugins uma vez com resposta padrão negativa. Sem terminal interativo, concluir a instalação básica. `./setup.sh --all </dev/null` deve retornar sucesso em um perfil válido. |
| `--dry-run` com seleção explícita | Mostrar os destinos, as decisões sobre as cópias e os comandos de plugins solicitados. Não alterar o perfil, chamar fornecedores nem exigir autenticação. Sinalizar configurações locais inválidas também na simulação. |

| Aplicativo | Skills no repositório | Skills por usuário | Guidelines por usuário |
|---|---|---|---|
| Antigravity App, CLI e IDE | `.agents/skills/` | `~/.gemini/config/skills/` | `~/.gemini/AGENTS.md` |
| Kiro IDE e CLI | `.kiro/skills/` | `~/.kiro/skills/` | `~/.kiro/steering/project-guidelines.md` |

Reutilizar `install_skills_for` e `copy_skill`. A seleção atual contém 14 skills e exclui `reflect`, específica do OpenCode. Cada cópia global inclui referências, scripts e o marcador `.installed-from`. Uma segunda execução conserva cópias idênticas, atualiza as gerenciadas que mudaram e aplica a política existente de backup a destinos de terceiros. Os 14 links em `.agents/skills/` já atendem ao projeto. Manter `.kiro/skills/` atende à IDE e às CLIs anteriores à 3.7.1. A partir dessa versão, a CLI também descobre `.agents/skills/` e prioriza `.kiro/skills/` no mesmo escopo. [Skills do Antigravity](https://antigravity.google/docs/skills/) · [Skills do Kiro](https://kiro.dev/docs/skills/) · [Kiro CLI 3.7.1](https://kiro.dev/changelog/cli/3-7/)

## 2. Preservação das guidelines

Aplicar a mesma validação em `install_guidelines` para os quatro aplicativos. O arquivo global do Antigravity é sempre ativo e recebe o bloco Markdown de `guidelines/AGENTS.md` sem frontmatter. Os delimitadores gerenciados são `<!-- project-guidelines:start -->` e `<!-- project-guidelines:end -->`. [Fonte das guidelines](../../../guidelines/AGENTS.md) · [Regras do Antigravity](https://antigravity.google/docs/rules/)

| Estado do destino | Resultado exigido |
|---|---|
| Arquivo inexistente | Criar o arquivo com um bloco. |
| Arquivo sem marcadores | Conservar todo o conteúdo existente e anexar o bloco em linhas próprias. |
| Um par em linhas próprias, abertura antes do fechamento | Substituir somente o trecho delimitado. Preservar byte a byte o prefixo e o sufixo, inclusive a presença ou ausência de quebra de linha final. Se o resultado for idêntico, dispensar a gravação. |
| Marcador isolado, invertido, repetido, aninhado ou embutido em outra linha | Preservar o arquivo integralmente, identificar o caminho e a anomalia e retornar status diferente de zero. O usuário poderá corrigir os delimitadores e repetir o comando. |

## 3. Conteúdo e invocação das skills

O `agy 1.5.13` reconheceu as 14 skills e avisou que carrega até **24.000 bytes do corpo** de cada `SKILL.md`. `diagram-design` tem 38.520 bytes e `skill-creator` tem 31.812. Os dois arquivos de entrada devem caber nesse orçamento em UTF-8. Mover o material detalhado para `references/` e deixar no corpo a sequência de trabalho e instruções explícitas sobre quando abrir cada referência. Reaproveitar as referências existentes e conferir os caminhos a partir da cópia instalada. [Diagram Design](../../../skills/diagram-design/SKILL.md) · [Skill Creator](../../../skills/skill-creator/SKILL.md) · [Validador do Antigravity](https://antigravity.google/releases?tab=cli&version=1.4.1)

- Em `diagram-design`, o agente deve conseguir alcançar o checklist de entrega, as regras de acessibilidade e o procedimento de exportação. Em `skill-creator`, deve encontrar as instruções de avaliação e empacotamento, incluindo a dependência de `claude -p` na otimização da descrição.
- Para `grill-me`, `grill-with-docs`, `handoff` e `teach`, verificar a invocação explícita e a resposta a um pedido compatível com a descrição. O Antigravity documenta `disable-model-invocation` para skills empacotadas. O instalador entrega skills avulsas. O Kiro documenta invocação por `/nome` e por descrição. O README deve tratar a exclusividade manual conforme a evidência por cliente. Migrar essas quatro skills para steering manual seria uma mudança própria, pois as cópias em `.agents/skills/` continuariam descobertas. [Plugins do Antigravity](https://antigravity.google/docs/build-plugins/) · [Skills e steering do Kiro](https://kiro.dev/docs/steering/#manual-inclusion)
- O Antigravity já distribui `/grill-me`. Conferir a origem da skill no cliente e verificar se o comando executa a delegação para `grilling` definida pelo projeto. Registrar qualquer colisão na tabela de compatibilidade. [Comando do Antigravity](https://antigravity.google/docs/commands/grill-me/) · [Skill do repositório](../../../skills/grill-me/SKILL.md)
- Explicitar as dependências por fluxo. `research` usa delegação, o exercício de `codebase-design` usa subagentes em paralelo e a exportação de `drawio` usa a CLI do draw.io Desktop. [Tabela atual de skills](../../../README.md#L150)

## 4. Plugins opcionais e pareamento

Para o Antigravity, instalar cada ID de catálogo com `agy plugin install <id>@antigravity-plugins-partners`. Para o Kiro, usar `kiro-cli powers install <id>`. Detectar o subcomando disponível. O binário Kiro **2.25.0** já oferece instalação pelo terminal. O carregamento dos Powers em chat exige o motor **V3**, disponível em binários 2.x. A IDE **1.4.26** ou posterior exibe Powers instalados pela CLI. [Marketplace do Antigravity](https://antigravity.google/docs/marketplace/) · [Kiro CLI 2.25.0](https://kiro.dev/changelog/cli/2-25/) · [Instalação na IDE e na CLI](https://kiro.dev/docs/powers/installation/)

| Item | Antigravity | Kiro |
|---|---|---|
| `context7` | Instalar plugin `context7` | Instalar Power `context7` |
| `stripe` | Instalar plugin `stripe` | Instalar Power `stripe`. Documentar as skills presentes nessa distribuição. |
| `terraform` | Documentar o MCP da HashiCorp | Instalar Power `terraform`. O servidor local usa Docker. |
| `superpowers` | Instalar plugin `superpowers` | Documentar as skills importáveis e a diferença de inicialização pelo hook `SessionStart`. |
| `frontend-design` | Entregar a skill do repositório na instalação básica | Entregar a mesma skill na instalação básica |
| `playwright` | Documentar o MCP da Microsoft | Documentar o MCP disponível no diretório oficial do Kiro |
| `superdesign` | Documentar a skill e a CLI autenticada do fornecedor | Documentar a mesma integração |
| `code-review` | Portabilidade depende de agentes, acesso ao PR e comentários inline | Portabilidade depende das mesmas capacidades. Conferir a atribuição de `/simplify` no README. |
| `ralph-loop` | Portabilidade depende do hook `Stop`, do estado local e da transcrição | Portabilidade depende de `Agent Stop`, continuação e cancelamento do loop |

Os três itens marcados “Instalar” em cada coluna compõem a instalação opcional daquele aplicativo. Para as alternativas manuais, o README deve identificar os componentes necessários e onde configurá-los. Os arquivos globais de MCP são `~/.gemini/config/mcp_config.json` e `~/.kiro/settings/mcp.json`. Orientar quem já configurou um servidor equivalente a conferir a origem para evitar duplicatas, inclusive quando o servidor expõe suas próprias skills no Kiro CLI 3.7.0+. A sugestão de `humanizer` continua opcional. A tabela no README deve cobrir os quatro aplicativos e distinguir instalação disponível de fluxo verificado. [Pareamento e fontes por pacote](../revisao-antigravity-kiro.md#pareamento-dos-nove-plugins-do-instalador)

**Falhas e repetição.** Uma CLI ausente, um subcomando indisponível, autenticação pendente ou erro de catálogo deve identificar o aplicativo e os pacotes afetados. Quando houver outros pacotes ou aplicativos independentes, concluir suas tentativas e resumir os resultados. O processo retorna status diferente de zero se alguma instalação solicitada falhar. As skills e guidelines já instaladas continuam utilizáveis. Para quem usa apenas a IDE, indicar o catálogo do Antigravity ou o painel *Powers* do Kiro. Repetir o comando após resolver a falha deve resultar em uma instalação por pacote e aplicativo. O resumo deve identificar também falhas parciais nos fluxos existentes de Claude Code e Codex.

## 5. Critérios de aceite

| Cenário | Evidência exigida |
|---|---|
| Seleção e simulação | Com perfis temporários e CLIs substituídas por comandos que registram chamadas, exercitar `--antigravity`, `--kiro`, a combinação e `--all`. Conferir destinos e conjuntos exatos de IDs. `--no-plugins` e `--dry-run` produzem zero chamadas aos fornecedores. O perfil é idêntico antes e depois de `--dry-run`. |
| Cópias globais | Rodar duas vezes em perfil vazio. Conferir as 14 skills, exclusão de `reflect`, referências, scripts e apenas um bloco por destino. Exercitar uma skill gerenciada alterada e um destino de terceiros. A primeira é atualizada e o segundo permanece recuperável pelo backup. |
| Dados do usuário | Exercitar cada estado da tabela de marcadores, incluindo o caso reproduzido de fechamento antes da abertura com texto depois. Comparar bytes antes e depois. Os casos inválidos informam o caminho, preservam o arquivo e retornam erro também com `--dry-run`. |
| Instalação parcial e repetição | Simular falha em um dos três pacotes, ausência de CLI, autenticação pendente e catálogo indisponível. Conferir o resumo e o status final. Para Claude Code e Codex, simular falha de um plugin individual e conferir o mesmo contrato. Reexecutar com a falha resolvida. Verificar sucesso, ausência de duplicatas e conclusão de `--all </dev/null` sem prompt. |
| Integridade das skills | Montar um plugin local de teste com as 14 skills e rodar `agy plugin validate --strict --json` com manifesto válido. Exigir sucesso, 14 skills reconhecidas, ausência de truncamento e leitura das instruções movidas a partir da instalação global. |
| Descoberta e uso | Abrir o clone e um projeto vazio no Antigravity e no Kiro. Conferir origem de projeto no clone, origem global no projeto vazio e carregamento das guidelines. Exercitar `/grill-me`, uma skill com referência e `research` com delegação. Registrar versão, superfície, motor Kiro e limitações observadas. |
| Catálogos reais | Em perfis de teste autenticados, instalar e reinstalar cada um dos três pacotes de cada cliente. Inspecionar os componentes no `agy plugin list --json` e no painel *Powers* ou sessão V3 do Kiro. Para cada pacote, registrar uma operação de leitura ou uma invocação de skill que comprove ativação. |

A revisão anterior já verificou a reinstalação de **um pacote local de exemplo** nos dois CLIs. Os cenários acima são o aceite da futura implementação. Os testes com catálogos autenticados e a ativação em chat continuam pendentes. [Evidência local da revisão](../revisao-antigravity-kiro.md#ordem-de-implementação-e-aceite)
