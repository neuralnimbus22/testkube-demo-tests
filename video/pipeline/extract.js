// Pulls the JSON script out of Claude's answer and checks its shape.
const fs = require('fs');
const raw = fs.readFileSync(process.argv[2], 'utf8');
const start = raw.indexOf('{');
const end = raw.lastIndexOf('}');
if (start < 0 || end <= start) {
  console.error('Claude did not return JSON. First part of the answer:');
  console.error(raw.slice(0, 1500));
  process.exit(1);
}
const script = JSON.parse(raw.slice(start, end + 1));
if (!Array.isArray(script.shots)) {
  console.error('The JSON has no shots list.');
  process.exit(1);
}
fs.writeFileSync(process.argv[3], JSON.stringify(script, null, 2) + '\n');
console.log('Script: ' + script.title + ', ' + script.shots.length + ' shots');
