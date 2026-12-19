// Turns script.json into one narration text per shot, a VHS tape for each shot
// that shows a command, and shots.json, which the video builder reads.
const fs = require('fs');
const scriptPath = process.argv[2];
const work = process.argv[3];
const dry = process.env.DRY_RUN === 'true';
const script = JSON.parse(fs.readFileSync(scriptPath, 'utf8'));
if (!Array.isArray(script.shots) || script.shots.length === 0) {
  console.error('The script has no shots.');
  process.exit(1);
}
const allowed = [
  /^claude mcp list$/,
  /^claude -p "[^"$`;|&<>\\]{3,300}"$/
];
if (dry) allowed.push(/^echo "[^"$`;|&<>\\]{0,200}"$/);
const theme = '{ "name": "Testkube Light", "background": "#ffffff", "foreground": "#1f2328", "cursor": "#5840c8", "selection": "#e4dffb", "black": "#1f2328", "red": "#cf222e", "green": "#116329", "yellow": "#7d4e00", "blue": "#5840c8", "magenta": "#8250df", "cyan": "#1b7c83", "white": "#6e7781", "brightBlack": "#57606a", "brightRed": "#a40e26", "brightGreen": "#1a7f37", "brightYellow": "#633c01", "brightBlue": "#6d55d8", "brightMagenta": "#a475f9", "brightCyan": "#3192aa", "brightWhite": "#8c959f" }';
fs.mkdirSync(work + '/shots', { recursive: true });
const manifest = [];
script.shots.forEach((shot, i) => {
  const id = String(i + 1).padStart(2, '0');
  const say = String(shot.say || '').trim();
  const raw = Array.isArray(shot.commands) ? shot.commands : (Array.isArray(shot.type) ? shot.type : []);
  const list = raw.map((c) => String(c).trim()).filter(Boolean);
  let caption = String(shot.caption || '').trim();
  if (!caption) {
    const echo = list.map((c) => c.match(/^echo "(.*)"$/)).find(Boolean);
    caption = echo ? echo[1] : String(script.title || '');
  }
  const commands = list.filter((c) => {
    if (c === 'clear' || (!dry && /^echo /.test(c))) return false;
    const ok = allowed.some((rule) => rule.test(c));
    if (!ok) console.log('Shot ' + id + ': left out a command that is not allowed: ' + c);
    return ok;
  });
  if (commands.length) {
    const tape = [
      'Output "' + work + '/shots/shot-' + id + '.mp4"',
      'Output "' + work + '/shots/shot-' + id + '.txt"',
      'Set Shell "bash"',
      'Set FontSize 28',
      'Set Width 1600',
      'Set Height 790',
      'Set Padding 36',
      'Set TypingSpeed 35ms',
      'Set Theme ' + theme,
      'Sleep 500ms'
    ];
    commands.forEach((c) => {
      tape.push('Type `' + c + '`', 'Sleep 400ms', 'Enter', 'Sleep 700ms', 'Hide', 'Wait@180s', 'Show', 'Sleep 2500ms');
    });
    fs.writeFileSync(work + '/shots/shot-' + id + '.tape', tape.join('\n') + '\n');
  }
  fs.writeFileSync(work + '/shots/say-' + id + '.txt', say + '\n');
  manifest.push({ id: id, caption: caption, terminal: commands.length > 0 });
  const words = say.split(/\s+/).filter(Boolean).length;
  console.log('Shot ' + id + ': ' + (commands.length ? 'terminal, ' + commands.length + ' command(s)' : 'caption card') + ', ' + words + ' words');
});
fs.writeFileSync(work + '/shots/shots.json', JSON.stringify(manifest, null, 2) + '\n');
const narration = script.shots.map((s) => String(s.say || '').trim()).join('\n\n');
fs.writeFileSync(work + '/narration.txt', narration + '\n');
console.log('Title: ' + (script.title || '(none)'));
