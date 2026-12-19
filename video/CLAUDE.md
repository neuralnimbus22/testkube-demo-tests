# Testkube feature videos

Claude Code runs in this folder during the "Write the script with Claude" step of the make-video Test Workflow. It reads one Linear ticket and writes the script for a short Testkube feature video. These rules hold for every script.

## Before you write

Use the feature-card skill first. It finds the Testkube feature, reads its docs page and saves the card as card.md. Write the script from that card.

## The video

- Each shot is a caption card or a terminal window where an AI tool works with Testkube. A narrator speaks over every shot.
- About 60 to 120 seconds of narration in total, so about 150 to 300 words.
- The first shot opens with the ticket's question. The last shot closes with what the viewer can now do.
- Follow the ticket's "What the video shows" list, in order.
- Skip anything that needs the Testkube dashboard or a web browser. The terminal cannot show it.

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
- commands: at most one command, only for a shot that shows the AI tool at work. Otherwise an empty list.

## Allowed commands

- claude mcp list
- claude -p "a question about this Testkube environment. Answer in three short lines, without customer or company names."

No other commands. No dollar signs, pipes, semicolons or quotes inside quotes.

## Output

Return only JSON, with no other text:

{ "title": "video title", "shots": [ { "caption": "headline", "say": "narration", "commands": [] } ] }
