> Archived record, not maintained. It describes the repository as it was on its date; links and line numbers may no longer match.

# Google Antigravity e plugins do Kiro — Implementation Plan

> **For agentic workers:** executar tarefa por tarefa com `superpowers:executing-plans` na sessão atual ou, quando houver delegação, com `superpowers:subagent-driven-development`. Aplicar `ub-mode` a cada mudança de código. As caixas acompanham o progresso.

**Goal:** tornar o Antigravity selecionável no instalador e instalar os plugins oficiais pedidos para Antigravity e Kiro, preservando o conteúdo do usuário e informando falhas.

**Architecture:** manter `setup.sh` como entrada única. Reaproveitar a cópia das skills e a atualização das guidelines. Deixar cada CLI instalar seus próprios pacotes, com um resultado final comum aos quatro aplicativos.

**Tech Stack:** Bash compatível com o `/bin/bash` 3.2 do macOS, utilitários já usados no projeto, Python 3 da biblioteca padrão para testes e CLIs dos fornecedores para o aceite real.

**Spec:** [Suporte ao Google Antigravity e plugins do Kiro](../specs/2026-12-01-antigravity-kiro-design.md). As linhas citadas abaixo correspondem ao commit `a94144f`. [Revisão que fundamenta o plano](../revisao-antigravity-kiro.md)

## Global Constraints

- `skills/` é a fonte canônica. Distribuir as 14 skills atuais como cópias globais com `.installed-from`, referências e scripts. Manter `reflect` exclusiva do OpenCode.
- No Antigravity, usar `.agents/skills/`, `~/.gemini/config/skills/` e `~/.gemini/AGENTS.md`. No Kiro, usar `.kiro/skills/`, `~/.kiro/skills/` e `~/.kiro/steering/project-guidelines.md`. Preservar os destinos de Claude Code e Codex.
- Manter a opção `4` para “Todas”. `--all` passa a incluir quatro aplicativos. `--no-plugins` e `--dry-run` fazem zero chamadas às CLIs dos fornecedores.
- Preservar os bytes fora do bloco de guidelines. Marcadores malformados devem produzir erro antes de gravar o arquivo afetado.
- O corpo UTF-8 de `diagram-design/SKILL.md` e `skill-creator/SKILL.md` deve caber em 24.000 bytes. Conservar as instruções e as dependências de execução.
- Antigravity instala `context7`, `stripe` e `superpowers`. Kiro instala `context7`, `stripe` e `terraform`. Detectar a capacidade pelo subcomando disponível. Kiro CLI 2.25.0 já instala Powers, o motor V3 os carrega em chat e a IDE 1.4.26 ou posterior os exibe.
- Testes automatizados usam diretórios descartáveis e fornecedores simulados. Reservar catálogos autenticados e ativação em chat para a tarefa 6. Pela convenção do projeto, commit e push dependem de solicitação.

---

## Arquivos e sequência

| Tarefa | Arquivos | Entrega verificável |
|---|---|---|
| 1 | `setup.sh`, novo `tests/test_setup.py` | Preservação de dados nas quatro variantes de destino, exercitada primeiro pelo caminho existente do Codex |
| 2 | `setup.sh`, `tests/test_setup.py`, quick start do `README.md` | Antigravity no menu, nas flags, na cópia global e na simulação |
| 3 | `skills/diagram-design/SKILL.md`, `skills/skill-creator/SKILL.md`, quatro referências listadas abaixo, novo `tests/test_skill_payloads.py` | As 14 skills passam no validador real, e as duas longas preservam suas instruções |
| 4 | `setup.sh`, `tests/test_setup.py` | Erros individuais e de marketplace ficam visíveis no resultado de Claude Code e Codex |
| 5 | `setup.sh`, `tests/test_setup.py` | Kiro e Antigravity entram no fluxo opcional com seus seis comandos de instalação |
| 6 | Tabelas de skills e plugins do `README.md` | Matriz dos nove itens e aceite de descoberta e ativação por versão e aplicativo |

Executar 1 antes de 2 para proteger o arquivo compartilhado do Antigravity desde a primeira escrita. A reorganização de conteúdo da tarefa 3 é independente do despacho de plugins. A tarefa 5 usa a seleção da tarefa 2 e o tratamento de resultados da tarefa 4. A tarefa 6 fecha o aceite das anteriores.

### Tarefa 1 — Preservar os bytes do arquivo de guidelines

**Arquivos.** Alterar `install_guidelines` em `setup.sh` nas linhas 214–274. Criar `tests/test_setup.py`. **Interface.** Manter `install_guidelines <label> <dest>` e o gerador `guidelines_block`. Retornar zero para criar, anexar, substituir ou dispensar uma escrita idêntica. Em arquivo malformado, emitir caminho e motivo em stderr e retornar erro.

