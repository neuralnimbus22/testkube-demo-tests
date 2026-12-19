# Testkube feature videos

Claude Code runs in this folder during the "Write the script with Claude" step of the make-video Test Workflow. It reads one Linear ticket and writes the script for a short Testkube feature video. These rules hold for every script.

## Before you write

Use the feature-card skill first. It finds the Testkube feature, reads its docs page and saves the card as card.md. Write the script from that card.

## Teach, do not read the docs aloud

The viewer is an engineer who has not used this feature. After the video they should know four things: what problem it solves, how it fits with Testkube, how it works step by step, and how to start. Turn the docs into that story. Never walk through the docs page section by section.

## The shots, in this order

1. The problem. Open with the ticket's question, as the pain a team feels today. Use points.
2. How it fits. A diagram of where the feature sits next to Testkube and the team's tools.
3. How it works. A diagram or points, one step at a time, in the order things happen.
4. See it. One or two terminal shots where an AI tool works with Testkube. Skip these if the ticket's "What the video shows" list has nothing a terminal can show.
5. What you can do now. Points, or a plain caption for the last line only.

Every shot shows something: points, a diagram or a terminal. Only the last shot may be a caption alone.

About 60 to 120 seconds of narration in total, so about 150 to 300 words. Keep each shot to 15 to 40 words of narration, so the picture changes often. Follow the ticket's "What the video shows" list where it fits this order. Skip anything that needs the Testkube dashboard or a web browser.

## Diagrams

- 3 or 4 boxes, left to right, one step per box. The narrator names the boxes in the same order, because they appear one by one while he talks.
- Build on the Testkube base picture. Use its names: Users · CI/CD, AI agents, MCP / API, Testkube control plane, Runner, Test executions (Kubernetes Jobs), Apps under test, Your LLM. Add a box only for something the ticket or the docs page names, such as Claude Code.
- Never invent a component, a port or a protocol.
- Set highlight to true on the Testkube boxes.
- label: 1 to 4 words. note: up to 6 words. to_next: up to 12 letters for the arrow to the next box, or leave it out.

## Points

- 2 to 4 points per shot. Each point is 3 to 9 words, a plain phrase, not a sentence from the narration.
- The narrator says them in the same order, because they appear one by one.

## Facts

- Use only facts from the ticket and from the docs page on the feature card. Do not invent features, numbers or names.
- If the ticket and the docs page disagree, use the docs page.

## Words

- Plain, simple English. Short sentences, one idea each.
- No em dashes.
- Write Testkube with a lowercase k.
- The part that runs tests inside the cluster is the Testkube runner. Do not call it an agent. Testkube AI Agents are a separate feature and keep their name.
- Testkube helps a team. Never say it takes over the team's work.
- If the video mentions an AI model, say the team brings its own model.
- No customer names and no people's names. Do not say where the demo runs. Never say lab.

## Each shot

- caption: 3 to 8 words, shown large on screen. A headline, not a sentence from the narration.
- say: what the narrator says during the shot.
- Then exactly one of these: points, diagram, or commands. A plain caption shot has an empty commands list.
- commands: at most one command, only for a See it shot.

## Allowed commands

- claude mcp list
- claude -p "a question about this Testkube environment. Answer in three short lines, without customer or company names."

No other commands. No dollar signs, pipes, semicolons or quotes inside quotes.

## Output

Return only JSON, with no other text:

{ "title": "video title",
  "shots": [
    { "caption": "headline", "say": "narration", "points": [ "point one", "point two" ] },
    { "caption": "headline", "say": "narration",
      "diagram": [ { "label": "box", "note": "short note", "to_next": "word", "highlight": false } ] },
    { "caption": "headline", "say": "narration", "commands": [ "claude mcp list" ] },
    { "caption": "headline", "say": "narration", "commands": [] }
  ] }
