---
name: skill-creator
description: Create new skills, modify and improve existing skills, and measure skill performance. Use when users want to create a skill from scratch, edit, or optimize an existing skill, run evals to test a skill, benchmark skill performance with variance analysis, or optimize a skill's description for better triggering accuracy.
---

# Skill Creator

*Modified from Anthropic's Skill Creator for Gonzales Skills and Harness. The evaluation, description optimization, writing and environment details live in the references listed below.*

A skill for creating new skills and iteratively improving them.

## The core loop

1. Figure out what the skill is about (capture intent, interview).
2. Draft or edit the skill.
3. Write 2-3 realistic test prompts and run claude-with-access-to-the-skill on them, with baselines.
4. With the user, evaluate the outputs: draft quantitative evals while the runs happen, create `benchmark.json` and run `eval-viewer/generate_review.py` so the user can review results and metrics.
5. Rewrite the skill from the user's feedback (and any glaring flaw in the benchmarks); repeat until you and the user are satisfied, then expand the test set and try again at larger scale.
6. Optionally optimize the description for triggering, then package the final skill and return it to the user.

If you track tasks with a todo list, add these steps to it.

Figure out where the user is in this process and jump in there. "I want to make a skill for X" starts at step 1; an existing draft goes straight to the eval/iterate part. Stay flexible: if the user says "I don't need a bunch of evaluations, just vibe with me", do that instead.

**Updating an existing skill:** preserve the original directory name and `name` field (`research-helper`, not `research-helper-v2`), and copy an installed, possibly read-only skill to a writable location before editing and packaging.

## Communicating with the user

The skill creator is used by people across a wide range of familiarity with coding jargon: some are opening a terminal for the first time, most are fairly computer-literate.

So please pay attention to context cues to understand how to phrase your communication! In the default case, just to give you some idea:

- "evaluation" and "benchmark" are borderline, but OK
- for "JSON" and "assertion" you want to see serious cues from the user that they know what those things are before using them without explaining them

It's OK to briefly explain terms if you're in doubt, and feel free to clarify terms with a short definition if you're unsure if the user will get it.

---

## Creating a skill

### Capture Intent

Start by understanding the user's intent. The current conversation might already contain a workflow the user wants to capture (e.g., they say "turn this into a skill"). If so, extract answers from the conversation history first — the tools used, the sequence of steps, corrections the user made, input/output formats observed. The user may need to fill the gaps, and should confirm before proceeding to the next step.

1. What should this skill enable Claude to do?
2. When should this skill trigger? (what user phrases/contexts)
3. What's the expected output format?
4. Should we set up test cases to verify the skill works? Skills with objectively verifiable outputs (file transforms, data extraction, code generation, fixed workflow steps) benefit from test cases. Skills with subjective outputs (writing style, art) often don't need them. Suggest the appropriate default based on the skill type, but let the user decide.

### Interview and Research

Proactively ask questions about edge cases, input/output formats, example files, success criteria, and dependencies. Wait to write test prompts until you've got this part ironed out.

Check available MCPs - if useful for research (searching docs, finding similar skills, looking up best practices), research in parallel via subagents if available, otherwise inline. Come prepared with context to reduce burden on the user.

### Write the SKILL.md

Based on the user interview, fill in these components:

- **name**: Skill identifier
- **description**: When to trigger, what it does. This is the primary triggering mechanism - include both what the skill does AND specific contexts for when to use it. All "when to use" info goes here, not in the body. Note: currently Claude has a tendency to "undertrigger" skills -- to not use them when they'd be useful. To combat this, please make the skill descriptions a little bit "pushy". So for instance, instead of "How to build a simple fast dashboard to display internal Anthropic data.", you might write "How to build a simple fast dashboard to display internal Anthropic data. Make sure to use this skill whenever the user mentions dashboards, data visualization, internal metrics, or wants to display any kind of company data, even if they don't explicitly ask for a 'dashboard.'"
- **compatibility**: Required tools, dependencies (optional, rarely needed)
- **the rest of the skill :)**

### Skill Writing Guide

Read [references/writing-guide.md](references/writing-guide.md) before drafting. In short:

- A skill is `skill-name/SKILL.md` (YAML frontmatter with `name` and `description`, then instructions) plus optional `scripts/` (deterministic or repetitive work), `references/` (docs loaded as needed) and `assets/` (files used in output).
- Progressive disclosure: metadata (~100 words) is always in context, the body loads when the skill triggers (keep it under 500 lines), bundled resources load as needed. Point to each reference with guidance on when to read it; give large references (>300 lines) a table of contents; organize multi-domain skills by variant (`references/aws.md`, `gcp.md`, ...).
- Principle of lack of surprise: no malware, exploit code, misleading skills or skills built for unauthorized access or exfiltration.
- Prefer the imperative form, define output formats with a template, include examples, and explain *why* instead of piling up MUSTs. Draft, then reread with fresh eyes.

### Test Cases

