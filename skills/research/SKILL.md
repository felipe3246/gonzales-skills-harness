---
name: research
description: Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. Use when the user wants a topic researched, docs or API facts gathered, or reading legwork delegated to a background agent.
---

Delegate the research so you keep working while it reads.

**With the `researcher` subagent** (this collection's read-only research agent):

1. Brief it with the question, the scope and any starting sources. Run it in the background when the client allows.
2. It investigates primary sources and returns one cited Markdown report as its final message. It does not write files.
3. Save that report yourself, unchanged, as a single Markdown file where the repo already keeps such notes; match the existing convention, and if there is none, use its suggested file name somewhere sensible and say where.

**If the `researcher` subagent is not available**, spin up a **background agent** to do the research. Its job:

1. Investigate the question against **primary sources** (official docs, source code, specs, first-party APIs), not a secondary write-up of them. Follow every claim back to the source that owns it.
2. Write the findings to a single Markdown file, citing each claim's source.
3. Save it where the repo already keeps such notes; match the existing convention, and if there is none, put it somewhere sensible and say where.
