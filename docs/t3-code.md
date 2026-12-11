# Guia de uso do T3 Code

Use uma thread principal para acompanhar uma entrega. Ela pode continuar no
mesmo modelo enquanto outro agente pesquisa, implementa ou verifica uma
parte do trabalho. Neste repositório, o ambiente do T3 Code reúne os MCPs
comuns e o `TEAMS.md` descreve o trabalho que você pode delegar.

## Cadastre cada MCP uma vez por ambiente

Se você usa Context7 tanto no Claude Code quanto no Codex dentro do T3 Code,
mantenha **um cadastro de `context7` no ambiente do T3 Code**. Nome, comando
ou URL e credencial ficam em **Settings → Tools**. Quando a credencial mudar,
atualize esse cadastro. Para um servidor usado por um único projeto, faça o
cadastro no projeto. Se o projeto só precisa desligar um servidor herdado,
desative-o pelo mesmo nome. Informar um novo comando ou URL nesse nome
substitui o servidor do ambiente para aquele projeto. [MCP por ambiente e projeto](https://github.com/pingdotgg/t3code/blob/main/docs/user/tools.md)

Se o servidor já está cadastrado nos clientes, migre um cliente por vez.

1. Em **Settings → Tools → Found in your agents**, localize o servidor e use
   **Add** uma vez. O T3 Code copia a definição e preserva referências a
   variáveis. Para chaves que estavam gravadas diretamente, use o campo
   **Secret**. Para OAuth, faça o login no T3 Code.
2. Desative temporariamente a cópia nativa em um cliente e abra uma nova
   sessão dele pelo T3 Code, ou use **Restart agent session** na paleta.
   Peça uma leitura identificável, por exemplo, consultar no Context7 a
   documentação de uma biblioteca do projeto. Confira no registro de atividade
   qual ferramenta foi chamada e se ela devolveu a documentação.
3. Repita a leitura no segundo harness antes de aposentar sua cópia local.
   O T3 Code preserva os arquivos nativos e os servidores ali definidos
   continuam disponíveis. Se você também abre um cliente diretamente no
   terminal, considere esse uso ao decidir quais cadastros locais retirar.
   [Importação e autenticação](https://github.com/pingdotgg/t3code/blob/main/docs/user/tools.md) · [Reinício da sessão](https://github.com/pingdotgg/t3code/blob/main/docs/user/composer.md#commands-and-skills)

Claude Code e Codex recebem os servidores habilitados pelo T3 Code. Kiro e
Antigravity os recebem pelo protocolo ACP. Se o agente ACP não aceitar
servidores por URL, ele ainda recebe os servidores por comando e aqueles
nos quais o T3 Code se autenticou pelo **MCP gateway**. Se faltar uma
ferramenta, confira a exceção do projeto, o aviso **Sign in** e o log do
servidor para variáveis ausentes antes de criar outro cadastro.
[Compatibilidade dos clientes](https://github.com/pingdotgg/t3code/blob/main/docs/user/tools.md#mcp-servers)

**Um cadastro único ainda pode iniciar vários processos.** Um MCP local
iniciado por comando pode rodar uma vez por sessão. Quando o trabalho em
paralelo pesar na máquina, compare processos e memória com o líder sozinho
e depois com os filhos ativos em **Settings → Maintenance → Diagnostics**.
Desative para o projeto os servidores que a tarefa dispensa. Essa é a
aplicação prática da seção 2.4 do artigo de Codez. [Diagnóstico do ambiente](https://github.com/pingdotgg/t3code/blob/main/docs/user/diagnostics.md#diagnostics-view) · [Artigo de Codez](https://x.com/0xCodez/status/2124586834072330269)

## Escreva o `TEAMS.md` a partir do trabalho da equipe

Comece com uma tarefa recorrente. Quem decide se ela terminou? Quem precisa
editar arquivos? Quem consegue verificar o resultado sem ter participado da
mudança? Escreva uma linha por papel dizendo quando chamá-lo, o que ele
pode alterar e qual evidência deve devolver. Depois registre como o líder
repassa a tarefa e como confere o trabalho integrado. Se a equipe
precisar de um redator, por exemplo, delimite os arquivos de documentação e
peça como retorno o trecho que o usuário passará a seguir.

O artigo usa `TEAM.md` no singular. Aqui o arquivo é `TEAMS.md`, na raiz.
Nele estão os quatro agentes da coleção, seus papéis e o modelo dos sete
campos do brief. Escolha o modelo de acordo com a tarefa e com os provedores
disponíveis. O mesmo papel de verificação pode ser atribuído a outro modelo
sem reescrever a carta. Codez propõe até três rodadas de revisão e quatro
repasses entre agentes. Se adotar um limite, defina também o que o líder
traz à pessoa quando o atingir, como o teste que continua falhando ou as
duas interpretações do requisito. [Carta deste repositório](../TEAMS.md) · [Papéis dos subagentes](subagents.md) · [Codez, seção 3](https://x.com/0xCodez/status/2124586834072330269)

Para adotar a carta em outro repositório, coloque a instrução abaixo no
`AGENTS.md` ou no steering que o projeto carrega em toda sessão.

> Antes de delegar, leia o `TEAMS.md` na raiz do projeto e leve as decisões
> relevantes para o brief.

Aqui a referência já está no `AGENTS.md`. Um `CLAUDE.md` pessoal na raiz
pode importar esse mapa com `@AGENTS.md`. As
guidelines desta coleção também levam a referência condicional às regras do
Claude Code, ao `AGENTS.md` de perfil do Codex e do Antigravity e ao steering
do Kiro. Assim, a pessoa pode pedir a delegação sem colar a carta em cada
prompt. [Mapa do projeto](../AGENTS.md#claudemd-coexistence) · [Destinos das guidelines](guidelines.md#where-each-client-reads-the-guidelines) · [Estado da verificação](verification.md#pending-checks)

## Conduza uma entrega com o líder

Em **New thread**, escolha o projeto e confira a branch, o modelo e o modo
de permissão. Diga ao líder qual resultado você quer conferir, como neste
pedido sobre o instalador da coleção.

> Verifique se o dry-run do instalador preserva um perfil temporário cujo
> caminho contém espaços. Se houver uma falha, delegue a correção em uma
> worktree própria. Peça uma verificação independente sobre a versão final.
> Quero o comando, a comparação do perfil antes e depois e o diff.

Se quiser escolher o modelo de uma parte, digite `@` e selecione uma opção
do ambiente, por exemplo `@opus` para a implementação. A menção escolhe o
destinatário da delegação. O seletor da thread continua controlando o modelo
do líder. Para uma tarefa dentro do mesmo provedor, o líder pode usar um
subagente nativo. Peça delegação pelo T3 Code (`delegate_task`) quando quiser
outro provedor, trabalho em segundo plano ou uma worktree isolada. [Threads](https://github.com/pingdotgg/t3code/blob/main/docs/user/thread-sidebar.md#start-a-thread) · [Subagentes e menções](https://github.com/pingdotgg/t3code/blob/main/docs/user/subagents.md) · [Codez, seção 4](https://x.com/0xCodez/status/2124586834072330269)

Um filho iniciado com `delegate_task` recebe apenas o brief da tarefa, sem o
histórico da conversa. O checkout compartilhado inclui as edições locais do
líder. Uma worktree delegada nasce no commit do líder. Para revisar um diff
ainda sem commit, use o checkout que contém a edição ou forneça o patch.
Este seria o brief de verificação para o pedido acima. [Contrato da delegação](https://github.com/pingdotgg/t3code/blob/main/apps/server/src/mcp/toolkits/orchestrator/tools.ts) · [Isolamento do checkout](https://github.com/pingdotgg/t3code/blob/main/packages/contracts/src/orchestratorMcp.ts)

```text
BRIEF FOR   verifier, no checkout compartilhado com o diff final.
ROLE        Verificador. Siga o contrato ub-mode de guidelines/AGENTS.md.
GOAL        Confirmar que o dry-run preserva um perfil com espaços no caminho.
CONTEXT     Leia TEAMS.md, setup.sh e tests/test_setup.py. Execute a edição
            local de ./setup.sh --all --dry-run em um perfil temporário.
DONE WHEN   O comando retorna 0. A lista de arquivos e seus conteúdos
            permanecem idênticos no perfil de teste antes e depois do dry-run.
DO NOT      Editar o código sob revisão ou usar o perfil real.
RETURN      Comando, código de saída, comparação antes/depois e divergências.
            Remova os seus temporários e confirme a limpeza.
```

Para sustentar a tarefa entre turnos, use `/goal <critério>` em Claude Code,
Codex ou OpenCode 2.2.5+. Antigravity oferece a meta quando o runtime tem
suporte. Em outros casos, escreva o critério no pedido inicial.
[Metas no T3 Code](https://github.com/pingdotgg/t3code/blob/main/docs/user/composer.md#goals) · [Metas no Antigravity](https://github.com/pingdotgg/t3code/blob/main/docs/user/providers-antigravity.md#models-planning-and-goals)

Abra o cartão do filho ou o painel **Agents** para acompanhar o trabalho.
Um filho delegado tem conversa própria e suas aprovações também aparecem
no líder. Para orientar um subagente nativo, fale com o líder. Para tirar
uma dúvida enquanto ele continua, use `/btw` ou `/side` na web ou no
desktop. Por exemplo, `/btw Como o teste detecta um arquivo novo no perfil?`.
[Acompanhamento e aprovações](https://github.com/pingdotgg/t3code/blob/main/docs/user/subagents.md) · [Conversas laterais](https://github.com/pingdotgg/t3code/blob/main/docs/user/thread-sidebar.md#side-chats)

Na entrega, abra **Diff → Uncommitted** para conferir as edições pendentes
ou **Changes** para comparar a branch com a base. No exemplo, abra também
a chamada do teste e confira a comparação do perfil. O código de saída `0`
sozinho deixaria passar uma alteração indevida. Se encontrar uma
divergência, selecione a linha no diff e devolva ao líder o comportamento
esperado. [Revisão de diffs](https://github.com/pingdotgg/t3code/blob/main/docs/user/diffs.md) · [Registro de atividade](https://github.com/pingdotgg/t3code/blob/main/docs/user/activity-log.md)