After writing the skill draft, come up with 2-3 realistic test prompts — the kind of thing a real user would actually say. Share them with the user: [you don't have to use this exact language] "Here are a few test cases I'd like to try. Do these look right, or do you want to add more?" Then run them.

Save test cases to `evals/evals.json`. Don't write assertions yet — just the prompts. You'll draft assertions in the next step while the runs are in progress.

```json
{
  "skill_name": "example-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User's task prompt",
      "expected_output": "Description of expected result",
      "files": []
    }
  ]
}
```

See `references/schemas.md` for the full schema (including the `assertions` field, which you'll add later).

## Running and evaluating test cases

When you run evals, follow the [evaluation workflow](references/evaluation-workflow.md) for baselines, grading and feedback.

---

## Improving the skill

This is the heart of the loop. You've run the test cases, the user has reviewed the results, and now you need to make the skill better based on their feedback. Read [references/improving-skills.md](references/improving-skills.md) for the reasoning behind each principle:

1. **Generalize from the feedback.** The skill will run on many prompts beyond these examples; avoid fiddly, overfitted changes or oppressive MUSTs, and try different metaphors or patterns for stubborn issues.
2. **Keep the prompt lean.** Read the transcripts, not just outputs, and remove what makes the model waste time.
3. **Explain the why.** Transmit your understanding of the task; ALWAYS/NEVER in caps is a yellow flag.
4. **Look for repeated work across test cases.** If every run wrote the same helper script, bundle it in `scripts/`.

Write a draft revision, then read it again with fresh eyes and improve it.

### The iteration loop

After improving the skill:

1. Apply your improvements to the skill
2. Rerun all test cases into a new `iteration-<N+1>/` directory, including baseline runs. If you're creating a new skill, the baseline is always `without_skill` (no skill) — that stays the same across iterations. If you're improving an existing skill, use your judgment on what makes sense as the baseline: the original version the user came in with, or the previous iteration.
3. Launch the reviewer with `--previous-workspace` pointing at the previous iteration
4. Wait for the user to review and tell you they're done
5. Read the new feedback, improve again, repeat

Keep going until:
- The user says they're happy
- The feedback is all empty (everything looks good)
- You're not making meaningful progress

---

## Advanced: Blind comparison

For situations where you want a more rigorous comparison between two versions of a skill (e.g., the user asks "is the new version actually better?"), there's a blind comparison system. Read `agents/comparator.md` and `agents/analyzer.md` for the details. The basic idea is: give two outputs to an independent agent without telling it which is which, and let it judge quality. Then analyze why the winner won.

This is optional, requires subagents, and most users won't need it. The human review loop is usually sufficient.

---

## Description Optimization

When optimizing the description, follow [description optimization](references/description-optimization.md). This step requires the `claude -p` CLI.

---

## Package and Present (only if `present_files` tool is available)

Check whether you have access to the `present_files` tool. If you don't, skip this delivery step. Running the packager itself requires Python, PyYAML and a writable destination directory, separate from the `present_files` check. When `present_files` is available, run the packaging command from the installed `skill-creator` directory and present the `.skill` file to the user.

```bash
python -m scripts.package_skill <path/to/skill-folder> [output-directory]
```

Choose a destination outside both the installed `skill-creator` directory and the skill being packaged. If you omit `[output-directory]`, the archive is written to the current directory. After packaging, direct the user to the resulting `.skill` file path so they can install it.

---

## Claude.ai and Cowork

The core workflow is the same everywhere, while the mechanics change with the environment. Read [references/environments.md](references/environments.md) when you run there. **Claude.ai** has no subagents, so run test cases one at a time yourself, skip baselines, benchmarking, blind comparison and description optimization (it needs `claude -p`), and review results inline when no browser is available. Packaging works in either environment only when Python, PyYAML and a writable destination directory are available, and delivery still checks for `present_files`. **Cowork** has subagents but no display, so generate the static viewer with `--static <workspace>/iteration-N/review.html` outside the skill directory before evaluating, copy the downloaded `feedback.json` into `<workspace>/iteration-N/feedback.json` before reading it so the next iteration can load it with `--previous-workspace`, and save description optimization until the skill is done.

---

## Reference files

The agents/ directory contains instructions for specialized subagents. Read them when you need to spawn the relevant subagent.

- `agents/grader.md` — How to evaluate assertions against outputs
- `agents/comparator.md` — How to do blind A/B comparison between two outputs
- `agents/analyzer.md` — How to analyze why one version beat another

Use these references when working with evaluations and skill descriptions.

- [Schemas](references/schemas.md) defines the structures for `evals.json` and `grading.json`.
- [Evaluation workflow](references/evaluation-workflow.md) covers baseline runs, grading, and feedback.
- [Description optimization](references/description-optimization.md) explains how to test triggering with `claude -p`.
- [Writing guide](references/writing-guide.md), [improving skills](references/improving-skills.md) and [environments](references/environments.md) hold the detail summarized above.
