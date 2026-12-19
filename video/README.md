# make-video

Turns a Linear video ticket into a narrated Testkube feature video. The make-video Test Workflow runs it on the Testkube runner. Git holds the files. Testkube runs the work.

## What is here

| Path | What it is |
|---|---|
| `CLAUDE.md` | The rules Claude Code follows when it writes a script |
| `.claude/skills/feature-card/` | The skill that grounds each script in the Testkube docs |
| `.claude/settings.json` | What Claude Code may do in the script step |
| `prompt.md` | The ask sent to Claude. The ticket is added after it |
| `pipeline/` | The scripts each step runs |
| `workflow/make-video.yaml` | The Test Workflow, the same as in Testkube |

## How a run uses it

1. Testkube clones this folder to `/data/repo/video`, from the branch named in the workflow's `content.git.revision`.
2. Read the ticket: `pipeline/read-ticket.sh` saves the Linear ticket as `ticket.md`.
3. Write the script: `pipeline/write-script.sh` runs Claude Code inside this folder, so it loads `CLAUDE.md`, the skill and the settings. Claude writes `card.md` and the script.
4. Shots, voice and video: `build-shots.js`, `record.sh`, `voice.sh` and `compose.py`.
5. The video and its files are saved as run artifacts.

## Run options

| Option | What it does |
|---|---|
| `ticket` | The Linear ticket to read |
| `dry_run` | Pipeline check with a sample script. No Linear, Claude or ElevenLabs |
| `script_only` | Stops after the script. No recording and no ElevenLabs credits |
| `voice_id`, `voice_model` | The ElevenLabs voice and model |

To change how scripts are written, edit `CLAUDE.md` or the skill and push. The next run picks it up.
