// Reads Claude Code's stream-json output. Prints what Claude had to work with and
// each tool it used, so the run log shows the CLAUDE.md and skills from Git at work.
// Writes Claude's final answer to the second file.
const fs = require('fs');
const lines = fs.readFileSync(process.argv[2], 'utf8').split('\n').filter(Boolean);
const names = (list) => (Array.isArray(list) ? list.map((s) => (typeof s === 'string' ? s : s.name)).join(', ') : '');
let result = '';
for (const line of lines) {
  let m;
  try { m = JSON.parse(line); } catch (e) { continue; }
  if (m.type === 'system' && m.subtype === 'init') {
    console.log('Claude Code ' + (m.claude_code_version || '') + ', model ' + m.model + ', working in ' + m.cwd);
    if (m.skills) console.log('Skills it can use: ' + names(m.skills));
    if (m.slash_commands) console.log('Commands it can use: ' + names(m.slash_commands));
  }
  if (m.type === 'assistant' && m.message && Array.isArray(m.message.content)) {
    for (const c of m.message.content) {
      if (c.type !== 'tool_use') continue;
      const i = c.input || {};
      const what = i.skill || i.command || i.url || i.file_path || i.query || i.pattern || '';
      console.log('Tool used: ' + c.name + (what ? ' ' + what : ''));
    }
  }
  if (m.type === 'result') {
    result = typeof m.result === 'string' ? m.result : '';
    console.log('Claude finished: ' + m.subtype + ', ' + m.num_turns + ' turns, ' + Math.round((m.duration_ms || 0) / 1000) + ' s');
    if (m.is_error) console.error('Claude reported an error: ' + result.slice(0, 500));
  }
}
fs.writeFileSync(process.argv[3], result);
if (!result) {
  console.error('Claude gave no final answer.');
  process.exit(1);
}