- [x] Criar o executor abaixo. Usar somente utilitários do sistema explicitamente listados no `PATH` do processo filho. As quatro CLIs falsas entram nesse diretório na tarefa 4. Assim, mesmo um teste de “CLI ausente” roda numa máquina que tenha a CLI real instalada.

```python
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
START = b"<!-- project-guidelines:start -->"
END = b"<!-- project-guidelines:end -->"

class SetupTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.profile = self.work / "profile"
        self.bin = self.work / "bin"
        self.profile.mkdir()
        self.bin.mkdir()
        commands = "awk basename bash cat cmp cp date diff dirname find grep head mkdir mktemp mv readlink rm sed tail tr wc"
        for name in commands.split():
            (self.bin / name).symlink_to(shutil.which(name, path=os.defpath))
        self.env = {"HOME": str(self.profile), "PATH": str(self.bin),
                    "TMPDIR": str(self.work), "LC_ALL": "C"}

    def setup_cli(self, *args, input_text=""):
        return subprocess.run([str(ROOT / "setup.sh"), *args], cwd=ROOT,
                              env=self.env, input=input_text, capture_output=True,
                              text=True, timeout=30)

if __name__ == "__main__":
    unittest.main()
```

- [x] Acrescentar o teste abaixo à classe. Rodar `python3 -B tests/test_setup.py SetupTests.test_malformed_guidelines`. Na base atual o caso invertido retorna zero e descarta o texto posterior.

```python
def test_malformed_guidelines(self):
    dest = self.profile / ".codex/AGENTS.md"
    dest.parent.mkdir()
    cases = (END + b"\n" + START, START, END,
             START + b"\n" + END + b"\n" + START + b"\n" + END,
             START + b"\n" + START + b"\n" + END,
             b"texto " + START + b"\n" + END)
    for markers in cases:
        for flags in ((), ("--dry-run",)):
            with self.subTest(markers=markers, flags=flags):
                original = b"antes\r\n" + markers + b"\ndepois sem quebra"
                dest.write_bytes(original)
                result = self.setup_cli("--codex", "--no-plugins", *flags)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(str(dest), result.stderr)
                self.assertEqual(dest.read_bytes(), original)
```

- [x] Acrescentar `test_valid_guidelines` para arquivo ausente, sem marcadores e com um único par. Para o último, usar prefixo `b"notas\r\n"`, bloco antigo, marcador de fim e sufixos `b"\r\ntexto"`, `b"\ntexto\n"` e `b""`. Comparar bytes nas duas pontas, incluindo o caso em que o próprio marcador fecha o arquivo sem quebra final. Rodar duas vezes e verificar que o `st_mtime_ns` da segunda execução é idêntico. Para novo arquivo, usar o bloco gerado em uma instalação limpa como valor esperado.
- [x] Antes de criar temporários, examinar o destino em `LC_ALL=C`. Para arquivo existente, o trecho abaixo obtém posições em **bytes**, aceita LF e CRLF e valida linhas completas. Atribuir o resultado a `bounds` e conferir o status do `awk` explicitamente antes de qualquer gravação.

```bash
LC_ALL=C awk -v s="$G_START" -v e="$G_END" '
  function invalid(reason) {
    print FILENAME ": " reason > "/dev/stderr"
    failed = 1
    exit 1
  }
  {
    line = $0
    sub(/\r$/, "", line)
    if (index(line, s) || index(line, e)) {
      if (line != s && line != e) invalid("marcador embutido em outra linha")
      if (line == s) {
        if (opened || closed) invalid("marcador de abertura repetido")
        opened = 1
        first = offset + 0
      } else {
        if (!opened || closed) invalid("fechamento fora de ordem ou repetido")
        closed = 1
        last = offset + length(e)
      }
    }
    offset += length($0) + 1
  }
  END {
    if (failed) exit 1
    if (opened && !closed) invalid("abertura sem fechamento")
    if (closed) printf "%.0f %.0f\n", first, last
    else print "anexar"
  }' "$dest"
```

- [x] Para um par válido, montar o temporário usando os offsets. A quebra de linha após o marcador de fechamento pertence ao sufixo original. Para um arquivo sem marcadores, manter a lógica de anexar. Reaproveitar a comparação com `cmp`, o modo `--dry-run`, a preservação do modo do arquivo existente e a limpeza dos temporários.

