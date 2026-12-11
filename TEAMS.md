# Como delegamos neste repositório

Quem recebe o pedido na thread principal lidera a entrega. Resolva ali uma
tarefa que você consegue fazer e conferir numa única etapa. Delegue
quando houver uma pergunta independente, uma parte da mudança com limites
claros ou uma revisão que ganhe com um segundo olhar.

## Quem faz o quê

| Papel | Quando chamar | O que deve voltar |
|---|---|---|
| Líder da thread | Recebe o pedido, define o critério de aceite, distribui as partes e integra o resultado. Pode implementar uma parte. | Entrega conjunta, verificações e decisões que ainda dependem da pessoa. |
| `researcher` | Uma decisão depende de documentação ou de outra fonte primária. Trabalha em leitura. | Resposta à pergunta, fontes e limites do que conseguiu confirmar. |
| `interface-designer` | Precisamos comparar interfaces para um módulo. Recebe uma restrição de design e trabalha em leitura. | Uma proposta de interface, um exemplo de uso e o custo da escolha. |
| `coding-worker` | Há uma mudança delimitada, com arquivos e critério de aceite conhecidos. | Diff, verificações executadas e decisões de implementação. |
| `verifier` | O diff está disponível e precisamos conferir o comportamento. Preserva os arquivos sob revisão. | Comandos, resultados e, para uma falha, passos, resultado esperado e obtido. |

Os quatro nomes correspondem aos agentes da coleção. Em uma delegação pelo
T3 Code, escreva o papel no pedido mesmo que já tenha escolhido o modelo.
Indique o escopo de escrita no brief e respeite as permissões da sessão.
[Definições e permissões por cliente](docs/subagents.md)

## O que enviar ao agente

Escreva o pedido de modo que o agente consiga começar em uma conversa vazia.
Use estes sete campos e preencha `CONTEXT` com caminhos e decisões que ele
consiga consultar no checkout que vai receber.

```text
BRIEF FOR   Destinatário. Inclua provedor ou modelo quando a pessoa escolher um.
ROLE        Papel e responsabilidade nesta tarefa.
GOAL        Resultado que o agente deve produzir.
CONTEXT     TEAMS.md, arquivos, estado do diff ou branch e decisões já tomadas.
DONE WHEN   Teste, comando ou observação que demonstra o resultado.
DO NOT      Limites de escrita e ações fora do escopo.
RETURN      Formato da entrega, evidências e dúvidas em aberto.
```

Para implementação ou verificação de código, inclua o contrato `ub-mode` das
guidelines quando o agente receber apenas o brief. Os agentes nativos
`coding-worker` e `verifier` já o trazem no próprio prompt. Em toda delegação,
peça a remoção dos temporários criados pelo agente e confira o retorno.
[Guidelines](guidelines/AGENTS.md)

## Como integrar o retorno

- Dê a cada parte um responsável. Se dois agentes precisam escrever ao mesmo
  tempo, use worktrees separadas e informe a base de cada uma. Se a segunda
  tarefa depende da primeira, entregue o diff ou a revisão exata antes de
  iniciá-la. Um arquivo ainda só presente na worktree do líder precisa ser
  fornecido no brief ou examinado no checkout compartilhado.
- Confira o resultado de `DONE WHEN` antes de incorporar a parte. Encaminhe
  um achado ao responsável pelo arquivo, com os passos que o demonstram.
  Quando a correção mudar o comportamento, verifique de novo no conjunto
  integrado. Se a mesma dúvida persistir, descreva a decisão que falta.
- Entregue à pessoa o diff conjunto, as evidências e o que ficou pendente.
  Commit e push seguem a autorização do pedido. [Instruções do projeto](AGENTS.md)
