# References and credits

This page lists the sources and license terms for bundled material and
recommended plugins and programs, including terms still unconfirmed.

The project MIT license covers Felipe Gonzales's original code and curation.
Third-party material retains its upstream terms, including material used in
adaptations. [Project MIT license](../LICENSE)

## Bundled materials

This clone includes 15 skills and the adapted coding guidelines. The
installer copies each skill directory and installs the guidelines separately.
Only `skill-creator` includes a license file in its directory. The notices
on this page stay in the clone. Include the applicable notices when
redistributing a standalone copy. [Installer](../setup.sh)

| Skill | Source | License | Open doubt |
| --- | --- | --- | --- |
| [`codebase-design`](#matt-pococks-skills) | Matt Pocock, `mattpocock/skills` v1.3.1 | MIT | None stated |
| [`diagram-design`](#cathryn-laverys-diagram-design) | Cathryn Lavery, `cathrynlavery/diagram-design` plugin 2.6.33 | MIT for the skill and for icons from Tabler Icons, Devicon and log-Z's Logos. CC0 1.0 for Simple Icons. Wikimedia Commons marks the source SAS logo as public domain. Brand marks remain subject to their owners' trademark terms. | Redistribution terms for the Apache Hop, Pentaho, Dagster and Stata SVGs remain unverified. |
| [`domain-modeling`](#matt-pococks-skills) | Matt Pocock, `mattpocock/skills` v1.3.1 | MIT | None stated |
| [`drawio`](#felipe-gonzaless-drawio-skill) | Felipe Gonzales, with supporting material from JGraph's `drawio-mcp` | Project MIT for Felipe Gonzales's original instructions and code. Apache 2.0 for the JGraph material. The examples use draw.io's AWS stencils, and AWS publishes separate guidelines for its marks. | The local skill directory lacks a copy of the Apache 2.0 license text. |
| [`frontend-design`](#anthropic-frontend-design) | Anthropic, `anthropics/claude-code` (`plugins/frontend-design`, September 2026) | The `claude-code` tree's notice reads “© Anthropic PBC. All rights reserved. Use is subject to Anthropic's Commercial Terms of Service.” Anthropic published the identical skill with a skill-specific Apache 2.0 license in its official marketplace and separate skills repository. | The `LICENSE.txt` named in the frontmatter is absent from the `claude-code` tree and the bundled copy. This page does not state which notice governs the bundled copy. |
| [`grill-me`](#matt-pococks-skills) | Matt Pocock, `mattpocock/skills` v1.3.1 | MIT | None stated |
| [`grill-with-docs`](#matt-pococks-skills) | Matt Pocock, `mattpocock/skills` v1.3.1 | MIT | None stated |
| [`grilling`](#matt-pococks-skills) | Matt Pocock, `mattpocock/skills` v1.3.1 | MIT | None stated |
| [`handoff`](#matt-pococks-skills) | Matt Pocock, `mattpocock/skills` v1.3.1 | MIT | None stated |
| [`reflect`](#fabio-akitas-my-skills) | Fabio Akita, `akitaonrails/my-skills`. Rewritten as a client-neutral review that starts by name, using Anthropic's steering article. | The import-era and current source trees provide no explicit license. Akita publishes the skills “for reference and inspiration” and asks readers to avoid verbatim reuse. Felipe Gonzales's MIT license covers only his original contributions. | Redistribution permission for Akita's material remains unconfirmed. |
| [`research`](#matt-pococks-skills) | Matt Pocock, `mattpocock/skills` v1.3.1 | MIT | None stated |
| [`skill-creator`](#anthropic-skill-creator) | Anthropic, `anthropics/skills` (`skills/skill-creator`, September 24, 2026, revision `33375500bcea98d610eb30ce10ac4e59b89c390d`). The modified `eval-viewer/generate_review.py` carries a change notice, escapes embedded JSON to keep evaluation output inside the script element, requires a loopback `Host`, accepts JSON feedback only with a matching `Origin` or no `Origin` header, searches `eval_metadata.json` up to the evaluation boundary, recognizes valid configuration runs named `skill` inside `eval-*` directories without scanning auxiliary `skill` copies, orders `with_skill` runs before baselines, preserves benchmark summary configuration order in the generated page while leaving `viewer.html` unchanged and updates the usage example. The modified `scripts/aggregate_benchmark.py` carries a change notice, reads flat, numbered and legacy `runs/` layouts, preserves evaluation names, validates grading summaries and timing files, reads duration and tokens independently, orders configurations with `with_skill` first, derives run and observation counts, labels delta operands and keeps prior reports intact on validation failure. The modified `scripts/package_skill.py` carries a change notice, replaces stale `utils/` invocation examples with module invocation from the `skill-creator` directory and notes the PyYAML and writable-destination requirements. The modified `references/schemas.md`, `references/evaluation-workflow.md`, `references/environments.md` and `agents/analyzer.md` carry change notices and document the local benchmark output, workspace layouts, viewer template limits, benchmark analysis contract and Claude.ai and Cowork packaging and review instructions. | Apache 2.0. The bundled license file matches upstream. | Four files lack individual change notices called for by Section 4(b) of Apache 2.0. |
| [`teach`](#matt-pococks-skills) | Matt Pocock, `mattpocock/skills` v1.3.1 | MIT | None stated |
| [`ub-mode`](#robert-c-martins-ub-mode) | Robert C. Martin, `unclebob/ub-mode` | MIT, added upstream on November 2, 2026. That revision retains the import-era `SKILL.md` byte for byte. | The upstream README credits parts of `poteto-mode` / `pstack` without identifying their revision or separate terms. |
| [`verification-planning`](#fabio-akitas-my-skills) | Fabio Akita, `akitaonrails/my-skills`. Retains most of Akita's wording verbatim. | The import-era and current source trees provide no explicit license. Akita publishes the skills “for reference and inspiration” and asks readers to avoid verbatim reuse. Felipe Gonzales's MIT license covers only his original contributions. | Redistribution permission for Akita's material remains unconfirmed. |

### Matt Pocock's skills

The October 5, 2026 sync to `mattpocock/skills` v1.3.1 adopted the
`GLOSSARY.md` and `GLOSSARY-MAP.md` naming and updated the Codex metadata.
Local changes connect `research` and the `codebase-design` exercise
to this harness's subagents and ask `handoff` to name `ub-mode` for coding
or verification work. The tagged source includes Matt Pocock's MIT
notice, reproduced below.
[Upstream v1.3.1](https://github.com/mattpocock/skills/tree/v1.3.1) ·
[Upstream license](https://github.com/mattpocock/skills/blob/v1.3.1/LICENSE)

- [grill-me](../skills/grill-me/SKILL.md), [grilling](../skills/grilling/SKILL.md)
  and [grill-with-docs](../skills/grill-with-docs/SKILL.md)
- [domain-modeling](../skills/domain-modeling/SKILL.md) and
  [codebase-design](../skills/codebase-design/SKILL.md)
- [handoff](../skills/handoff/SKILL.md), [teach](../skills/teach/SKILL.md)
  and [research](../skills/research/SKILL.md)

### Multica's Karpathy-inspired guidelines

Multica's `CLAUDE.md` and `EXAMPLES.md` turned Andrej Karpathy's observations
into four principles and examples. Felipe Gonzales condensed those examples
and added project precedence, how skills fit under the guidelines, guidance
for unattended runs, the fifth principle on cleanup, the `ub-mode`
contract and its use in delegated coding, and a lookup of a project's root
`TEAMS.md` before delegating. The import-era README declares MIT.
That tree supplies no separate license file or copyright notice for the text.
[Local guidelines](../guidelines/AGENTS.md) ·
[Upstream guidelines](https://github.com/multica-ai/andrej-karpathy-skills/blob/2c606141936f1eeef17fa3043a72095b4765b9c2/CLAUDE.md) ·
[Upstream examples](https://github.com/multica-ai/andrej-karpathy-skills/blob/2c606141936f1eeef17fa3043a72095b4765b9c2/EXAMPLES.md) ·
[Upstream license declaration](https://github.com/multica-ai/andrej-karpathy-skills/blob/2c606141936f1eeef17fa3043a72095b4765b9c2/README.md#license)

### Anthropic frontend-design

The bundled `SKILL.md` matches Anthropic's September 2026 `claude-code`
file byte for byte. The `LICENSE.txt` named in its frontmatter is absent
from that `claude-code` tree and from the local directory that the installer
copies. The notice in that tree reads “© Anthropic PBC. All rights reserved.
Use is subject to Anthropic's Commercial Terms of Service.” Anthropic
published the identical skill with a skill-specific
Apache 2.0 license in both its official marketplace and its separate skills
repository.
[Local skill](../skills/frontend-design/SKILL.md) ·
[Claude Code source](https://github.com/anthropics/claude-code/blob/dbdd79cebfae5891f5b0fab6f7773ea520d289a7/plugins/frontend-design/skills/frontend-design/SKILL.md) ·
[Claude Code repository notice](https://github.com/anthropics/claude-code/blob/dbdd79cebfae5891f5b0fab6f7773ea520d289a7/LICENSE.md) ·
[Marketplace skill license](https://github.com/anthropics/claude-plugins-official/blob/44490cccaf6d9f82fdeec9416fbf7c9bd72575dc/plugins/frontend-design/skills/frontend-design/LICENSE.txt) ·
[Anthropic skills license](https://github.com/anthropics/skills/blob/41bbe19d1a1a7eaab5e7bb9050a417e5c6cffc8f/skills/frontend-design/LICENSE.txt)

### Anthropic skill-creator

The September 24, 2026 source directory matched the initial import. The local
adaptation puts the main workflow first and moves evaluation, writing and
environment details into references. The included Apache 2.0 license
matches the upstream file and retains `Copyright 2026 Anthropic, PBC.`
[Local skill](../skills/skill-creator/SKILL.md) ·
[Local license](../skills/skill-creator/LICENSE.txt) ·
[Upstream source](https://github.com/anthropics/skills/tree/33375500bcea98d610eb30ce10ac4e59b89c390d/skills/skill-creator) ·
[Upstream license](https://github.com/anthropics/skills/blob/33375500bcea98d610eb30ce10ac4e59b89c390d/skills/skill-creator/LICENSE.txt)

The modified `eval-viewer/generate_review.py` adapts revision
`33375500bcea98d610eb30ce10ac4e59b89c390d` and carries a change notice. It
escapes less-than signs in embedded JSON to keep evaluation output inside
the script element, requires a loopback `Host` and accepts JSON feedback
only with a matching `Origin` or no `Origin` header. It also searches
`eval_metadata.json` upward to the `eval-*` directory boundary (or the
workspace root), recognizes valid configuration runs named `skill` inside
`eval-*` directories without scanning auxiliary `skill` copies, orders
`with_skill` runs before baseline runs, passes the report's benchmark
configuration order into the generated page while keeping `viewer.html`
unchanged and updates the usage example to `--previous-workspace`,
`--benchmark` and `--static`.
[Review generator](../skills/skill-creator/eval-viewer/generate_review.py) ·
[Upstream review generator](https://github.com/anthropics/skills/blob/33375500bcea98d610eb30ce10ac4e59b89c390d/skills/skill-creator/eval-viewer/generate_review.py)

The modified `scripts/aggregate_benchmark.py` adapts revision
`33375500bcea98d610eb30ce10ac4e59b89c390d` and carries a change notice. It
reads flat and numbered run layouts alongside the legacy `runs/` wrapper,
preserves evaluation names, validates grading summaries and timing files,
reads duration and token counts independently without `output_chars`
fallback, orders configurations with `with_skill` before `without_skill`
or `old_skill`, derives run counts and observation counts, labels delta
operands and keeps prior benchmark reports intact when validation fails.
[Aggregator](../skills/skill-creator/scripts/aggregate_benchmark.py) ·
[Upstream aggregator](https://github.com/anthropics/skills/blob/33375500bcea98d610eb30ce10ac4e59b89c390d/skills/skill-creator/scripts/aggregate_benchmark.py)

The modified `scripts/package_skill.py` adapts revision
`33375500bcea98d610eb30ce10ac4e59b89c390d` and carries a change notice. It
replaces stale `utils/` usage text and examples with
`python -m scripts.package_skill` from the `skill-creator` directory and notes
the PyYAML and writable-destination requirements. The bundled
`scripts/quick_validate.py` remains unchanged from upstream.
[Packager](../skills/skill-creator/scripts/package_skill.py) ·
[Upstream packager](https://github.com/anthropics/skills/blob/33375500bcea98d610eb30ce10ac4e59b89c390d/skills/skill-creator/scripts/package_skill.py)

The modified `references/schemas.md` adapts revision
`33375500bcea98d610eb30ce10ac4e59b89c390d` and carries a change notice. It
updates the benchmark section to match the local `iteration-N/benchmark.json`
and `benchmark.md` output, configuration ordering, baseline delta direction,
derived run counts, observation counts and missing measurements.
[Schemas](../skills/skill-creator/references/schemas.md) ·
[Upstream schemas](https://github.com/anthropics/skills/blob/33375500bcea98d610eb30ce10ac4e59b89c390d/skills/skill-creator/references/schemas.md)

The modified `references/evaluation-workflow.md` adapts revision
`33375500bcea98d610eb30ce10ac4e59b89c390d` and carries a change notice. It
documents the flat, numbered `run-N/` and legacy `runs/` layouts, mixed-layout
rejection, baseline naming (`without_skill` and `old_skill`), `feedback.json`
placement, the aggregation and static viewer commands, nonzero exit recovery
and the current viewer template limits.
[Evaluation workflow](../skills/skill-creator/references/evaluation-workflow.md)

The modified `references/environments.md` adapts passages from revision
`33375500bcea98d610eb30ce10ac4e59b89c390d` and carries a change notice. It
documents the Python, PyYAML and writable-destination requirements for
packaging, distinguishes the `present_files` delivery condition and aligns
Cowork static viewer paths and `feedback.json` placement with the evaluation
workflow.
[Environments](../skills/skill-creator/references/environments.md)

The modified `agents/analyzer.md` adapts revision
`33375500bcea98d610eb30ce10ac4e59b89c390d` and carries a change notice. It
updates benchmark analysis to read the actual configuration names, comparison
direction, per-metric observation counts, missing measurements and uneven
run counts.
[Analyzer](../skills/skill-creator/agents/analyzer.md) ·
[Upstream analyzer](https://github.com/anthropics/skills/blob/33375500bcea98d610eb30ce10ac4e59b89c390d/skills/skill-creator/agents/analyzer.md)

`SKILL.md` identifies its local modifications. Section 4(b) of Apache 2.0
calls for notices in modified files. Four files lack individual change
notices. Two are edits of upstream files.
[Comparator](../skills/skill-creator/agents/comparator.md) ·
[Grader](../skills/skill-creator/agents/grader.md)

The other two adapt passages from the upstream `SKILL.md`.
[Improving skills](../skills/skill-creator/references/improving-skills.md) ·
[Writing guide](../skills/skill-creator/references/writing-guide.md)

### Cathryn Lavery's Diagram Design

The initial import matched the `skills/diagram-design/` directory from the
upstream plugin at 2.6.33, including its templates, references, and skill
scripts. The local adaptation condenses `SKILL.md`, moves the diagram type
guide and anti-patterns into references, and repairs broken heading
fragments in `SKILL.md` and `references/onboarding.md`. Upstream keeps its
plugin commands, `scripts/verify-*.py` checks and screenshot tooling
outside the imported directory. Cathryn Lavery's MIT notice is reproduced
below. [Local skill](../skills/diagram-design/SKILL.md) ·
[Local onboarding reference](../skills/diagram-design/references/onboarding.md) ·
[Upstream source](https://github.com/cathrynlavery/diagram-design/tree/dc1ace47b99a419e42d01a03cb6ace5346efa8ae/skills/diagram-design) ·
[Upstream license](https://github.com/cathrynlavery/diagram-design/blob/dc1ace47b99a419e42d01a03cb6ace5346efa8ae/LICENSE)

The icon catalog credits Tabler Icons, Devicon and log-Z's Logos (MIT)
and Simple Icons (CC0 1.0). The gallery includes log-Z's MySQL, Redis
and StarRocks artwork alongside the three sources named in its footer.
The corresponding MIT notices are reproduced below. Brand marks remain
subject to their owners' trademark terms.
[Local icon catalog](../skills/diagram-design/references/primitive-icons.md) ·
[Local gallery](../skills/diagram-design/assets/icons.html) ·
[Upstream third-party notices](https://github.com/cathrynlavery/diagram-design/blob/dc1ace47b99a419e42d01a03cb6ace5346efa8ae/THIRD_PARTY_LICENSES.md) ·
[Tabler license](https://github.com/tabler/tabler-icons/blob/aaef5f4c3d6a7ce3317b60118980e1ce2f78ee02/LICENSE) ·
[Devicon license](https://github.com/devicons/devicon/blob/04e093260dc29ea3effc89d3948479d6773b5d3a/LICENSE) ·
[Logos license](https://github.com/log-z/logos/blob/90583800b40a7182d181c290e39a3b8d75bef6a5/LICENSE) ·
[Simple Icons dedication](https://github.com/simple-icons/simple-icons/blob/03a4a38d87e98cfb272de25f63b4c26d0b40a2be/LICENSE.md)

The catalog and gallery also include individually sourced artwork. Wikimedia Commons
marks the source SAS logo as public domain and identifies trademark
considerations. Redistribution terms for the sourced Apache Hop, Pentaho,
Dagster and Stata SVGs remain unverified.
[Upstream icon source list](https://github.com/cathrynlavery/diagram-design/blob/dc1ace47b99a419e42d01a03cb6ace5346efa8ae/scripts/build-icons.py) ·
[SAS logo source notice](https://commons.wikimedia.org/wiki/File:SAS_logo_horiz.svg)

### Fabio Akita's my-skills

`verification-planning` retains most of Akita's wording verbatim. The local
additions hand implementation to `ub-mode` and the closing checks to the
repository's verifier when available. `reflect` was rewritten as a
client-neutral review that starts by name, using Anthropic's steering article
below. Fabio Akita publishes his personal skills “for reference and
inspiration” and asks readers to avoid verbatim reuse. The import-era and
current source trees provide no explicit license for either skill.
Redistribution permission for Akita's material remains unconfirmed. Felipe
Gonzales's MIT license covers only his original contributions.
[Local verification-planning](../skills/verification-planning/SKILL.md) ·
[Local reflect](../skills/reflect/SKILL.md) ·
[Upstream verification-planning](https://github.com/akitaonrails/my-skills/blob/285ca8275a3c61ee856deb7a55db21de3f62526d/verification-planning/SKILL.md) ·
[Upstream reflect](https://github.com/akitaonrails/my-skills/blob/285ca8275a3c61ee856deb7a55db21de3f62526d/reflect/SKILL.md) ·
[Author's guidance](https://github.com/akitaonrails/my-skills/blob/285ca8275a3c61ee856deb7a55db21de3f62526d/README.md)

### Robert C. Martin's ub-mode

The local workflow uses project quality checks with optional companion programs
and connects `ub-mode` to `domain-modeling`, `verification-planning`, and
`codebase-design`. Refactors stay within the touched scope, cleanup follows
the guidelines, and commits and pushes require a request. The guidelines
also include a short contract for coding agents.
[Local skill](../skills/ub-mode/SKILL.md) ·
[Local guidelines](../guidelines/AGENTS.md) ·
[Upstream source at import](https://github.com/unclebob/ub-mode/tree/57a8bdd28e45ed41900ace0bafa2ff76dd9ed70f)

Robert C. Martin added an MIT license on November 2, 2026. That revision
retains the import-era upstream `SKILL.md` byte for byte. The notice is
reproduced below. The upstream README credits parts of `poteto-mode` /
`pstack` without identifying their revision or separate terms.
[Upstream license addition](https://github.com/unclebob/ub-mode/commit/3da62bf3fcfd2034de41f30d920d2739e566171f) ·
[Upstream license](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/LICENSE)

### Felipe Gonzales's drawio skill

Felipe Gonzales wrote the `drawio` skill for editable diagrams and licenses
his original instructions and code under the project MIT. The examples use draw.io's AWS
stencils. AWS publishes separate guidelines for its marks.
[Local skill](../skills/drawio/SKILL.md) ·
[Local examples](../skills/drawio/references/examples/) ·
[Project MIT license](../LICENSE) ·
[AWS trademark guidelines](https://aws.amazon.com/trademark-guidelines/)

Three supporting files include material from JGraph's Apache 2.0
`drawio-mcp` project (Copyright 2025 JGraph Ltd). The local `drawio`
directory lacks a copy of the Apache 2.0 text. [JGraph license](https://github.com/jgraph/drawio-mcp/blob/eebe7def96409a15511a51fda958f4a620c2300a/LICENSE)

- `mxfile.xsd` is an unchanged copy of the JGraph schema. [Local schema](../skills/drawio/references/mxfile.xsd) · [JGraph schema](https://github.com/jgraph/drawio-mcp/blob/eebe7def96409a15511a51fda958f4a620c2300a/shared/mxfile.xsd)
- The XML guide condenses the draw.io diagram generation reference and reuses XML examples. [Local XML guide](../skills/drawio/references/drawio-xml-reference.md) · [JGraph XML reference](https://github.com/jgraph/drawio-mcp/blob/eebe7def96409a15511a51fda958f4a620c2300a/shared/xml-reference.md)
- The general diagrams guide includes export commands, a browser-link example and a WSL launcher that also appear in JGraph's drawio skill. [Local guide](../skills/drawio/references/general-diagrams.md) · [JGraph skill](https://github.com/jgraph/drawio-mcp/blob/eebe7def96409a15511a51fda958f4a620c2300a/plugins/claude-code/skills/drawio/SKILL.md)

### MIT notices

These copyright notices share the permission and warranty text below.
They cover Matt Pocock's skills, Cathryn Lavery's Diagram Design, Robert C.
Martin's `ub-mode`, and the Tabler and log-Z icons.

```text
MIT License

Copyright (c) 2026 Matt Pocock
Copyright (c) 2025 Cathryn Lavery
Copyright (c) 2026 Robert C. Martin
Copyright (c) 2020-2026 Paweł Kuna
Copyright (c) 2021 log-Z

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Devicon's notice uses the following formatting.

```text
The MIT License (MIT)

Copyright (c) 2015 konpa

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```

## Articles and design references

These references document where ideas came from. Redistribution rights
depend on the applicable terms.

- Andrej Karpathy's notes on coding with Claude informed Multica's guidelines.
  [Original post](https://x.com/karpathy/status/2015883857489522876)
- Anthropic's *Steering Claude Code* informed the rewrite of `reflect`.
  [Anthropic article](https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more)
- Robert Bringhurst's *The Elements of Typographic Style* is cited in
  `frontend-design`. [Book record](https://books.google.com/books?vid=ISBN9780881792126)
- The `drawio` skill points to draw.io's diagram generation guide and the
  Mermaid reference maintained by the draw.io MCP project.
  [Diagram generation guide](https://www.drawio.com/docs/reference/diagram-generation/) ·
  [Mermaid reference](https://github.com/jgraph/drawio-mcp/blob/main/shared/mermaid-reference.md)
- Robert C. Martin credits parts of `poteto-mode` / `pstack` as inspiration
  for `ub-mode`. [Upstream credit](https://github.com/unclebob/ub-mode/blob/57a8bdd28e45ed41900ace0bafa2ff76dd9ed70f/README.md) ·
  [@poteto](https://github.com/poteto)
- Wikipedia's *Signs of AI writing* is the basis for Humanizer.
  [Wikipedia guide](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) ·
  [Humanizer source](https://github.com/blader/humanizer)

### Separately published Anthropic skills

Anthropic publishes `claude-api`, `docx`, `pdf`, `pptx` and `xlsx` separately
from this harness. The public `claude-api` source carried Apache 2.0 by
April 2026. The four document skills moved from service-governed terms to
Apache 2.0 in the November 6, 2026 source revision. Check the terms accompanying
the version you use.
[claude-api license](https://github.com/anthropics/skills/blob/b9e19e6f44773509fbdd7001d77ff41a49a486c1/skills/claude-api/LICENSE.txt) ·
[docx license](https://github.com/anthropics/skills/blob/2c5958ecac7cee2b583967a2c4981d0f4a75c579/skills/docx/LICENSE.txt) ·
[pdf license](https://github.com/anthropics/skills/blob/2c5958ecac7cee2b583967a2c4981d0f4a75c579/skills/pdf/LICENSE.txt) ·
[pptx license](https://github.com/anthropics/skills/blob/2c5958ecac7cee2b583967a2c4981d0f4a75c579/skills/pptx/LICENSE.txt) ·
[xlsx license](https://github.com/anthropics/skills/blob/2c5958ecac7cee2b583967a2c4981d0f4a75c579/skills/xlsx/LICENSE.txt) ·
[Earlier document skill terms](https://github.com/anthropics/skills/blob/33375500bcea98d610eb30ce10ac4e59b89c390d/skills/docx/LICENSE.txt)

## Recommended third-party plugins and programs

### Optional installer catalog

With `--with-plugins`, the installer requests these plugins from the
selected clients' catalogs. All eight Claude Code entries use Anthropic's
official marketplace. Codex uses the same marketplace except for
`superpowers@openai-api-curated` and `superdesign@superdesign`. Antigravity
uses its partner marketplace and Kiro uses its Powers catalog. Consult the
license or terms for the package and any hosted service you use.
[Installer](../setup.sh) ·
[Anthropic marketplace manifest](https://github.com/anthropics/claude-plugins-official/blob/main/.claude-plugin/marketplace.json) ·
[Codex plugin documentation](https://developers.openai.com/codex/plugins) ·
[Antigravity marketplace](https://antigravity.google/docs/marketplace/) ·
[Kiro Powers catalog](https://kiro.dev/powers/)

| Plugin | Installer catalog selection | Publisher sources and terms |
| --- | --- | --- |
| `code-review` | Claude Code, Codex | [Anthropic plugin](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-review) · [Apache 2.0 license](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-review/LICENSE) |
| `context7` | Claude Code, Codex, Antigravity, Kiro | [Upstash MCP server](https://github.com/upstash/context7) · [MIT license](https://github.com/upstash/context7/blob/master/LICENSE) · [Upstash service terms](https://upstash.com/docs/common/help/legal) · [Kiro Power](https://github.com/upstash/context7/tree/master/plugins/context7-power) |
| `frontend-design` | Claude Code, Codex | [Anthropic marketplace plugin](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/frontend-design) · [Apache 2.0 license](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/frontend-design/LICENSE) · [Bundled skill](#anthropic-frontend-design) |
| `playwright` | Claude Code, Codex | [Microsoft Playwright MCP](https://github.com/microsoft/playwright-mcp) · [Apache 2.0 license](https://github.com/microsoft/playwright-mcp/blob/main/LICENSE) |
| `ralph-loop` | Claude Code, Codex | [Anthropic plugin](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/ralph-loop) · [Apache 2.0 license](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/ralph-loop/LICENSE) |
| `superdesign` | Claude Code, Codex | [Superdesign skill source](https://github.com/superdesigndev/superdesign-skill) · [MIT license](https://github.com/superdesigndev/superdesign-skill/blob/main/LICENSE) · [Hosted service](https://superdesign.dev/) · [Vendor marketplace manifest](https://github.com/superdesigndev/superdesign-skill/blob/main/.claude-plugin/marketplace.json) · [Plugin manifest](https://github.com/superdesigndev/superdesign-skill/blob/main/.claude-plugin/plugin.json) |
| `superpowers` | Claude Code, Codex, Antigravity | [Jesse Vincent's Superpowers](https://github.com/obra/superpowers) · [MIT license](https://github.com/obra/superpowers/blob/main/LICENSE) |
| `terraform` | Claude Code, Codex, Kiro | [HashiCorp Terraform MCP server](https://github.com/hashicorp/terraform-mcp-server) · [MPL 2.0 license](https://github.com/hashicorp/terraform-mcp-server/blob/main/LICENSE) · [Kiro Power](https://github.com/kirodotdev/powers/tree/main/terraform) |

Kiro's Terraform Power lists HashiCorp as author and includes its own
steering files. The checked Power source provides no separate license
file. Superdesign's MIT notice covers its skill repository. The hosted
service terms remain unconfirmed. The applicable HashiCorp service terms
for HCP Terraform and the Terraform Registry also remain unverified.

### Manual options

- The plugins page points to manual Playwright MCP setup for Antigravity and
  Kiro, manual Terraform MCP setup for Antigravity, and the Superdesign skill
  and CLI for both clients. It also points to adapting Superpowers for Kiro
  and adapting `code-review` and `ralph-loop` for Antigravity and Kiro.
  [Plugin setup options](plugins.md) ·
  [Playwright MCP setup](https://github.com/microsoft/playwright-mcp#getting-started) ·
  [Kiro MCP directory](https://kiro.dev/mcp/#mcp-playwright) ·
  [Kiro hook triggers](https://kiro.dev/docs/hooks/types/#agent-stop)
- Siqi Chen's `humanizer` is a manual plugin or standalone skill.
  [Humanizer source](https://github.com/blader/humanizer) ·
  [MIT license](https://github.com/blader/humanizer/blob/main/LICENSE)
- Robert C. Martin's companion programs are optional for `ub-mode`.
  `crapper` measures complexity and coverage, `dryer` checks for structural
  duplication, `mutator` runs mutation tests, and `uml-viewer` visualizes
  these measurements. The first three publish BSD Zero Clause licenses.
  The checked `uml-viewer` source tree has no license file.
  [crapper](https://github.com/unclebob/crapper) ·
  [crapper license](https://github.com/unclebob/crapper/blob/master/LICENSE) ·
  [dryer](https://github.com/unclebob/dryer) ·
  [dryer license](https://github.com/unclebob/dryer/blob/master/LICENSE) ·
  [mutator](https://github.com/unclebob/mutator) ·
  [mutator license](https://github.com/unclebob/mutator/blob/main/LICENSE) ·
  [uml-viewer](https://github.com/unclebob/uml-viewer)

## Terms still unconfirmed

- Redistribution terms for the Apache Hop, Pentaho, Dagster and Stata SVGs
  in the `diagram-design` icon catalog and gallery remain unverified.
  [Cathryn Lavery's diagram-design](#cathryn-laverys-diagram-design)
- Permission to redistribute Fabio Akita's material in `verification-planning`
  and `reflect` remains unconfirmed, and neither the import-era nor the current
  source tree provides an explicit license.
  [Fabio Akita's my-skills](#fabio-akitas-my-skills)
- Superdesign's MIT notice covers its skill repository, and the terms of its
  hosted service remain unconfirmed.
  [Optional installer catalog](#optional-installer-catalog)
- The applicable HashiCorp service terms for HCP Terraform and the
  Terraform Registry remain unverified.
  [Optional installer catalog](#optional-installer-catalog)

[Back to README](../README.md)
