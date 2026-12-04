---
name: drawio
description: Generate editable .drawio files (draw.io / diagrams.net) with optional PNG/SVG/PDF export or an app.diagrams.net link. Use for draw.io requests, AWS or infrastructure architecture with official AWS icons, diagrams the user will keep editing, and flowchart, sequence or ER as .drawio. Not for styled HTML/SVG pages.
argument-hint: "<format> <description>"
---

# Draw.io Diagram Skill

Generate draw.io diagrams as native `.drawio` files. Optionally export to PNG, SVG, or PDF with embedded XML (so the exported file stays editable in draw.io).

## Choose the authoring route first

Check for the draw.io CLI before choosing (paths in [draw.io CLI](#drawio-cli)). Without it, Mermaid conversion, ELK layout and image export are unavailable: hand-written XML is the only authoring route, and the deliverable is the `.drawio` file (or a `url`).

| Diagram | Route | Why |
|---------|-------|-----|
| **AWS / cloud architecture** (VPC, subnets, nested containers) | **Hand-written XML** with the layout grid below | Spatial position carries meaning. Auto-layout destroys it — see `references/general-diagrams.md` for proof. |
| Flowchart, sequence, class, state, ER, gantt, mindmap, C4, journey | **Mermaid → CLI converts** | draw.io's parser lays it out for you. Far more reliable than hand-positioning. |
| Anything needing precise styling or a specific shape library | Hand-written XML | Full control. |

## Pipeline

The request may start with an output format (`png`, `svg`, `pdf`, `url`); with no format, the deliverable is the `.drawio` alone.

Paths under `references/` and `scripts/` are relative to this skill's directory, not to the working directory; resolve them against the skill's install location before reading or running anything.

1. **Author → `.drawio`**
   - Mermaid: write `diagram.mmd`, then `drawio -x -f xml -o diagram.drawio diagram.mmd`, then delete the `.mmd`.
   - XML: write `diagram.drawio` directly following the rules below.
2. **Validate** — always run the validator before delivering (see [Validation](#validation)).
3. **Deliver**
   - no format → keep `diagram.drawio`
   - `png` / `svg` / `pdf` → export with `-e` (embedded XML). **Keep the `.drawio` source** — the user needs it for future edits. Both files coexist.
     After exporting, look at the rendered image if your harness can display it: the validator cannot see overlaps, so check that no arrow crosses an icon or a label and no two arrows share a segment. Fix the XML, re-validate and re-export before delivering.
   - `url` → build an `app.diagrams.net` link (see `references/general-diagrams.md`)
4. **Open** the result. If opening fails, print the absolute path.

## draw.io CLI

Detect the platform, then locate the binary:

| Platform | Path |
|----------|------|
| macOS | `/Applications/draw.io.app/Contents/MacOS/draw.io` |
| Linux | `drawio` (usually on PATH) |
| WSL2 (`/proc/version` contains `microsoft`) | `"/mnt/c/Program Files/draw.io/draw.io.exe"` |
| Windows | `"C:\Program Files\draw.io\draw.io.exe"` |

```bash
drawio -x -f <format> -e -b 10 -o <output> <input>
```

`-x` export · `-f` format (`xml`, png, svg, pdf) · `-e` embed diagram XML · `-b` border · `-o` output · `-s` scale · `-a` all pages (PDF) · `--layout <preset>` run an ELK layout.

Opening: `open` (macOS) · `xdg-open` (Linux) · `cmd.exe /c start "" "$(wslpath -w <file>)"` (WSL2) · `start` (Windows).

**Do not use `--layout libavoid`.** It hangs indefinitely and never writes output. Obstacle avoidance must be done manually — that is what the routing rules below are for.

**Do not use `--layout` at all on AWS container diagrams.** ELK resizes service icons to fill their subnet, shrinks containers to hug their children, and pushes labels onto container borders. It is fine for flowcharts, wrong for architecture.

---

# AWS Architecture Diagrams

Read these three rules before writing XML. Exact icon, group and connector
styles live in **`references/aws-styles.md`**; copy them, do not improvise.

## RULE 1 — Always use the official service name

Every AWS icon label MUST be the official service name, including the `Amazon` or `AWS` prefix: `Amazon EC2`, `Amazon S3`, `AWS Lambda`, `Amazon RDS`, `Elastic Load Balancing` — never `EC2`, `S3`, `Lambda`, `Database` or `Load Balancer`. Use current names: `Amazon Data Firehose` (not Kinesis Data Firehose, renamed Feb 2024), `Amazon SageMaker AI` (renamed Dec 2024). The prefix is not interchangeable. Look up the exact name and its `resIcon` in **`references/aws-service-catalog.md`** — do not guess it. Sub-resources AWS documents in lowercase stay lowercase: `NAT gateway`, `internet gateway`, `Availability Zone`. Long official names change the layout maths — see RULE 2.

## RULE 2 — Layout grid

Fixed pitches. Derive every coordinate from the formulas below instead of inventing spacing.

- Service icon size: **60×60** (never resize; `aspect=fixed`)
- Column: `COL(c) = X0 + c*160` — **160px horizontal pitch is the minimum** that keeps official service names from colliding
- Row: `ROW(r) = Y0 + r*150`
- Container padding: 20px from all edges; 30px between sibling containers
- Container header (`startSize` / label band): 30px, so the first child row starts at `y >= 40`

**Labels.** `verticalLabelPosition=bottom;verticalAlign=top;` puts the name under the icon. `labelWidth` and `whiteSpace=wrap` have **no effect** on bottom labels — verified. So:

- name ≤ 18 characters → single line, reserve 20px below the icon
- name > 18 characters → insert an explicit break `&#xa;` at a word boundary, reserve 36px

```
value="Amazon Simple&#xa;Notification Service"
```

## RULE 3 — Arrows must never overlap

Draw.io's router has **no obstacle awareness**. Full playbook and a worked example: **`references/edge-routing.md`**.

- **3a. One connection point per edge.** Declare `exitX/exitY/entryX/entryY` (with `Dx/Dy=0`) on every edge; fan out N edges on one side with `0.25`, `0.5`, `0.75`; never reuse a fraction on the same side of the same node.
- **3b. Never attach to the bottom of an icon** (`exitY=1` / `entryY=1` crosses its label). Use top, left or right; to go down, leave from a side at the icon's own y, then descend in a corridor. A descending vertical must not land in another icon's label span (centre ±60px) or a container header label.
- **3c. Route skip-edges through a corridor** with two waypoints on its centreline: vertical between columns `c` and `c+1` at `x = X0 + c*160 + 110`; horizontal below row `r` at `y = Y0 + r*150 + 125`. Reserve one empty band inside the outermost container as the long-haul corridor before placing icons.
- **3d. The edge's `parent` is the nearest common ancestor** of source and target (same subnet → the subnet; different subnets → the VPC; across the VPC → AWS Cloud or `"1"`). Waypoints use that container's coordinates; a wrong parent sends the arrow to a corner.
- **3e. Stagger labels** of parallel edges with the geometry's relative `x` (`-1` source … `1` target) plus `<mxPoint as="offset" x="0" y="-10" />`, and always add `labelBackgroundColor=#FFFFFF;`.

### Pre-write checklist

1. No two edges share a connection point on the same side of the same node.
2. No edge attaches to the bottom of an icon.
3. Every edge whose straight path crosses a third icon has corridor waypoints.
4. Every edge's `parent` is the nearest common ancestor of source and target.
5. Parallel edges have staggered labels; every edge label has a white background.
6. Every edge `mxCell` contains an `<mxGeometry>` **child element** — a self-closing edge cell does not render.
7. `jettySize=20` on orthogonal edges so the arrowhead has a clean straight approach.

Deep dive and worked examples: **`references/edge-routing.md`**.

## Styles at a glance

- **Icons** — a service: `shape=mxgraph.aws4.resourceIcon;resIcon=<name>` with the category `fillColor` and `strokeColor=#ffffff`; a specific resource: `shape=mxgraph.aws4.<name>` with `strokeColor=none`; VPC components and external actors: white tile, `strokeColor=#232F3E`. Never resize (`aspect=fixed`). `gradientColor=none` is required; never emit `gradientColor=#RRGGBB` or `gradientDirection`.
- **Groups** — nesting order: External actors → AWS Cloud → AWS Account → Region → VPC → Availability Zone → Subnet → services. Annotate CIDR blocks on VPC and subnets; mark Multi-AZ / Auto Scaling where relevant.
- **Connectors** — orthogonal, `jettySize=20`. Use open arrows for synchronous flow and dashed pink async flow. Encrypted flow is dashed red with `endArrow=classic;endFill=1`. Label with protocol and port (`HTTPS 443`, `TCP 5432`).

Base styles, the category colour table, group colours and placement by scope: **`references/aws-styles.md`**.

---

# XML structure

```xml
<mxfile host="app.diagrams.net">
  <diagram id="diagram-1" name="Architecture">
    <mxGraphModel dx="1434" dy="759" grid="1" gridSize="10" guides="1"
      tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1"
      pageWidth="1169" pageHeight="827" math="0" shadow="0" adaptiveColors="auto">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

- Use the full `<mxfile>` wrapper; a bare `<mxGraphModel>` **fails XSD validation**.
- `adaptiveColors="auto"` enables dark-mode adaptation.
- IDs `0` and `1` are reserved; start your own at `2` and keep them unique.
- Landscape `1169×827` for architecture.
- **Never emit XML comments** (`<!-- -->`) — they waste tokens and can break parsing.
- Escape `&`→`&amp;`, `<`→`&lt;`, `>`→`&gt;`, `"`→`&quot;` in attribute values.
- Line breaks in labels: `&#xa;`. Never `\n`.
- Add `html=1` to every style.

Layers, tags, custom metadata, placeholders, dark-mode `light-dark()`, and cross-functional tables: **`references/drawio-xml-reference.md`**.

## Validation

Run before delivering. The XSD checks structure only — it will happily accept an invalid shape name — so the shape-name check is a separate and necessary step.

```bash
<skill-dir>/scripts/validate-drawio.sh diagram.drawio
```

It verifies XML well-formedness, XSD conformance, that every `resIcon`/`shape`/`grIcon` name exists, that no edge cell is self-closing, that no gradient is used, and that no XML comment slipped in.
It also checks that ids are unique, that every `parent` resolves, and that no label contains a literal `\n`. Fix every `FAIL` and re-run until the file prints `PASS` (exit code 0). If it prints `skip  xmllint not installed`, well-formedness and XSD were not checked and the result is weaker. It needs `python3`; `xmllint` is optional.

## Troubleshooting

Blank coloured square → unknown `resIcon`/`shape` (check `references/valid-aws4-resicons.tsv`; names are `snake_case`). Arrow crosses an icon → 3c; arrows on top of each other → 3a; arrow flies to a corner → 3d; arrow crosses an icon's own name → 3b; edge missing → self-closing edge cell, add `<mxGeometry relative="1" as="geometry" />`; labels overlap → RULE 2; blank diagram → missing `id="0"` / `id="1"`; `--layout libavoid` never finishes → do not use it; CLI not found → deliver the `.drawio` and say which install unlocks export.

## References

| File | Contents |
|------|----------|
| `references/aws-service-catalog.md` | Official service names → `resIcon` → category colour |
| `references/aws-styles.md` | Icon forms, base styles, category colours, group containers, connector styles |
| `references/edge-routing.md` | Anti-overlap routing playbook with worked examples |
| `references/drawio-xml-reference.md` | Layers, tags, metadata, placeholders, dark mode, tables |
| `references/general-diagrams.md` | Mermaid route, ELK presets, URL output, non-AWS shapes |
| `references/valid-aws4-resicons.tsv` | 554 valid `resIcon` names with titles and official colours |
| `references/valid-aws4-shapes.tsv` | 595 valid dedicated shape names |
| `references/valid-aws4-groups.tsv` | 19 valid container `grIcon` names |
| `references/mxfile.xsd` | Schema for structural validation |
| `references/examples/` | Validated, overlap-free diagrams to copy from |

Start from an example in `references/examples/` whenever the request matches one — the coordinates and routing there are already verified.