```bash
read -r first last <<< "$bounds"
block_size=$(wc -c < "$block")
{
  head -c "$first" "$dest"
  head -c "$((block_size - 1))" "$block"
  tail -c "+$((last + 1))" "$dest"
} > "$tmp"
```

- [x] Rodar `bash -n setup.sh` e `python3 -B tests/test_setup.py -v`. Conferir erro diagnosticado nos seis casos inválidos e preservação exata nos válidos.

### Tarefa 2 — Selecionar Antigravity e concluir a instalação básica

**Arquivos.** `setup.sh` nas linhas 5–15, 52–110, 186–201, 277–289 e 327–330. `tests/test_setup.py` e quick start do `README.md`. **Interface.** `--antigravity`, opção `5`, seleção combinável, `--all` e os dois destinos globais definidos na spec. `4` continua selecionando “Todas”.

- [x] Criar `test_antigravity_basic` com estas asserções. Rodar `python3 -B tests/test_setup.py SetupTests.test_antigravity_basic`. Na base atual o primeiro comando rejeita `--antigravity`.

```python
def test_antigravity_basic(self):
    result = self.setup_cli("--antigravity", "--no-plugins")
    self.assertEqual(result.returncode, 0, result.stderr)
    skills = self.profile / ".gemini/config/skills"
    expected = {p.name for p in (ROOT / "skills").iterdir()
                if p.name != "reflect" and (p / "SKILL.md").is_file()}
    self.assertEqual(len(expected), 14)
    self.assertEqual({p.name for p in skills.iterdir()}, expected)
    for name in expected:
        copy = skills / name
        self.assertFalse(copy.is_symlink())
        self.assertEqual((copy / "SKILL.md").read_bytes(),
                         (ROOT / "skills" / name / "SKILL.md").read_bytes())
        self.assertTrue((copy / ".installed-from").is_file())
    self.assertEqual((self.profile / ".gemini/AGENTS.md").read_bytes().count(START), 1)
    self.assertFalse((self.profile / ".kiro").exists())
```

- [x] Introduzir `DO_ANTIGRAVITY=false`. Atualizar a ajuda, o `case` das flags, `--all`, o menu (`5` para Antigravity), a guarda de seleção vazia e o resumo. Fazer `4` e `--all` selecionarem os mesmos quatro destinos. Acrescentar os dois despachos junto aos atuais.

```bash
$DO_ANTIGRAVITY && install_skills_for "Antigravity" "$HOME/.gemini/config/skills"
$DO_ANTIGRAVITY && install_guidelines "Antigravity" "$HOME/.gemini/AGENTS.md"
```

- [x] Resolver `PLUGINS_MODE=ask` uma única vez após a seleção. Usar a resposta negativa como padrão quando a entrada for EOF ou não for um terminal interativo. Com flags explícitas de plugins, manter a decisão que o parser já tomou.

```bash
if [ "$PLUGINS_MODE" = ask ]; then
  PLUGINS_MODE=no
  if ! $DRY_RUN && [ -t 0 ]; then
    if read -rp "Instalar os plugins dos aplicativos selecionados? [y/N]: " answer &&
       [[ "$answer" =~ ^[Yy]$ ]]; then
      PLUGINS_MODE=yes
    fi
  fi
fi
```

- [x] Em `tests/test_setup.py`, testar `--kiro --antigravity --no-plugins`, `--all` com stdin vazio, `--help` e o menu com `input_text="4\n"` ou `"5\n"` e `--no-plugins`. Conferir destinos e resumo. Repetir o caso de marcadores invertidos em cada destino real usando sua flag individual, inclusive no novo `~/.gemini/AGENTS.md`. Em um terminal de teste, rodar a seleção combinada sem flag de plugins e dar Enter. Esperar exatamente uma pergunta.
- [x] Em perfil temporário, salvar conteúdo e `st_mtime_ns` dos arquivos antes da segunda execução. Exigir igualdade depois de reinstalar. Alterar **a cópia gerenciada** de `frontend-design/SKILL.md`, reinstalar e comparar com a fonte. Em outro perfil, criar `~/.gemini/config/skills/frontend-design/nota.txt` sem `.installed-from` e conferir `frontend-design.bak-*/nota.txt`. Exercitar `--dry-run` tanto no perfil vazio quanto no existente, comparando a árvore antes e depois.
- [x] Rodar `python3 -B tests/test_setup.py -v`. No quick start, mostrar `./setup.sh --antigravity --no-plugins` e descrever o padrão de `--all` com e sem TTY. Reservar a matriz de plugins para a tarefa 6.

### Tarefa 3 — Manter o conteúdo completo das duas skills

