> Archived record, not maintained. It describes the repository as it was on its date; links and line numbers may no longer match.

# Documentação: README como porta de entrada

Data: 2026-12-07. Estado: aguardando aprovação do Felipe.

## Intenção

O README tem 702 linhas, e mais da metade (369, na contagem da auditoria
desta sessão) atrapalha uma primeira leitura. Quem chega não descobre para
que o repositório serve, não vê o que cada skill faz e desiste dentro de
"Quick start". O pedido do Felipe: um usuário precisa conseguir ler o
README, entender do que se trata e entender cada ponto, e toda a
documentação do repositório precisa ficar mais fácil de entender e melhor
organizada.

A causa do crescimento está nas regras do próprio repositório:
`rules/docs-parity.md` trata `README.md` e `docs/**` da mesma forma e manda
manter as pendências "listadas"; `rules/guidelines-budget.md:19` manda
registrar achados de sessão no `README.md`; `skills/reflect/SKILL.md:82`
aponta para "a matriz de suporte no `README.md`". Sem mudar essas três
frases, os agentes devolvem o conteúdo ao README depois de qualquer limpeza.

## Resumo para aprovação

**O que muda.**

| Ação | Arquivos |
|---|---|
| Reescrito | `README.md`, de 702 para cerca de 270 linhas |
| Criados | `CONTRIBUTING.md`, `docs/skills.md`, `docs/guidelines.md`, `docs/subagents.md`, `docs/hooks.md`, `docs/plugins.md`, `docs/installer.md`, `docs/verification.md`, `docs/archive/README.md`, `tests/test_docs.py` |
| Editados | `hooks/README.md`, `docs/steering-modes.md`, `docs/references.md`, `AGENTS.md`, as quatro regras em `rules/`, uma frase em `skills/reflect/SKILL.md` |
| Gerados de novo | as 12 cópias das regras em `.claude/rules/`, `.agents/rules/` e `.kiro/steering/` |
| Movidos | os quatro registros antigos em português, para `docs/archive/`; no fim, este desenho e o plano |
| Sem mudança | `setup.sh`, `scripts/`, o código em `hooks/`, as outras skills, `agents/`, `guidelines/` |

**O que só você pode confirmar.** O parágrafo que explica por que o
repositório existe e as 15 descrições de uma linha das skills. Os dois estão
no Anexo A, que traz cerca de metade do README novo. `## Install`,
`## Update`, `## Uninstall`, `## Documentation` e `## Contributing` estão
descritos em tópicos na seção "README" e serão redigidos em inglês na
implementação.

**O que eu decidi por você.** Onze escolhas, listadas em "Decisões minhas".

**O que fica para depois.** Sete pendências de código, em "O que a
documentação não resolve".

Depois da aprovação escrevo o plano de implementação em
`docs/superpowers/plans/`. Neste texto, "o plano" sem data é esse arquivo.

De "Objetivos" em diante o texto é para quem vai implementar, menos as
seções citadas acima e o Anexo A.

## Objetivos

1. Antes da linha 120 do README, o visitante leu: o que é, por que existe, o
   que são as cinco partes, o que cada uma das 15 skills faz e como começa,
   os quatro subagentes e os hooks.
2. Das 11 perguntas do Anexo B, pelo menos 9 têm resposta completa no README
   (hoje são 2).
3. Das 14 tarefas do Anexo B, pelo menos 11 se resolvem dentro do README e
   as outras com um clique (hoje 7 têm resposta completa, e só 5 delas sem
   procurar em mais de um lugar).
4. O README tem no máximo 300 linhas, com alvo em cerca de 270, e não contém
   hash de commit, número de versão de cliente, log de execução, detalhe de
   lock ou sinal, nem regra de parser.
5. Todo fato observado ou pendente que existe hoje continua existindo, em um
   único lugar.
6. As regras deixam de mandar evidência para o README.

## Fora do objetivo

- Mudar o comportamento, as mensagens ou o idioma do instalador.
- Reescrever o conteúdo das skills, dos subagentes ou das guidelines.
- Rodar as sessões pendentes de Kiro e Antigravity.
- Traduzir os registros antigos em português.
- Gerador de site de documentação.

## O que tornaria isto um fracasso

- Perder um fato verificado ou pendente.
- Afirmar suporte que não foi observado.
- O README voltar a crescer em poucos meses.
- Texto em tom de inventário de uma máquina, ou em tom de propaganda. O
  README continua sendo a curadoria pessoal do Felipe, escrita para outra
  pessoa instalar.
- Quebrar os avisos de licença de terceiros em `docs/references.md`.

## Restrições

- Documentação pública em inglês.
- Editar só as fontes. As cópias geradas em `.claude/rules/`,
  `.agents/rules/` e `.kiro/steering/` saem de
  `python3 scripts/sync_project_configs.py`.
- Nenhum arquivo de documentação em `rules/`, `agents/` ou `skills/`, e
  nenhum `AGENTS.md` aninhado.
- Sete títulos de `docs/references.md` usados como âncora mantêm o nome:
  `Bundled materials`, `Multica's Karpathy-inspired guidelines`,
  `Anthropic frontend-design`, `Robert C. Martin's ub-mode`,
  `Fabio Akita's my-skills`, `Optional installer catalog`, `Manual options`.
- Dois títulos de `AGENTS.md` mantêm o nome:
  `Edit only the canonical sources` e `Verify before you claim done`.
- Três títulos de `hooks/README.md` mantêm o nome: `Installer`,
  `Verification status` e
  ``Opt-in: leave the Git guard to the profile (`--use-profile-git-guard`)``.
- Sem trailer de IA em commits. Commit e push só quando o Felipe pedir.
- Nunca rodar o instalador contra o perfil real, nem em `--dry-run`.
- `setup.sh`, `scripts/` e o código em `hooks/` não mudam. Em `hooks/` muda
  só o `README.md`.

## Abordagens consideradas

| Abordagem | README | Visitante | Usuário | Mantenedor |
|---|---|---|---|---|
| A. Porta de entrada + uma página por parte | cerca de 270 linhas | 8 | 8 | 7 |
| B. Arquivo único em duas camadas, com blocos recolhidos | cerca de 924 linhas | 6 | 7 | 5 |
| C. README mínimo + tudo em `docs/` | 80 linhas | 5 | 6 | 6 |

Notas de 1 a 10, dadas por três avaliadores independentes. O Felipe escolheu
a **A** em 2026-12-07. A B responde as mesmas perguntas mas aumenta o arquivo
que ele quer diminuir. A C exige um clique para saber o que cada skill faz.

## Estrutura final

```
README.md              porta de entrada (cerca de 270 linhas, teto 300)
CONTRIBUTING.md        novo: como contribuir, como adicionar uma skill, vocabulário
AGENTS.md              mapa para agentes (edições pontuais)
docs/
  skills.md            novo
  guidelines.md        novo
  subagents.md         novo
  hooks.md             novo: página curta de uso
  plugins.md           novo
  installer.md         novo
  verification.md      novo: único lugar de evidências e pendências
  steering-modes.md    mesmo arquivo, títulos mais claros
  references.md        mesmo arquivo, mais uma tabela de fonte e licença
  archive/             registros antigos em português
    README.md
    revisao-antigravity-kiro.md
    plans/
    specs/
hooks/README.md        continua no lugar, vira a referência técnica
tests/test_docs.py     novo: protege o tamanho do README, o catálogo e os links
```

## README

A ordem das seções é a da tabela.

