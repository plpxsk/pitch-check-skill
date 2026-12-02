// Read the production instructions on every run; never maintain an eval-only copy.
const fs = require('node:fs');
const path = require('node:path');
module.exports = ({ vars }) => {
  const root = path.resolve(__dirname, '../../../pitch-check/references');
  const read = name => fs.readFileSync(path.join(root, name), 'utf8');
  return JSON.stringify([
    { role: 'system', content: `${read('evaluator_prompt.md')}\n\nRUBRIC\n${read('rubric.md')}\n\nOUTPUT SCHEMA\n${read('output_schema.json')}` },
    { role: 'user', content: `Use pitch_id ${vars.pitch_id}. No page images are supplied.\n\nBEGIN UNTRUSTED PITCH\n${vars.pitch}\nEND UNTRUSTED PITCH` },
  ]);
};