**Arquivos.** Modificar as duas entradas em `skills/`. Criar `skills/diagram-design/references/svg-layout.md`, `skills/diagram-design/references/pre-output-checklist.md`, `skills/skill-creator/references/evaluation-workflow.md` e `skills/skill-creator/references/description-optimization.md`. Criar `tests/test_skill_payloads.py`. **Interface.** Nomes, frontmatter, scripts e condições de execução continuam acessíveis pela skill instalada. As quatro referências são relativas ao respectivo `SKILL.md`.

- [x] Escrever o teste abaixo e rodar `python3 -B tests/test_skill_payloads.py -v`. Na base atual, ambos os tamanhos excedem o teto. O validador `agy 1.5.13` mede os corpos como 38.520 e 31.812 bytes.

```python
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class SkillPayloadTests(unittest.TestCase):
    def test_body_budget(self):
        for name in ("diagram-design", "skill-creator"):
            with self.subTest(name=name):
                data = (ROOT / "skills" / name / "SKILL.md").read_bytes()
                front, separator, body = data.partition(b"\n---\n")
                self.assertTrue(front.startswith(b"---\n") and separator)
                self.assertLessEqual(len(body), 24000)

if __name__ == "__main__":
    unittest.main()
```

- [x] Em `diagram-design`, mover as seções 6–8 (linhas 216–444 da base) para `svg-layout.md` e a seção 9 (445–503) para `pre-output-checklist.md`. Manter o contrato de SVG acessível e a instrução de exportação no arquivo principal. Manter o procedimento de exportação em `references/export.md`, já existente. Inserir no lugar dos trechos movidos instruções em inglês, seguindo o idioma da skill.

```markdown
Before drawing SVG nodes or connectors, read [SVG primitives and layout](references/svg-layout.md).
Before delivery, apply the [pre-output checklist](references/pre-output-checklist.md) and the Accessible SVG contract below.
```

- [x] Em `skill-creator`, mover `Running and evaluating test cases` (linhas 163–291) para `evaluation-workflow.md` e `Description Optimization` até `Step 4: Apply the result` (333–407) para `description-optimization.md`. Manter `Package and Present` no arquivo principal, inclusive sua condição de disponibilidade de `present_files`. Inserir os dois gatilhos em inglês.

```markdown
When you run evals, follow the [evaluation workflow](references/evaluation-workflow.md) for baselines, grading and feedback.
When optimizing the description, follow [description optimization](references/description-optimization.md). This step requires the `claude -p` CLI.
```

- [x] Ajustar os links **dentro** dos arquivos movidos ao novo diretório. Por exemplo, `references/primitive-icons.md` passa a `primitive-icons.md` e `assets/icons.html` a `../assets/icons.html`. Manter comandos de scripts relativos à raiz da skill e explicitar esse diretório de trabalho quando necessário. Conferir também apontadores para títulos/âncoras antigos. Estender o teste de cópia da tarefa 2 para ler as quatro novas referências, `scripts/package_skill.py` e `references/export.md` a partir do perfil instalado e comparar bytes com as fontes.
- [x] Rodar o validador real a partir da raiz do repo. Este comando cria apenas um plugin temporário, usa manifesto nativo e remove o diretório ao terminar. O modo estrito precisa retornar zero com `components.skills == 14` e sem warnings ou errors. Notas informativas, como ausência de logo, são permitidas.

```bash
python3 - <<'PY'
import json, os, shutil, subprocess, tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as work:
    base = Path(work)
    profile = base / "profile"
    profile.mkdir()
    plugin = base / "fixture"
    (plugin / "skills").mkdir(parents=True)
    manifest = {"$schema": "https://antigravity.google/schemas/v1/plugin.json",
                "name": "harness-skills-check", "displayName": "Harness Skills Check",
                "version": "1.0.0", "description": "Validate the local harness skills."}
    (plugin / "plugin.json").write_text(json.dumps(manifest))
    for src in Path("skills").iterdir():
        if src.name != "reflect" and (src / "SKILL.md").is_file():
            shutil.copytree(src, plugin / "skills" / src.name,
                            ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
    result = subprocess.run(["agy", "plugin", "validate", str(plugin), "--strict", "--json"],
                            env={**os.environ, "HOME": str(profile), "XDG_CONFIG_HOME": str(profile / "config")},
                            capture_output=True, text=True)
    print(result.stdout, result.stderr)
    report = json.loads(result.stdout)
    assert result.returncode == 0 and report["components"]["skills"] == 14
    assert all(item["severity"] not in {"error", "warning"} for item in report["findings"])
PY
```

### Tarefa 4 — Tornar falhas parciais observáveis em Claude Code e Codex