| Seção | Linhas | O que contém |
|---|---|---|
| Título e três parágrafos | 23 | O que é e de onde vêm as skills. Por que existe. Estado honesto em três frases. |
| Linha de navegação | 6 | Link para cada seção, com `Install` em primeiro. |
| `## What you get` | 19 | Tabela das cinco partes com definição em linguagem simples e link. Um parágrafo sobre `ub-mode`. Uma frase: `rules/` não é instalado. |
| `## Skills` | 42 | As duas formas de começar uma skill, com a chamada literal por cliente. As cinco skills que só começam pelo nome. Catálogo de 15 linhas. `drawio` ou `diagram-design`. Link para o que cada skill precisa. |
| `## Subagents` | 15 | Tabela de quatro linhas: o que faz, o que pode, quem usa. |
| `## Hooks` | 17 | Tabela de quatro linhas: quando roda, o que faz, em quais clientes. O passo de confiança no Codex. Onde um hook já foi visto rodando. |
| `## Install` | 54 | Ver abaixo. |
| `## Update` | 14 | Ver abaixo. |
| `## Uninstall` | 26 | Ver abaixo. |
| `## Support status` | 15 | Uma linha por cliente: o que foi observado e o que ainda está pendente. Legenda. Link para `docs/verification.md`. |
| `## Documentation` | 18 | Tabela por objetivo: "To do this, read that". Inclui uma linha "Suggested, not installed". |
| `## Contributing` | 6 | Issues, pull requests e link para `CONTRIBUTING.md`. |
| `## License` | 14 | O parágrafo atual e o aviso sobre o material do Fabio Akita (README 424-427, sem mudança de texto). |

O Anexo A traz o texto proposto para tudo, menos `## Install`, `## Update`,
`## Uninstall`, `## Documentation`, `## Contributing` e `## License`.

### `## Install`

- **Requisitos, três itens.** Bash 3.2 ou mais novo. `python3` 3.9 ou mais
  novo para subagentes e hooks; sem ele, skills e guidelines ainda instalam,
  e `--no-agents --no-hooks` dispensa Python. Os hooks instalados chamam
  `python3` cada vez que o cliente os roda. O requisito do programa de lock
  vai inteiro para `docs/installer.md`, e a lista termina com o link
  `[All requirements](docs/installer.md)`.
- **Comandos.** `git clone`, `./setup.sh --claude --dry-run`,
  `./setup.sh --claude`.
- **Uma frase com as outras opções**, citando literalmente `--codex`,
  `--kiro`, `--antigravity`, `--all`, `--no-agents`, `--no-hooks` e
  `--with-plugins`. Sem opção de cliente, o instalador abre um menu.
- **Uma frase sobre a pergunta de plugins.** Em um terminal, uma execução
  real pergunta uma vez, em português, se instala os plugins. Só `y` ou `Y`
  é sim; Enter ou qualquer outra resposta é não. `--no-plugins` pula a
  pergunta. Isso vale para qualquer seleção de cliente, não só `--all`
  (`setup.sh:152-160`); o README de hoje diz só `--all`.
- **Uma frase sobre o Codex.** Os hooks só rodam depois que você os revisa e
  confia em `/hooks`.