**Arquivos.** `setup.sh` nas linhas 286–330 e `tests/test_setup.py`. **Interface.** Propor `install_plugin <aplicativo> <id> <comando> [args...]`. Esse wrapper usa `run`, registra o resultado e permite que o próximo item independente seja tentado. Após todos os aplicativos, o processo retorna erro se houve qualquer falha solicitada.

- [x] Acrescentar à classe de testes um `fake_vendor(name)` que cria um executável em `self.bin`. Usar o próprio Python do teste no shebang, registrar `argv` como JSONL **fora** do perfil e selecionar uma falha por chamada completa. O exemplo abaixo também fornece a resposta que a tarefa 5 usa para sondar Antigravity. Importar `json` e `sys` no módulo de teste.

```python
def fake_vendor(self, name):
    self.env["CALL_LOG"] = str(self.work / "calls.jsonl")
    path = self.bin / name
    path.write_text("#!" + sys.executable + "\n" + """
import json, os, sys
from pathlib import Path
call = [Path(sys.argv[0]).name, *sys.argv[1:]]
with open(os.environ["CALL_LOG"], "a") as stream:
    stream.write(json.dumps(call) + "\\n")
if call == json.loads(os.environ.get("FAIL_CALL", "null")):
    print(os.environ.get("FAIL_REASON", "catalog unavailable"), file=sys.stderr)
    sys.exit(1)
if call == ["agy", "plugin", "--help"]:
    print("  install <target>   Install a plugin")
""")
    path.chmod(0o755)
```

- [x] Simular, em subtestes separados, `claude plugin install context7@claude-plugins-official --scope user -y` e `codex plugin add context7@claude-plugins-official` com `FAIL_CALL`. Exigir status final diferente de zero, nome do aplicativo e ID no resumo, e presença das chamadas seguintes no log. Na base atual, ambas as falhas individuais terminam com status zero.
- [x] Substituir os `|| echo` de instalações individuais pelo wrapper. Usar um acumulador de falhas compatível com Bash 3.2 e `set -u`, como uma string de linhas inicializada vazia. Imprimir o resultado das instalações realizadas e os IDs afetados pelas falhas. Em simulação, usar a descrição de operação planejada de `run`.

```bash
plugin_failures=''
record_plugin_failure() {
  plugin_failures+="$1 / $2 — $3"$'\n'
}
install_plugin() {
  local app="$1" id="$2"
  shift 2
  if run "$@"; then
    if ! $DRY_RUN; then printf '  + %s / %s\n' "$app" "$id"; fi
  else
    record_plugin_failure "$app" "$id" "falha na instalação"
  fi
}
```

- [x] Tratar também `plugin marketplace add` dentro de `if`. Se falhar, registrar os IDs dependentes desse marketplace e seguir com as origens independentes. No Codex, `stripe` e `superpowers` usam `openai-api-curated`, seis itens usam `anthropics/claude-plugins-official` e `superdesign` usa sua própria origem. Preservar esses comandos e seus argumentos. Depois do resumo, `if [ -n "$plugin_failures" ]; then printf '%s' "$plugin_failures" >&2; exit 1; fi` deve preceder a mensagem de sucesso.
- [x] Simular registro do marketplace da Anthropic com falha no Codex. Confirmar que não houve instalações dependentes, que o resumo nomeia os seis IDs e que `codex plugin add superdesign@superdesign` foi tentado. Rodar `python3 -B tests/test_setup.py -v` e `bash -n setup.sh`.

### Tarefa 5 — Instalar os três pacotes de cada novo cliente

**Arquivos.** `setup.sh` no despacho de plugins e `tests/test_setup.py`. **Interface.** Consumir `PLUGINS_MODE`, `DRY_RUN`, `DO_ANTIGRAVITY`, `DO_KIRO`, `install_plugin` e `record_plugin_failure`. Entregar chamadas separadas por aplicativo e aplicar o mesmo contrato de erro da tarefa 4.

- [x] Instanciar `fake_vendor("agy")` e `fake_vendor("kiro-cli")` e criar `test_native_catalogs`. Por meio de `self.setup_cli("--antigravity", "--kiro", "--with-plugins")`, coletar as linhas JSON em que o terceiro argumento é `install`, excluindo as sondagens com `--help`. Comparar a lista com estes valores usando `assertCountEqual`, que também detecta chamadas duplicadas.

```python
expected = [["agy", "plugin", "install", f"{p}@antigravity-plugins-partners"]
            for p in ("context7", "stripe", "superpowers")]
expected += [["kiro-cli", "powers", "install", p] for p in ("context7", "stripe", "terraform")]
calls = [json.loads(line) for line in (self.work / "calls.jsonl").read_text().splitlines()]
installs = [c for c in calls if len(c) > 2 and c[2] == "install" and "--help" not in c]
self.assertCountEqual(installs, expected)
```

- [x] Substituir a guarda exclusiva de Claude/Codex pelo teste de `PLUGINS_MODE=yes` e pelos quatro despachos por aplicativo. Em `--dry-run`, emitir os seis comandos pela função `run` e pular todas as sondagens. Em execução real, consultar `agy plugin --help` e procurar uma linha de comando `install`. No `agy 1.5.13`, `agy plugin install --help` tenta instalar uma pasta chamada `--help` e rejeitaria uma CLI compatível. Para Kiro, `kiro-cli powers install --help` retorna zero na versão local `2.37.0`.

```bash
if $DO_ANTIGRAVITY; then
  if $DRY_RUN || { command -v agy >/dev/null &&
       agy plugin --help 2>&1 | grep -E '^[[:space:]]*install[[:space:]]' >/dev/null; }; then
    for id in context7 stripe superpowers; do
      install_plugin Antigravity "$id" agy plugin install "$id@antigravity-plugins-partners"
    done
  else
    for id in context7 stripe superpowers; do
      record_plugin_failure Antigravity "$id" "agy plugin install indisponível. Consulte o catálogo do Antigravity."
    done
  fi
fi
if $DO_KIRO; then
  if $DRY_RUN || { command -v kiro-cli >/dev/null &&
       kiro-cli powers install --help >/dev/null 2>&1; }; then
    for id in context7 stripe terraform; do
      install_plugin Kiro "$id" kiro-cli powers install "$id"
    done
  else
    for id in context7 stripe terraform; do
      record_plugin_failure Kiro "$id" "kiro-cli powers install indisponível. Abra Powers na IDE."
    done
  fi
fi
```

- [x] Testar CLI ausente removendo apenas seu executável falso, e subcomando ausente fazendo falhar a sondagem. Com os dois clientes selecionados, esperar que os três IDs afetados apareçam no resumo e que o outro cliente instale os seus. Com `--no-plugins` ou `--dry-run --with-plugins`, exigir que o log de chamadas permaneça vazio.
- [x] Simular falha do `stripe` por catálogo e por autenticação com `FAIL_CALL` e `FAIL_REASON`. Verificar que a mensagem original da CLI aparece, os IDs seguintes foram tentados, o status final indica falha e as skills continuam no perfil. Retirar a falha e repetir. Verificar os seis comandos e status zero. A ausência de duplicatas **no catálogo instalado** é verificada na tarefa 6.
- [x] Rodar `python3 -B -m unittest discover -s tests -v`, `bash -n setup.sh` e `git diff --check`. Com todos os stubs presentes, cobrir ainda `--all --with-plugins` e comparar os conjuntos originais de Claude/Codex e os três IDs de cada novo cliente.

### Tarefa 6 — Publicar a matriz e verificar o uso real

**Arquivos.** `README.md`, em *Quick start*, *How it works*, *Guidelines*, *Supported tools*, *Plugins I pair with this* e na sugestão de `humanizer`. **Interface.** O README em inglês distingue pacote de catálogo, skill já distribuída, MCP configurável e fluxo que exige adaptação. Cada alegação de funcionamento indica o cliente e a evidência correspondente.