- **"What a run changes in your profile".** Quatro itens, um por parte,
  dizendo o que acontece com o que já existe: a cópia gerenciada de uma
  skill é substituída inteira e outra pasta com o mesmo nome vai para
  `.bak-<timestamp>`; as guidelines são um bloco marcado e o resto do
  arquivo fica; quatro arquivos de subagente por cliente, e um arquivo seu
  no mesmo caminho, ou que declare um dos quatro nomes, faz o instalador
  recusar os subagentes daquele cliente sem gravar nada, até você movê-lo;
  os scripts de hook vão para `~/.local/share/gonzales-harness/hooks/` e as
  entradas são mescladas na configuração de hooks do cliente, mantendo as
  de terceiros.
  Depois a tabela de destinos, com a coluna da parte e as quatro colunas de
  cliente, incluindo `~/.agents/skills/` do Codex. O bloco termina com:
  "There is no single uninstall command: one command removes the hooks, and
  skills, guidelines and subagents are removed by hand.
  [Uninstall](#uninstall)".

### `## Update`

- `git pull` e rodar `./setup.sh` de novo com as mesmas opções.
- O que é substituído: as cópias gerenciadas inteiras, inclusive arquivos
  acrescentados nelas. Editar em `skills/<name>/`, não no perfil.
- O que fica: o que está fora dos marcadores e as pastas `.bak-*`.
- Uma skill removida ou renomeada em `skills/` continua no perfil até a
  pasta ser apagada à mão. Um subagente removido de `agents/` é apagado pelo
  instalador.
- No Codex, um hook cuja definição mudou pede nova revisão em `/hooks`.

### `## Uninstall`

- **Hooks.** De dentro de um clone,
  `python3 hooks/install_hooks.py --client all --uninstall`, ou um
  `--client` só. Quem apagou o clone clona de novo, porque o instalador não
  é copiado para o perfil. O comando remove as entradas gerenciadas e, no
  último cliente, os scripts. Deixa as entradas de terceiros. O arquivo de
  configuração pode ficar como `{}`.
- **Aviso.** Não apagar a pasta de scripts à mão com as entradas ainda
  registradas.
- **Skills.** Na pasta de skills de cada cliente, apagar as pastas que
  contêm `.installed-from`.
- **Guidelines.** Nos quatro arquivos, apagar de
  `<!-- project-guidelines:start -->` até `<!-- project-guidelines:end -->`.
  Apagar o arquivo só se não sobrar mais nada, o caso comum no Claude Code e
  no Kiro. Em `~/.codex/AGENTS.md` e `~/.gemini/AGENTS.md`, só o bloco.
- **Subagentes.** Na pasta de agentes de cada cliente, apagar os arquivos
  com o marcador de gerado.
- **Plugins.** Pela CLI de cada cliente.
- `--no-agents` e `--no-hooks` pulam a parte naquela execução e não removem
  o que já está instalado.
- Pastas `.bak-*` são conteúdo anterior do usuário e ficam.

## Páginas

| Página | Linhas | Leitor | Em uma frase |
|---|---|---|---|
| `docs/skills.md` | 140 | Usuário | Como uma skill começa em cada cliente e o que cada uma precisa. |
| `docs/guidelines.md` | 100 | Usuário | O que as guidelines dizem, onde ficam e como o instalador edita esse arquivo. |
| `docs/subagents.md` | 140 | Usuário, depois mantenedor | Os quatro subagentes primeiro; formato, precedência e colisão de nomes depois. |
| `docs/hooks.md` | 90 | Usuário | O que cada hook faz, o que você vê, como desligar. |
| `hooks/README.md` | 415 | Mantenedor | A referência técnica dos hooks, sem evidências. |
| `docs/plugins.md` | 100 | Usuário | Os oito plugins, como instalar e o que é só sugerido. |
| `docs/installer.md` | 170 | Quem instala, mantenedor | Todas as opções e o que acontece com arquivos existentes. |
| `docs/verification.md` | 270 | Mantenedor, usuário curioso | O que foi observado, com que versão, e o que está pendente. |
| `docs/steering-modes.md` | 152 | Quem roda agentes sem supervisão | Mesmo assunto, títulos mais claros, sem evidências. |
| `docs/references.md` | 355 | Quem reutiliza o material | Tudo de hoje, mais fonte e licença por skill. |
| `CONTRIBUTING.md` | 85 | Contribuidor | Como contribuir, como adicionar uma skill, vocabulário, verificações. |
| `docs/archive/README.md` | 15 | Mantenedor | Avisa que são registros antigos e lista os arquivos. |

Cada página abre com uma frase dizendo o que ela responde. As páginas de
parte trazem uma linha de estado com link para `docs/verification.md`.

### Detalhe por página

**`docs/skills.md`.** Origem: README 188-217, 379-420.

- Primeira seção com o título exato `## How a skill starts`.
- A tabela por cliente de README 386-402. As células do Kiro que hoje dizem
  "Slash or description" passam a dizer "By name or by request".
- Seção com o título exato `## What each skill needs`.
- As três skills de "grill", com o aviso do `/grill-me` embutido do
  Antigravity (README 388, 417-419).
- Onde cada cliente procura skills.
- A migração de `CONTEXT.md` para `GLOSSARY.md` (README 404-408).
- "the optional quality-gate tools below" (README 402) vira um link para
  "Suggested, not installed" em `docs/plugins.md`.

**`docs/guidelines.md`.** Origem: README 333-377; spec de 2026-12-01, linhas
33-38, como ponto de partida, conferida com o `setup.sh` de hoje.

- O que as guidelines dizem.
- Por que ficam naquele arquivo em cada cliente, com as ressalvas de README
  341-342 e 356 (`AGENTS.override.md` no Codex, precedência entre o arquivo
  do usuário e o do projeto).
- Como o instalador edita o arquivo: a tabela de estados dos marcadores.
- Como o arquivo é publicado: links simbólicos seguidos, recusa quando há
  hard links (README 367-370).
- Limite de tamanho.

**`docs/subagents.md`.** Origem: README 219-316, 73-75.

- Os quatro subagentes primeiro.
- Depois o formato da fonte, o que cada cliente recebe, a precedência e, por
  último, as regras de colisão de nomes.

**`docs/hooks.md`.** Escrito em termos de usuário (negado, perguntado,
avisado), resumindo `hooks/README.md` 1-17 e 276-287, que continuam lá.
Outras origens: README 75-77, 105-106, 172-176; `hooks/README.md` 62,
103-104, 156-158, 188-190, 210, 255-258, 346-348, 352-367, 387-389.

- O que cada hook faz e o que você vê quando ele age.
- O passo de confiança no Codex. README 105-106 e `hooks/README.md` 389
  divergem hoje sobre o que pede nova revisão (a definição do hook, ou a
  definição ou o script). Quem implementa confere com a documentação do
  Codex e usa uma só redação no README, em `docs/hooks.md` e em
  `hooks/README.md`.
- Seção com o título exato `## Turn hooks off`. Todos os hooks de um
  cliente: link para `## Uninstall` do README; `--no-hooks` só deixa de
  instalar. Um hook só: no Kiro e no Antigravity, `"enabled": false`, que o
  instalador preserva; no Codex, um hook só roda depois de confiado em
  `/hooks`; no Claude Code, `disableAllHooks` desliga todos.
- Uma linha sobre `--empty-claude-attribution`.
- Seção com o título exato `## Register temporary files`, que recebe o
  passo a passo de `hooks/README.md` 352-367: como criar o registro e o
  trecho do launcher.
- O remédio `git remote set-head <remote> --auto` para quando o Git guard
  não descobre a branch padrão.

**`hooks/README.md`.** Título "Hooks reference".

- Ficam: a tabela de scripts, o instalador, os comandos gerados, os hooks de
  projeto, `Decisions per client`, a leitura do push, o caminho padrão e as
  verificações do registro de temporários (369-384) e as limitações.
- Entra: o que é só de hooks em README 59-104 e 135-151.
- Sai: "(Phase 2)" e o bloco de evidências (19-53). O título
  `## Verification status` fica, com uma linha de estado e o link.
- Sai também o passo a passo do registro (352-367), que vai para
  `docs/hooks.md`. No lugar fica uma frase com o link.
- As frases de resultado observado fora do bloco (200-202, 220-225, 238-241,
  273-274, 404-406) viram uma palavra de estado e um link. "see the status
  table above" (202) e "the Codex headless probe above" (222) passam a
  apontar para `docs/verification.md`.

**`docs/plugins.md`.** Origem: README 123-127, 429-475, 635-668.

- Os oito plugins e em quais clientes o instalador pede cada um.
- Comandos por cliente. `--with-plugins` e `--no-plugins`.
- "Suggested, not installed". "skill directories above" (README 665-666)
  vira um link para a tabela de destinos do README.

**`docs/installer.md`.** Origem: README 9-28, 30-50, 59-104, 108-143; spec de
2026-12-01, linhas 13-20, como ponto de partida, conferida com `setup.sh` e
`tests/test_setup.py` (a linha 17 está desatualizada); plano de 2026-12-01,
linha 382, conferida com `copy_skill` em `setup.sh`.

- Requisitos completos, incluindo o programa de lock: uma execução real sem
  `python3`, Perl e `flock` para antes de gravar.
- Todas as opções, incluindo `--kiro`, e o menu quando nenhum cliente é
  passado (`setup.sh:99-119`).
- A pergunta de plugins: qualquer seleção em um terminal; sem terminal ou em
  `--dry-run` não pergunta.
- Receitas. Ordem e falhas, incluindo o resumo final (README 139-143).
- O que acontece com arquivos existentes.
- Garantias de escrita dos instaladores de subagentes e hooks (lock, sinais,
  links), ditas uma vez. Para o bloco de guidelines, link para
  `docs/guidelines.md`.
- As três frases da linha 382 do plano de 2026-12-01, ditas como limitação
  e com link para "Earlier runs": uma pasta vazia sem permissão de leitura
  pode impedir a atualização; o atributo `uchg` no macOS; a execução
  seguinte move o que sobrou para `.bak-*` e reinstala.
- Dry run. Idioma do instalador.
- Atualizar e desinstalar: só o link para o README.

**`docs/verification.md`.** Origem no Anexo C.

- O que as quatro palavras de estado significam.
- A matriz de suporte. Cada célula mantém uma frase curta ao lado da palavra
  de estado, dizendo a qual das três afirmações (discovery, activation,
  effect) ela se refere. A primeira coluna tem um título neutro, porque nem
  toda linha é uma parte.
- A lista completa de pendências por cliente.
- Evidências por parte, com commits e versões. As duas versões da CLI do
  Antigravity ficam cada uma com a execução a que pertencem: 1.5.13 (README
  331 e 615) e 1.5.23 (README 609). A menção em README 285 é a versão do
  guia de onde veio o mapeamento de ferramentas e fica em
  `docs/subagents.md`.
- Uma lista curta "Earlier runs", datada e marcada como anterior aos
  subagentes e hooks: os 38 testes no Debian 13.6, o teste de permissões da
  linha 382 (um arquivo com `uchg` sobreviveu e a execução seguinte guardou
  o resto em `.bak-*`) e a execução com Claude Code 2.1.330 e Codex 0.171.0
  (plano de 2026-12-01, linhas 381, 382 e 386).
- Uma entrada para o "(verified)" de README 657. A árvore atual só tem o
  rótulo. A origem é o README do commit inicial `9923c3e`: o rótulo "Codex
  (verified):" na linha 206 e, nas linhas 173-175, a frase "Every command
  below was verified by actually running it (`codex plugin marketplace add`
  + `codex plugin list`, then removed again)". A entrada cita essa frase
  como fonte e diz que nenhuma versão do Codex foi registrada, que a
  execução não foi repetida e que não há registro para os comandos do Claude
  Code.
- As duas frases que hoje ligam para `hooks/README.md#verification-status`
  (README 181 e 485-486) passam a apontar para a seção de hooks desta
  página. "the limitations below" (`hooks/README.md` 53) vira um link para
  "Known limitations" em `hooks/README.md`.

**`docs/steering-modes.md`.** Títulos sem "posture" e "dials". A tabela de
verificação (160-167), as frases "Observed in ..." (54-55, 86-88, 104-106) e
as pendências (83-85, 123-124, 135-136) vão para `docs/verification.md`. No
lugar de cada uma ficam a palavra de estado e o link. As linhas 16-18 passam
a apontar para lá.

**`docs/references.md`.** Tudo o que existe hoje.

- Entra uma tabela de skill, fonte, licença e dúvida em aberto, e uma lista
  "Terms still unconfirmed".
- O parágrafo de "Manual options" (300-304) e o link dele passam a apontar
  para `docs/plugins.md`.

**`CONTRIBUTING.md`.** Origem: README 153-187 (parte do contribuidor),
533 (primeira frase), 537-538, 670-692.

- Reportar problema, enviar pull request, onde editar.
- Lista para adicionar uma skill, incluindo os três links em
  `.claude/skills/`, `.agents/skills/` e `.kiro/skills/` e as contagens
  fixas nos testes.
- Vocabulário.
- Como rodar as verificações, incluindo a dependência de `pty` e de links
  simbólicos POSIX e o `HOME` temporário pelo caminho físico (`pwd -P`).
- Licença das contribuições e do material adaptado.
- Um ponteiro para `docs/archive/`.

## Um lugar para cada fato

| Fato | Único lugar | As outras páginas |
|---|---|---|
| Quantidade de skills e catálogo | README: a contagem em `## What you get`, o catálogo em `## Skills` | apontam; `docs/references.md` mantém a contagem que já tem |
| Tabela com os caminhos de todas as partes | README, tabela de destinos | citam só os caminhos da sua parte, ao lado do motivo |
| Atualizar e desinstalar | README | `docs/installer.md` e `docs/hooks.md` apontam |
| Resumo de estado por cliente | README, `## Support status` | as outras seções do README usam até três frases e o link |
| Evidências, versões testadas, commits, pendências | `docs/verification.md` | usam a palavra de estado, mais `Pending` quando falta algo, e um link |
| Significado das quatro palavras de estado | `docs/verification.md` | a legenda do README e o vocabulário apontam |
| Todas as opções do instalador | `docs/installer.md` | README mostra as mais comuns |
| Formatos de decisão dos hooks, códigos de saída, verificações do registro | `hooks/README.md` | `docs/hooks.md` descreve o efeito e aponta |
| Como registrar arquivos temporários | `docs/hooks.md` | `hooks/README.md` aponta |
| Campos de modelo e esforço por subagente | `docs/steering-modes.md` | apontam |
| Fonte e licença por skill | `docs/references.md` | apontam |
| Vocabulário | `CONTRIBUTING.md` | a regra aponta |
| Como a documentação se organiza | `rules/docs-parity.md` | `CONTRIBUTING.md` aponta |

Quatro critérios que acompanham a tabela:

- Quando a tabela "Páginas" lista um assunto cujo fato tem lugar único aqui,
  a página explica e aponta. Não repete comandos nem definições. De
  caminhos, cita só os da sua parte.
- Uma frase que relata algo rodado, testado ou observado neste repositório
  mora só em `docs/verification.md`. A exceção é o resumo do README:
  `## Support status` e as frases de estado das outras seções, sem hash,
  versão ou log, cada grupo com o link.
- Uma versão que diz desde quando, ou em qual versão, um comportamento
  documentado vale fica na página da parte, ao lado do comportamento, e
  nunca no README. Exemplos: Kiro CLI 3.7.1+, "2.37 or later", a nota do
  carregador do Codex 0.173.0, a origem do mapeamento de ferramentas do
  Antigravity (`agy` 1.5.13). O nome de uma geração do motor, como "Kiro
  CLI V3", não é número de versão e pode aparecer no README.
- A lista de pendências em `docs/verification.md` é completa. Uma página de
  parte só repete uma pendência se tiver o link para lá. Dúvidas de licença
  não entram nessa lista: ficam em "Terms still unconfirmed" em
  `docs/references.md`, e `docs/verification.md` aponta para lá em uma
  linha.

## Vocabulário

| Palavra | Significa | Substitui |
|---|---|---|
| client | Um dos quatro produtos: Claude Code, Codex, Kiro, Google Antigravity | tool, harness, app |
| profile | O que os clientes leem dentro da pasta do usuário: `~/.claude`, `~/.codex`, `~/.agents`, `~/.kiro`, `~/.gemini`, mais `~/.local/share/gonzales-harness/hooks/`. Um por usuário, não um por cliente. O oposto de project | user scope, global, user-level |
| project | Um repositório aberto em um cliente | workspace |
| clone | Sua cópia local deste repositório | checkout, export, quando significam essa cópia |
| part | Skills, guidelines, subagents, hooks e os plugins opcionais | layer, quando significa uma dessas cinco |
| starts by name / by request | As duas formas de uma skill começar | Manual, Agent Skill, Slash or description, Delegation |
| guidelines | Os princípios de código sempre presentes. O conteúdo se chama "principles", nunca "rules" | global guidelines, coding rules |
| rule | Um arquivo em `rules/` para trabalhar neste repositório. Não é instalado | project rules |
| plugin | Pacote de terceiros que a CLI do cliente instala. No Kiro se chama Power | catalog package |
| source / generated copy | O arquivo que se edita / o arquivo que o script escreve a partir dele | canonical, projection |
| managed / not managed | Escrito pelo instalador e reconhecível pelo marcador / todo o resto | owned, foreign |
| mock API | Substituto local da API do modelo, com respostas prontas | fixture, local API fixture |
| test profile | Pasta de usuário temporária usada como perfil em um teste | disposable profile |

As quatro palavras de estado:

- **Observed.** Visto em uma sessão do cliente. A célula diz se a API do
  modelo era um mock ou real.
- **Installed.** Os testes automáticos conferiram os arquivos que o
  instalador grava, ou uma CLI do fornecedor conferiu fora de uma sessão; a
  célula diz qual.
- **Documented.** O fornecedor documenta; não foi tentado aqui.
- **Pending.** Precisa de uma sessão, ou de outra execução, que ninguém
  rodou.

`Observed`, `Installed` e `Documented` dizem a evidência que existe; a
célula ou frase usa a mais forte das que valem, nessa ordem. `Pending` diz
o que ainda falta e pode vir depois dela, como hoje em "Installed.
Activation pending". `Pending` vem sozinha quando nenhuma das três vale.

Uma célula sobre um recurso que o cliente não tem leva a frase e nenhuma
palavra de estado. Um fato lido no código-fonte de um cliente leva o caminho
do arquivo ao lado e nenhuma palavra de estado. As palavras substituídas
aqui são "verified", "supported", "measured" e "Phase 1/4/5"; "verified
effect" vira "effect".

Alcance da troca de palavras:

- Cobre `README.md`, `CONTRIBUTING.md`, `docs/*.md` e `hooks/README.md`.
- `AGENTS.md` e `rules/` recebem só as edições listadas neste desenho.
- `docs/archive/`, `skills/`, `agents/`, `guidelines/` e o código não são
  tocados.
- A troca é por significado, não por busca e substituição. Ficam como
  estão: os títulos protegidos, nomes de arquivos, scripts e opções
  (`guard_canonical_sources`), termos do fornecedor ("workspace" do Kiro),
  operações do Git (`git checkout`), o nome do projeto, "this harness", e
  os usos de "verified", "supported" e "measured" que não afirmam o estado
  deste repositório.
- "tool" passa a significar só o que o modelo chama dentro de um cliente.
  Quando significa outro programa, vira "program".
- Dentro dos blocos de evidência movidos, só mudam as palavras de estado,
  os rótulos "Phase" e o cabeçalho de coluna `Observed` das cinco tabelas
  de evidência (README 326, 604 e 613; `hooks/README.md` 24;
  `docs/steering-modes.md` 162), que vira `Evidence`. Essas tabelas têm
  linhas que não são uma sessão do cliente, e suas células não ganham
  palavra de estado.

## Regras e arquivos que mudam o que os agentes leem

Em duas etapas, para a regra nunca dizer algo que ainda não é verdade.

**Junto com a criação de `docs/verification.md` (6 cópias geradas):**

- `rules/docs-parity.md`, linhas 11-15: as três afirmações passam a ser
  separadas "em `docs/verification.md`", e o que precisa de sessão
  autenticada "fica listado como Pending em `docs/verification.md`".
- `rules/guidelines-budget.md:19`: `README.md` vira `docs/verification.md`.
- `skills/reflect/SKILL.md:82`: `README.md` vira `docs/verification.md`.

**Perto do fim, quando a estrutura e `docs/archive/` já existem (12 cópias
geradas):**

- `rules/docs-parity.md`: três itens no topo. O README é a porta de entrada
  e tem no máximo 300 linhas. Cada parte tem uma página. Hashes, versões
  testadas e logs só em `docs/verification.md`; as outras páginas usam uma
  palavra de estado e um link. As linhas 11-15 passam a pedir, para cada
  linha da matriz em `docs/verification.md` e por cliente, qual de
  discovery, activation e effect está Observed, Installed, Documented ou
  Pending, e a proibir Observed sem sessão. Dois itens no fim: usar as
  palavras de `CONTRIBUTING.md`; `docs/archive/` é histórico congelado. Os
  `globs` passam a incluir `CONTRIBUTING.md` e `hooks/README.md`.
- `rules/skill-authoring.md`: um item. Ao adicionar, remover ou renomear uma
  skill, ou mudar o que a descrição diz, atualizar a linha no catálogo e a
  contagem em `## What you get` do README, as linhas em `docs/skills.md`, e
  a entrada e a contagem em `docs/references.md`. Para adicionar ou
  remover, seguir a lista de `CONTRIBUTING.md`.
- `rules/setup-installer.md`: um item. Ao mudar uma opção, um caminho de
  destino ou um nome de seção impresso, atualizar a tabela de opções em
  `docs/installer.md`, a tabela de destinos do README e a página da parte
  que cita esse caminho.
- `rules/guidelines-budget.md:12`: "under 120 lines" vira "95-110 lines",
  que é o que `tests/test_skill_payloads.py` já exige.
- `AGENTS.md`:
  - linha 1: `hardness` vira `harness`;
  - linhas 4-5: o resumo cita as quatro partes que o repositório mantém;
  - linhas 59-64: os resumos das regras (o de `docs-parity` diz "effect");
  - linhas 66-68 e 81-83: passam a dizer que os clientes documentam esse
    carregamento, com link para `docs/verification.md`;
  - "Known client caveats": link para `docs/verification.md`;
  - uma linha nova apontando pessoas para `CONTRIBUTING.md`.
  `AGENTS.md:16` continua apontando para `hooks/README.md`.

## Teste

`tests/test_docs.py`, só com a biblioteca padrão. Nasce no primeiro passo
com a checagem de links e recebe as outras perto do fim.

1. Todo link relativo em `README.md`, `CONTRIBUTING.md`, `docs/*.md` e
   `hooks/README.md` aponta para um arquivo ou pasta que existe no
   repositório. A parte `#fragmento` é ignorada e links só de âncora são
   pulados. Um arquivo da lista que ainda não foi criado (`CONTRIBUTING.md`
   antes do passo 7) não é lido. Um link cujo destino não existe sempre
   falha. `docs/archive/` fica de fora de propósito.
2. `README.md` tem no máximo 300 linhas.
3. Os nomes ligados no catálogo do README são iguais às pastas em `skills/`.
4. Os títulos protegidos existem como linhas literais: os sete de
   `docs/references.md`, os dois de `AGENTS.md`, os três de
   `hooks/README.md`, e os quatro que o README usa como âncora
   (`## How a skill starts` e `## What each skill needs` em
   `docs/skills.md`; `## Turn hooks off` e `## Register temporary files` em
   `docs/hooks.md`).

É o único arquivo novo que não é documentação nem regra.

## Arquivo

- `git mv`, arquivo por arquivo, dos quatro registros antigos:
  `docs/revisao-antigravity-kiro.md` para `docs/archive/`;
  `docs/superpowers/plans/2026-12-01-antigravity-kiro.md` e
  `docs/superpowers/plans/2026-12-03-multi-harness-steering-plan.md` para
  `docs/archive/plans/`;
  `docs/superpowers/specs/2026-12-01-antigravity-kiro-design.md` para
  `docs/archive/specs/`. As pastas
  `docs/superpowers/plans/` e `specs/` não são movidas inteiras, porque
  guardam este desenho e o plano enquanto o trabalho está aberto.
- Cada arquivo arquivado ganha uma linha em inglês no topo dizendo que é um
  registro antigo e não mantido.
- Os links dentro deles são reescritos para resolver a partir do novo lugar:
  dos 22 caminhos absolutos `/Users/...` do plano de 2026-12-03, 21 viram
  caminhos relativos ao arquivo (prefixo `../../../`), com o sufixo `:N`
  virando `#LN`, e o de `CLAUDE.md`, que não é versionado, vira texto; os
  13 links `../` da revisão viram `../../`; os 4 links
  `../../revisao-antigravity-kiro.md` viram
  `../revisao-antigravity-kiro.md`. O resto do texto não muda.
- Antes de arquivar, o que ainda vale sai dos registros para páginas em
  inglês: a linha 382 do plano de 2026-12-01 (as três limitações em
  `docs/installer.md`; o relato do teste em "Earlier runs"); as duas
  verificações em aberto perto da linha 397 (na lista de pendências); as
  duas execuções antigas das linhas 381 e 386 (em "Earlier runs"); a
  dependência de `pty` e de links simbólicos POSIX (em `CONTRIBUTING.md`).
- Ficam só no arquivo, de propósito: a decisão de não empacotar o
  repositório como plugin, o motivo da sondagem `agy plugin --help`, a pasta
  legada `~/.gemini/antigravity/skills/` e o `agy plugin import`.
- Este desenho vai para `docs/archive/specs/` e o plano para
  `docs/archive/plans/` no último passo, com a mesma linha de aviso.

## Ordem de execução

Uma branch nova a partir de `origin/main` (`4c0e0cb`, mesma árvore de
`0c45fc5`) depois de `git fetch`. Os números de linha deste desenho valem
para essa árvore: `wc -l README.md` dá 702. Um pull request, um commit por
passo. Este desenho e o plano entram no primeiro commit da branch, quando o
Felipe pedir o commit.

Cada passo que tira uma seção do README deixa no lugar uma linha com o link
para a página nova, que some quando o topo é reescrito, e conserta os links
internos que apontavam para a seção (README 5 `#quick-start`, 164
`#guidelines`, 169 "Subagents below"). Uma faixa cujo destino só nasce em
um passo posterior fica no README, no lugar onde estava, até esse passo. Um
link para uma página que só nasce em um passo posterior entra no passo que
cria essa página.

| Passo | O que faz | Como se prova |
|---|---|---|
| 1 | Cria `docs/verification.md`. Tira as evidências de README, `hooks/README.md` e `docs/steering-modes.md`, deixando palavra de estado e link. Adiciona `## Support status` ao README. Primeira etapa das regras e sync. Cria `tests/test_docs.py` com a checagem de links. | Os 10 hashes e as 7 versões aparecem em `docs/verification.md`. Nenhum hash fica no README. Em `hooks/README.md` o único hash é `de880b3`. O título `## Verification status` continua lá. Em `hooks/README.md` e `docs/steering-modes.md` não fica nenhuma das 7 versões testadas. Cada ocorrência do inventário está na lista de `docs/verification.md` ou marcada no plano como "não é pendência". Cada trecho tirado neste passo ficou com palavra de estado e link. `rules/guidelines-budget.md:19` e `skills/reflect/SKILL.md:82` citam `docs/verification.md`. `sync --check` e testes passam. |
| 2 | Cria `docs/installer.md`. Transforma "Quick start" em `## Install`, `## Update` e `## Uninstall`. Leva para `hooks/README.md` o que é só de hooks em README 59-104 e 135-151. | Cada opção de `setup.sh:75-88` aparece em `docs/installer.md` e cada descrição foi conferida com `setup.sh`, incluindo subagentes e hooks em `--no-plugins` e `--with-plugins`. As três frases da linha 382 do plano de 2026-12-01 estão lá, com link para "Earlier runs". As seções novas do README não contêm `umask`, `descriptor 9`, `installed.json` nem `SIGTERM`. Em um perfil de teste com caminho físico (`tmp=$(mktemp -d) && home=$(cd "$tmp" && pwd -P)`; no macOS `/var` e `/tmp` são links, e os instaladores recusam um link acima do `HOME`): instalar com `HOME="$home" ./setup.sh --all --no-plugins`, seguir `## Uninstall` ao pé da letra e conferir que os únicos arquivos que sobram são os de configuração de hooks com `{}` e os dois `AGENTS.md` compartilhados com uma linha em branco. As pastas criadas ficam vazias. A pasta temporária é apagada no fim. |
| 3 | Cria `docs/subagents.md` e `docs/guidelines.md`. Acrescenta em `docs/installer.md` o link para `docs/guidelines.md`. | O README não tem mais as seções longas nem `hard link`. A tabela de marcadores conferida com `setup.sh`. |
| 4 | Cria `docs/plugins.md`. Reaponta o parágrafo "Manual options" de `docs/references.md`. | Os oito plugins aparecem e as listas por cliente são iguais às de `setup.sh:796-842`. `docs/references.md` não diz mais "The README points to". |
| 5 | Cria `docs/hooks.md`. Limpa `hooks/README.md`. | Os três títulos protegidos continuam. Todo caminho `hooks/...` citado existe. `hooks/README.md` não tem referência "above" ao bloco removido. Cada interruptor de `## Turn hooks off` conferido com a sua fonte: `--uninstall` e `"enabled": false` com `hooks/install_hooks.py`; `--no-hooks` com `setup.sh`; a confiança em `/hooks` do Codex e `disableAllHooks` do Claude Code com a documentação do cliente. |
| 6 | Escreve o topo do README, `## What you get`, `## Skills`, `## Subagents`, `## Hooks`. Cria `docs/skills.md`. | Os 15 nomes do catálogo são iguais a `ls skills`. As cinco linhas "By name" são iguais aos arquivos com `disable-model-invocation: true`. Cada linha conferida com a skill. A última linha da tabela de hooks está antes da linha 120. |
| 7 | Cria `CONTRIBUTING.md`. Adiciona `## Documentation`, o `## Contributing` curto e o aviso em `## License`. | Os dois títulos de `AGENTS.md` continuam. A lista de adicionar uma skill foi seguida em uma cópia de rascunho até os testes passarem. |
| 8 | Tabela de fonte e licença em `docs/references.md`. Títulos de `docs/steering-modes.md`. | Os sete títulos de `references.md` intactos. O bloco de avisos MIT intocado. A tabela tem 15 skills. Nenhum título de `docs/steering-modes.md` contém "posture" ou "dials". |
| 9 | Arquiva os quatro registros antigos. Cria `docs/archive/README.md`. Adiciona o ponteiro em `CONTRIBUTING.md`. | Todo link relativo em `docs/archive/`, fora de blocos de código, aponta para um arquivo que existe, e nenhum destino começa com `/Users/`. Nenhuma página atual aponta para `docs/archive/`, exceto `CONTRIBUTING.md`. |
| 10 | Segunda etapa das regras, `AGENTS.md`, sync, o resto de `tests/test_docs.py`. | `sync --check` passa. O teste novo passa. Nenhum número de versão de cliente no README (formato `N.N` ou `N.N.N`; "Kiro CLI V3" não conta). Em `AGENTS.md`, cada pendência tem link para `docs/verification.md`. |
| 11 | Conferência dos movimentos, troca de palavras e verificação final. | Antes da troca: o diff ordenado dos movimentos puros não mostra linha perdida, e cada faixa do mapa de linhas foi conferida. Depois da troca: uma busca pelas palavras substituídas nos arquivos cobertos só encontra as exceções listadas; os 10 hashes e as 7 versões ainda aparecem em `docs/verification.md`; a busca do inventário não encontra pendência sem link para lá (no README basta o link para `#support-status`); cada "above" ou "below" aponta para algo no mesmo arquivo. Os títulos protegidos conferidos de novo. `python3 -m unittest discover -s tests`, `sync --check` e `/bin/bash -n setup.sh` passam. `HOME="$home" ./setup.sh --all --dry-run` passa, com `$home` sendo o caminho físico de uma pasta temporária, apagada no fim. Cada item do Anexo B conferido no README final. Cada frase de estado do README corresponde a uma linha de `docs/verification.md`. |
| 12 | Move este desenho para `docs/archive/specs/` e o plano para `docs/archive/plans/`, com a linha de aviso, e os lista em `docs/archive/README.md`. | `git ls-files docs` não mostra `docs/superpowers`. Os quatro comandos do passo 11 passam de novo. |

## Como se prova que nada se perdeu

- **Mapa de linhas.** O plano traz uma tabela com cada faixa de linhas do
  README de hoje (1 a 702) e o destino, mais as faixas que saem de
  `hooks/README.md` e `docs/steering-modes.md`. No fim, cada faixa é
  conferida. Num bloco reescrito, e não só movido, a conferência é frase
  por frase.
- **Hashes e versões.** Os 10 hashes (`71eea18`, `e2ee96a`, `3ba15c3`,
  `714c859`, `323bed8`, `963c788`, `46a52f0`, `b6adab6`, `469a03f`,
  `81a4646`) e as 7 versões testadas (`2.1.334`, `0.173.0`, `2.37.0`,
  `1.5.13`, `1.5.23`, `2.36.0`, `1.4.121`) aparecem em
  `docs/verification.md`. O hash `de880b3` fica em `hooks/README.md`, porque
  identifica um formato de comando antigo no código.
- **Inventário de pendências.** Feito antes de mover qualquer coisa, por
  busca em `README.md`, `hooks/README.md`, `docs/*.md` e `AGENTS.md`, com os
  parágrafos unidos, pelas expressões do Anexo C. Cada ocorrência vira um
  item da lista final ou é marcada no plano como "não é pendência". As
  faixas do Anexo C são o mínimo. As cinco ocorrências sobre termos de
  licença (README 426; `docs/references.md` 113, 126, 295 e 296) são
  marcadas como "não é pendência" e ficam onde estão.
- **Movimentos puros.** Onde o texto só muda de arquivo, um diff ordenado
  das linhas antigas contra as novas, feito antes da troca de palavras. Os
  destinos de links são reescritos para a pasta nova e o diff os ignora.

Mapa por seção, que o plano detalha por bloco. Onde ele e a "Origem" de uma
página diferirem, vale a "Origem".

| README hoje | Assunto | Destino |
|---|---|---|
| 1-7 | Título e navegação | README, reescrito |
| 9-28 | Clone, dry run, comandos | README `## Install`; `docs/installer.md` |
| 30-50 | Requisitos, pergunta de plugins, ordem e falhas | README (resumo); `docs/installer.md` |
| 52-57 | Tabela de destinos | README `## Install` |
| 59-104 | Garantias dos instaladores | `docs/installer.md`; o que é só de hooks em `hooks/README.md`; 73-75 em `docs/subagents.md`; 99-101 em `docs/verification.md` |
| 105-121 | Confiança no Codex, cópias, `.installed-from`, `.bak` | README (`Install`, `Update`); `docs/hooks.md` (105-106); `docs/installer.md` (108-121) |
| 123-133 | Plugins e dry run | `docs/plugins.md`; `docs/installer.md` |
| 135-151 | Instalador de hooks | `hooks/README.md`; 139-143 em `docs/installer.md` |
| 153-187 | What's in here | README `## What you get`; `CONTRIBUTING.md`; `docs/hooks.md` (172-176); `docs/verification.md` (177-181) |
| 188-217 | How it works | `docs/skills.md` |
| 219-331 | Subagents | `docs/subagents.md`; evidências em `docs/verification.md` |
| 333-377 | Guidelines | `docs/guidelines.md` |
| 379-420 | Supported tools | README `## Skills`; `docs/skills.md` |
| 422-427 | Fontes e aviso sobre o material do Akita | README `## License` |
| 429-475 | Plugins I pair with this | `docs/plugins.md`; a observação de 464-466 em `docs/verification.md` |
| 477-633 | Verification | `docs/verification.md`; resumo no README; como rodar os testes em `CONTRIBUTING.md` |
| 635-668 | Suggested, not installed | `docs/plugins.md`; 657 em `docs/verification.md` |
| 670-692 | Contributing | `CONTRIBUTING.md` |
| 694-702 | License | README |

## O que a documentação não resolve

Ficam como pendências de código, separadas deste trabalho:

1. O `setup.sh` não desinstala skills, guidelines, subagentes nem plugins, e
   a desinstalação dos hooks exige um clone.
2. O instalador imprime em português.
3. `setup.sh:852` e `setup.sh:870` apontam para o README; depois desta
   mudança o conteúdo estará em `docs/plugins.md`. A linha "Suggested, not
   installed" na tabela `## Documentation` cobre isso até o código mudar.
   `setup.sh:14` também está desatualizado.
4. `setup.sh:2` e `setup.sh:101` dizem `hardness`.
5. Uma skill removida de `skills/` continua no perfil.
6. No Claude Code não há interruptor por hook que sobreviva a uma
   reinstalação: `disableAllHooks` desliga todos, e apagar uma entrada
   gerenciada vale só até a próxima execução do `setup.sh`.
7. Arquivos de licença ausentes, já anotados em `docs/references.md`.

## Decisões minhas, para o Felipe conferir

1. **Entender primeiro, instalar depois.** O primeiro comando de instalação
   passa da linha 11 para perto da linha 135. É a ordem que você aprovou. O
   link `Install` é o primeiro da navegação e a introdução cita `--dry-run`.
   A alternativa é um bloco "Quick start" de dez linhas logo depois da
   introdução. Com ele o README vai a cerca de 280 linhas e o limite do
   objetivo 1 sobe de 120 para 130.
2. **README com cerca de 270 linhas.** A versão que te mostrei antes tinha
   cerca de 217, mas deixava subagentes e hooks sem seção própria e a
   instalação sem dizer o que muda no perfil. O teto na regra é 300.
3. **`hooks/README.md` não é movido.** Crio uma página curta de uso,
   `docs/hooks.md`, e a referência técnica continua ao lado do código.
4. **Um teste novo**, `tests/test_docs.py`.
5. **Itens novos em três regras** e `globs` mais largos em
   `rules/docs-parity.md`. `rules/guidelines-budget.md:12` passa a dizer
   95-110 linhas, para concordar com o teste que já existe.
6. **`AGENTS.md`**: a grafia `harness` na linha 1, os resumos nas linhas
   4-5 e 59-64, o texto das linhas 66-68 e 81-83, e dois ponteiros novos.
7. **Uma frase em `skills/reflect/SKILL.md`.** Muda o que é instalado na
   próxima execução do `setup.sh`.
8. **O vocabulário inteiro**, incluindo as quatro palavras de estado e as
   células do Kiro, que passam de "Slash or description" para "By name or by
   request".
9. **Os arquivos arquivados** ganham uma linha de aviso em inglês e têm os
   links consertados. O resto do texto deles não muda.
10. **Uma branch a partir de `origin/main`, um pull request, um commit por
    passo.**
11. **Este desenho fica em português** em `docs/superpowers/` e é arquivado
    no fim.

## O que só o Felipe pode confirmar

1. O segundo parágrafo do Anexo A, que explica por que o repositório existe.
   Ele foi montado com fatos do repositório, mas o Felipe nunca escreveu
   esse motivo em lugar nenhum.
2. As 15 descrições de uma linha do catálogo, em especial `ub-mode`,
   `teach`, `grill-me` e `grill-with-docs`.

## O que fica para quem implementa

- A redação das seções do README e das páginas além do Anexo A, seguindo o
  vocabulário e a regra de um lugar por fato.
- A ordem interna de cada página, quando "Detalhe por página" não diz.
- O formato do teste.

## Anexo A: texto proposto para o README

A ordem é a da tabela "README". `## Install`, `## Update` e `## Uninstall`
entram entre `## Hooks` e `## Support status`; `## Documentation`,
`## Contributing` e `## License` vêm depois. Nenhuma dessas seis está
redigida aqui.

```markdown
# Gonzales Skills Harness

Skills, coding guidelines, subagents and hooks curated by Felipe Gonzales for
four AI coding clients: Claude Code, Codex, Kiro and Google Antigravity. Most
of the skills come from other authors, unchanged or adapted, and keep their
original terms: [References](docs/references.md).

Setting this up by hand means finding each skill, copying it into the folder
your client reads, and writing the subagent and hook files in that client's
format. Here one installer, `setup.sh`, writes them into your profile: the
folders these clients read in your home directory, such as `~/.claude`. They
go into your profile, not into a project, so you install once instead of
once per repository, and `--dry-run` shows what would change first. With
more than one client, the same source produces the right files for each.

Claude Code and Codex were observed loading the installed guidelines and one
skill, listing the four subagents and starting one of them, and running a
hook, in non-interactive sessions where a scripted mock API answered in
place of a real model. So nothing here measures whether a model follows the
instructions. For Kiro and Antigravity the tests check the installed files
only; no signed-in session has been run yet.
[Support status](#support-status)

[Install](#install) · [What you get](#what-you-get) · [Skills](#skills) ·
[Subagents](#subagents) · [Hooks](#hooks) · [Update](#update) ·
[Uninstall](#uninstall) · [Support status](#support-status) ·
[Documentation](#documentation) · [Contributing](#contributing) ·
[License](#license)

## What you get

| Part | What it is | Details |
|---|---|---|
| Skills | 15 sets of instructions, each for one kind of task. A client loads a skill when you call it by name, or when the model decides your request matches its description | [Skills](docs/skills.md) |
| Guidelines | One short file of five coding principles (think before coding, simplicity first, surgical changes, goal-driven execution, clean up temporary work), installed where each client reads its always-on instructions | [Guidelines](docs/guidelines.md) |
| Subagents | Four helper agents. The main agent hands one task to a subagent, which works in its own context and returns only its report | [Subagents](docs/subagents.md) |
| Hooks | Scripts a client runs by itself at fixed events, so they do not depend on the model remembering an instruction. Three are installed for every client and a fourth for Claude Code only | [Hooks](docs/hooks.md) |
| Plugins | Third-party packages, not part of this repository. Not installed unless you ask: pass `--with-plugins`, or answer `y` when setup asks in a terminal. Setup then has each client's own CLI install them (8 each for Claude Code and Codex, 2 each for Kiro and Antigravity) | [Plugins](docs/plugins.md) |

`ub-mode` is this collection's default way of changing code: first make it
work, then make it right, then practice (the habits around the change: a
short log of decisions, cleaning up, committing only when asked). It is a
skill you can call, and the guidelines carry a short version of it, so that
short version is installed with the always-on instructions whether or not
you call the skill.

`rules/` is not installed. It holds rules for work on this repository.

## Skills

A skill starts in one of two ways:

- **By name.** You type it: `/reflect` in Claude Code, `$reflect` in Codex.
  Kiro and Antigravity document `/name`.
- **By request.** The model loads the skill when it decides your request
  matches the skill's description.

Five skills are set to start by name only: `grill-me`, `grill-with-docs`,
`handoff`, `teach` and `reflect`. Claude Code and Codex read that setting,
and it was observed working for `reflect` in both. Kiro documents both
`/name` and matching by description for skills, so there these five may also
start by request. Antigravity documents the setting only for skills inside a
plugin; its effect on these installed skills is pending.
[How a skill starts in each client](docs/skills.md#how-a-skill-starts) ·
[Support status](#support-status)

| Skill | What it does | Starts |
|---|---|---|
| [ub-mode](skills/ub-mode/SKILL.md) | The default coding discipline. Every non-trivial code change follows first make it work, then make it right, then practice | By name or request |
| [verification-planning](skills/verification-planning/SKILL.md) | Plans how a non-trivial code change will be proven, before it is implemented | By name or request |
| [research](skills/research/SKILL.md) | Investigates a question against primary sources and saves the findings as a Markdown file in the repository | By name or request |
| [codebase-design](skills/codebase-design/SKILL.md) | A shared vocabulary for designing a module's interface and making code easier to test | By name or request |
| [domain-modeling](skills/domain-modeling/SKILL.md) | Builds and sharpens a project's vocabulary: a `GLOSSARY.md` and records of architecture decisions | By name or request |
| [grilling](skills/grilling/SKILL.md) | Interviews you relentlessly about a plan, decision or idea to stress-test it | By name or request |
| [grill-me](skills/grill-me/SKILL.md) | A by-name entry point to `grilling`: it starts the same interview | By name |
| [grill-with-docs](skills/grill-with-docs/SKILL.md) | A by-name entry point to `grilling` that also records decisions and glossary terms as you go, using `domain-modeling` | By name |
| [handoff](skills/handoff/SKILL.md) | Compacts the current conversation into a handoff document for another agent to pick up | By name |
| [teach](skills/teach/SKILL.md) | Teaches you a new skill or concept over several sessions, as short HTML lessons. It keeps the lessons, notes and your progress as files in the folder where you start it | By name |
| [reflect](skills/reflect/SKILL.md) | Reviews recent work for repeated friction and proposes the smallest change to your instructions, path-scoped rules, skills, subagents or hooks, or no change. It waits for your approval before writing | By name |
| [diagram-design](skills/diagram-design/SKILL.md) | Draws diagrams as self-contained HTML with inline SVG, with PNG or SVG export on request | By name or request |
| [drawio](skills/drawio/SKILL.md) | Generates editable `.drawio` files for draw.io, with optional PNG, SVG or PDF export | By name or request |
| [frontend-design](skills/frontend-design/SKILL.md) | Guides distinctive, intentional visual design when you build a new UI or reshape an existing one | By name or request |
| [skill-creator](skills/skill-creator/SKILL.md) | Creates, improves and measures skills | By name or request |

Use `drawio` for a `.drawio` file you keep editing in draw.io or a diagram
with AWS icons. Use `diagram-design` for HTML with inline SVG. Some skills
need other programs for part of what they do, for example the draw.io
desktop app for `drawio` exports.
[What each skill needs](docs/skills.md#what-each-skill-needs)

## Subagents

| Subagent | What it does | Can | Used by |
|---|---|---|---|
| `researcher` | Investigates one question against primary sources and returns one cited report | Read, web | The `research` skill |
| `coding-worker` | Implements, fixes or refactors one scoped change, tests first, and reports the diff and the evidence | Read, write, shell | Any delegated coding task |
| `verifier` | Runs the planned checks in a clean context and reports what it found. Its instructions forbid editing the code under test | Read, shell | The `verification-planning` skill |
| `interface-designer` | Proposes one alternative interface for a module, without writing code | Read | The `codebase-design` skill |

The Can column was observed being enforced in Claude Code, where shell
access can still write files. Kiro and Antigravity document it, and no
session has confirmed it yet. Codex does not enforce it: there a subagent
has every tool of the session that called it.
[Subagents](docs/subagents.md) · [Support status](#support-status)

## Hooks

| Hook | Runs | What it does | Installed for |
|---|---|---|---|
| Git guard | Before a shell command | Denies a `git commit` or `gh pr create` command whose message credits an AI. For a push to the default branch, or one whose destination or default branch it cannot work out locally, Claude Code and Antigravity ask you to confirm and Codex and Kiro deny it | All four |
| Diagram validator | After a file is written | Checks `.drawio` files and `diagram-design` HTML with the validators bundled in those two skills. It runs after the file is written, so it cannot stop the write. The report is returned to the agent in Claude Code and Codex, shown as a warning in Kiro, and in Antigravity only printed to stderr | All four |
| Scratch reminder | When the agent stops | Reminds the agent once about temporary files listed in the session's scratch registry that still exist. Silent in a default session: setup creates no registry | All four |
| PreCompact snapshot | Before Claude Code compacts a conversation | Saves a small record (branch, commit, `git status`) in a private temporary folder. Nothing reads it back; it is a record you can open yourself | Claude Code |

In Codex a hook runs only after you review and trust it in `/hooks`, and
again whenever its definition changes. So far a hook has been seen running
inside a client only in Claude Code (Git guard, scratch reminder) and in
Codex (Git guard).
[How to turn hooks off](docs/hooks.md#turn-hooks-off) ·
[Register temporary files](docs/hooks.md#register-temporary-files) ·
[Support status](#support-status)

## Support status

| Client | Observed | Still pending |
|---|---|---|
| Claude Code | Guidelines, `reflect`, the four subagents listed and `researcher` started, the Git guard and the scratch reminder | A real model following them, including a skill starting by request. Interactive sessions. The other hooks in a session |
| Codex | Guidelines, `reflect`, the four subagents listed and `researcher` started, and the Git guard after it was trusted in `/hooks` | A real model following them, including a skill starting by request. The other hooks in a session |
| Kiro | Nothing in a session. Tests check the files setup writes | Everything that needs a signed-in session |
| Antigravity | Nothing in a session. Tests check the files setup writes | Everything that needs a signed-in session |

Observed means the client loaded or ran it in a session. Unless a row says
otherwise, that session was backed by a mock API. It does not measure
whether a real model follows the instructions. The Kiro subagent and hook
files are written for the Kiro CLI V3 engine; the older engine skips three
of the four subagents. [Verification status](docs/verification.md)
```

## Anexo B: perguntas e tarefas da auditoria

Perguntas de um visitante. "Hoje" é o resultado da leitura do README atual.

| # | Pergunta | Hoje | Onde no README novo |
|---|---|---|---|
| 1 | O que é este repositório, em uma frase? | em parte | primeiro parágrafo |
| 2 | Que problema resolve, e por que eu usaria em vez de configurar à mão? | não | segundo parágrafo |
| 3 | O que é skill, guideline, subagente, hook e rule aqui? | em parte | `What you get` |
| 4 | O que o instalador muda na minha máquina, e dá para desfazer? | em parte | `Install`, `Uninstall` |
| 5 | O que cada uma das 15 skills faz? | não | `Skills` |
| 6 | Depois de instalar, como uso uma skill no meu cliente? | em parte | `Skills` |
| 7 | Posso instalar só uma parte? | sim | `Install` |
| 8 | Como atualizo, e como desinstalo tudo? | em parte | `Update`, `Uninstall` |
| 9 | Funciona no meu cliente, e o quanto isso foi testado? | sim | terceiro parágrafo, `Support status` |
| 10 | Onde acho mais detalhe sobre uma parte? | em parte | `What you get`, `Documentation` |
| 11 | Quem fez isto e de onde vêm as skills? | em parte | primeiro parágrafo, `License` |

Tarefas de quem instalou ou vai instalar.

| # | Tarefa | Hoje | Onde depois |
|---|---|---|---|
| 1 | Só Codex: skills e guidelines, sem hooks nem subagentes, com prévia | sim, lendo uma seção | README `Install` |
| 2 | Diagrama editável no draw.io: qual skill, e como chamar no Kiro | em parte | README `Skills` |
| 3 | Diferença entre `grilling`, `grill-me` e `grill-with-docs` | em parte | README `Skills` |
| 4 | Remover tudo o que o instalador pôs no perfil | em parte | README `Uninstall` |
| 5 | Editei uma skill dentro de `~/.claude/skills`. O que acontece na próxima execução? | sim, procurando | README `Update` |
| 6 | O que os hooks bloqueiam, e como desligo um? | em parte | README `Hooks` e um clique: `docs/hooks.md` |
| 7 | O que é `ub-mode`, e por que ele entra nas minhas instruções globais? | em parte | README `What you get` |
| 8 | Para que servem os quatro subagentes? | em parte | README `Subagents` |
| 9 | Uso Kiro. O suporte foi verificado? | sim, lendo uma seção | README `Support status` |
| 10 | Adicionar minha skill e enviar um pull request | em parte | um clique: `CONTRIBUTING.md` |
| 11 | O repositório recebeu commits. Como atualizo o que está instalado? | sim, procurando | README `Update` |
| 12 | O que a skill `reflect` faz, e ela escreve nos meus arquivos? | sim, lendo uma seção | README `Skills` |
| 13 | Preciso de Python? Qual versão, e para quê? | sim, de imediato | README `Install` |
| 14 | De onde vêm as skills, e sob qual licença posso reutilizar? | sim, lendo uma seção | um clique: `docs/references.md` |

## Anexo C: origem das evidências e do inventário de pendências

**Expressões da busca.** pending, unverified, unconfirmed, unmeasured, not
measured, not exercised, not been observed, not repeated, not checked, still
need, tested only, stand-in, reserved for, stopped at sign-in, documentation
only. As ocorrências de "unconfirmed" e "unverified" sobre licença são
dúvidas de licença, não pendências de verificação.

**Faixas mínimas do inventário de pendências.**

- `README.md`: 99-101, 177-181, 263-267, 285, 310-312, 322-323, 326-331,
  376-377, 394-396, 416-419 e a seção 477-633 inteira.
- `hooks/README.md`: 22, 26-29, 220-225, 241, 273-274, 404-406, 410-411.
- `docs/steering-modes.md`: 83-85, 123-124, 135-136, 164-167.
- `AGENTS.md`: 66-68, 81-83, 88-97.
- Plano de 2026-12-01: as duas verificações perto da linha 397.

**Origem do texto de `docs/verification.md`.**

- `README.md`: 99-101, 177-181, 318-331, a observação de 464-466, 477-633,
  657.
- `hooks/README.md`: 19-53, 200-202, 220-225, 238-241, 273-274, 404-406.
- `docs/steering-modes.md`: 54-55, 83-88, 104-106, 123-124, 135-136,
  160-167.
- Plano de 2026-12-01: 381, 386 e as duas verificações perto da linha 397.