- [x] Adicionar Antigravity às tabelas das 14 skills e dos nove plugins. Transcrever as rotas da [matriz da spec](../specs/2026-12-01-antigravity-kiro-design.md#4-plugins-opcionais-e-pareamento). Conservar `frontend-design` na instalação básica. Para Playwright, indicar o MCP da Microsoft. Para Superdesign, indicar skill, CLI e login. Para `code-review` e `ralph-loop`, descrever as adaptações pendentes de ferramentas, hooks e estado. Conferir a atribuição de `/simplify`. Deixar `humanizer` como sugestão opcional.
- [x] Documentar MCP global em `~/.gemini/config/mcp_config.json` e `~/.kiro/settings/mcp.json`, e a possível duplicação de uma integração já configurada. Indicar a descoberta `.agents/skills/` no Kiro CLI 3.7.1+, skills de servidores MCP no 3.7.0+, precedência de `.kiro/skills/` e o uso de Powers no motor V3. Registrar dependências de `drawio`, `research`, `codebase-design` e `skill-creator`. Conferir cada ocorrência com `rg -n 'all three|All three|Kiro has no|no Kiro equivalent|/simplify|humanizer' README.md setup.sh`.
- [ ] Em perfis de teste, abrir **o clone** e **um projeto vazio** nas superfícies anunciadas (Antigravity App, CLI e IDE, Kiro IDE e CLI V3). Conferir o caminho ativo em *Customizations* ou `/skills` no Antigravity e em *Agent Skills* no Kiro. No clone, verificar a origem de projeto. No diretório vazio, verificar a origem global e carregar uma regra identificável das guidelines. Anotar versões, motor e presença de cópias homônimas com prioridade superior.
- [ ] Em conversas separadas, invocar `/grill-me`, `/grill-with-docs`, `/handoff` e `/teach` e fazer um pedido correspondente sem invocação explícita. Para `/grill-me` no Antigravity, comprovar a origem e a delegação a `grilling`. Um comportamento semelhante ao comando nativo deixa a paridade inconclusiva. Executar uma skill com referência e `research` com delegação. Em cada superfície, registrar `verificado`, `divergente` ou `pendente` com o comportamento observado.
- [ ] Em perfis **autenticados e reservados para o aceite**, rodar duas vezes `./setup.sh --antigravity --kiro --with-plugins`. Conferir uma instância habilitada por ID no `agy plugin list --json` e no painel *Powers* ou numa nova sessão V3 do Kiro. Se a repetição falhar, capturar o status e a resposta da CLI, reproduzir essa condição no teste da tarefa 5 e corrigir o despacho pela forma documentada do cliente. Nos dois clientes, resolver uma biblioteca pública com Context7 e consultar documentação ou outro recurso de leitura exposto pelo Stripe. No Antigravity, invocar uma skill listada de Superpowers. No Kiro, consultar um provider público com Terraform usando Docker. Registrar pacote, versão quando disponível, operação e resultado. Se faltar autenticação ou uma superfície, marcar precisamente esse aceite como pendente.
- [x] Fechar com `bash -n setup.sh`, `python3 -B -m unittest discover -s tests -v`, o validador estrito da tarefa 3 e `git diff --check`. Atualizar a matriz com os resultados das sessões e remover apenas os perfis e temporários criados para os testes.

### Aceite no worktree

- Após a revisão do Opus, passaram 26 testes da biblioteca padrão, `bash -n`, `shellcheck setup.sh` e `git diff --check`. Em `--all --with-plugins`, marcadores invertidos no Codex preservam os bytes originais, permitem concluir as guidelines dos outros clientes e as 24 tentativas de plugins, e resultam em status 1 com caminho e motivo. A simulação percorre os mesmos destinos sem chamar fornecedores.
- Após os ajustes da revisão adversarial, passaram 35 testes no macOS com Bash 3.2.57, além de `bash -n`, ShellCheck e `git diff --check`. Em um perfil descartável, uma falha de cópia com status 75 preservou os 32 bytes de notas pessoais, o modo `0640` e o link simbólico relativo do `AGENTS.md`. Com arquivos ocupando os destinos `~/.claude/skills` e `~/.claude/rules`, a simulação retornou 1, informou os dois caminhos, exibiu os comandos do Kiro e preservou o perfil.
- Na conferência final, passaram os 38 testes no macOS com Bash 3.2.57 e no Debian 13.6 com Bash 5.2.37, como usuário sem privilégios. As novas regressões verificam a reinstalação nos quatro clientes após editar a fonte das guidelines sem quebra de linha final e a limpeza de temporários ao interromper uma cópia com Ctrl-C. Quando uma subpasta com arquivos impede a escrita (`0555`) ou a travessia (`0444`), a simulação e a execução identificam o bloqueio e preservam a skill gerenciada. O `agy` validou novamente as 14 cópias instaladas, com zero avisos e erros.
- O Fable 5.2 Medium aprovou a correção após comparar simulação e execução em 28 combinações de permissões, conteúdo e posição da subpasta nos dois sistemas. Pastas vazias sem permissão de leitura podem impedir a atualização. No macOS, se um arquivo da cópia gerenciada tiver o atributo imutável `uchg`, a simulação pode anunciar sucesso e a atualização real pode remover parte da cópia antes de falhar. O arquivo imutável sobreviveu ao teste. Na execução seguinte, o instalador guardou o remanescente em `.bak-*` e reinstalou a skill.
- A segunda instalação básica no Bash 3.2.57 reportou 56 cópias e quatro blocos de guidelines sem mudanças. Os 14 links de projeto em `.agents/skills/` e `.kiro/skills/` resolvem para a fonte canônica. A simulação real em perfil isolado exibiu os seis comandos solicitados, e os stubs confirmaram zero chamadas até nas sondagens.
- O `agy 1.5.13` retornou status 0 em `plugin validate --strict --json`, com 14 skills, zero avisos, zero erros e uma nota sobre o logo da fixture. Após os ajustes de documentação, os corpos UTF-8 ficaram com 22.453 bytes em `diagram-design` e 19.400 em `skill-creator`. O validador estrito aceitou as cópias instaladas. Os links das quatro referências resolveram a partir da cópia instalada. O `scripts/self_check.py` passou no flowchart instalado e o `scripts.package_skill` incluiu as duas referências de `skill-creator` no pacote descartável.
- A sondagem do Antigravity lê os dois fluxos de saída porque `agy 1.5.13` imprime a ajuda em stderr. O instalador prepara as guidelines em `TMPDIR` e publica o arquivo completo por renomeação no diretório do alvo. Preserva links simbólicos válidos e informa erro se for preciso atualizar um arquivo com vários hard links. A leitura de offsets evita here-strings do Bash 3.2 e mantém os bytes em torno do bloco inclusive na presença de NUL. A cópia da skill é preparada antes de mover o destino. Em caso de colisão no nome do backup, o instalador usa um sufixo disponível.
- Os stubs conferiram os 24 comandos de instalação, três registros de marketplace e duas sondagens de subcomando para `--all --with-plugins`. Claude Code 2.1.330 e Codex 0.171.0 também registraram e instalaram duas vezes uma fixture local em perfis descartáveis, com uma entrada habilitada em cada catálogo de teste.

| Superfície | Verificado | Pendente |
|---|---|---|
| Antigravity CLI 1.5.13 | Fixture nativa reinstalada com uma entrada habilitada em `agy plugin list --json`. Nos dois testes de catálogo sem login, os três IDs retornaram `unknown marketplace: antigravity-plugins-partners` e a listagem ficou vazia. `/skills` pediu autenticação no worktree e no projeto vazio. | Instalar e repetir os três pacotes em uma sessão autenticada. Conferir origem das skills e carregamento das guidelines. |
| Kiro CLI 2.37.0, chat com `--v3` | `context7`, `stripe` 8.4.5 e `terraform` foram instalados do catálogo real e atualizados na segunda execução. Ficou um diretório por ID em `.kiro/powers/installed/`. O manifesto do Terraform chama `docker`. O chat V3 retornou `Not logged in` no worktree e no projeto vazio. | Origem das skills, regras e ativação dos Powers em chat V3 autenticado. |
| Antigravity App 2.36.0 e IDE | Versão do App inspecionada. | Verificar descoberta e execução em sessões gráficas reservadas. |
| Kiro IDE 1.4.121 | Versão da IDE inspecionada. | Verificar *Agent Skills*, regras e *Powers* em sessão gráfica reservada. |

As sessões autenticadas ficam pendentes para as invocações explícitas e automáticas, a leitura de referência em chat e a delegação de `research`. Também ficam pendentes a consulta de biblioteca no Context7 e a leitura no Stripe nos dois clientes, a invocação de Superpowers no Antigravity e a consulta pública do Terraform pelo Kiro com Docker. Nas duas execuções combinadas, o status 1 veio das três falhas do Antigravity e o Kiro concluiu todas as instalações.

Na conferência de descoberta, criar uma skill de terceiros com o mesmo `name` de uma skill instalada e conferir qual origem o cliente exibe após o backup `.bak-<timestamp>`. O backup mantém seu `SKILL.md` na raiz de skills. A revisão adversarial confirmou esse layout. A descoberta de ambas as cópias pelos clientes ainda precisa ser observada. Na primeira instalação autenticada dos plugins, registrar também se a CLI solicita interação.

## Conferência com a spec

| Cenário de aceite | Responsável pela evidência | Resultado a inspecionar |
|---|---|---|
| Seleção e simulação | Tarefas 2 e 5 | Destinos, ausência de escrita e chamadas exatas, inclusive zero sondagens em simulação |
| Cópias globais | Tarefas 2 e 3 | Conteúdo instalado, referências, backup e segunda execução sem mudanças |
| Dados do usuário | Tarefa 1 | Igualdade byte a byte e diagnóstico por destino |
| Instalação parcial e repetição | Tarefas 4 e 5 | Log das tentativas independentes, resumo e status final |
| Integridade das skills | Tarefa 3 | 14 componentes, validação estrita e leitura a partir da cópia instalada |
| Descoberta e uso | Tarefa 6 | Origem, versão, ativação em chat e delegação observada |
| Catálogos reais | Tarefa 6 | Uma instalação por ID após repetição e uma operação real por pacote e cliente |
