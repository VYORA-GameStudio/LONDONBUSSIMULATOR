import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { type AssetBudget, checkArchitecture, checkBudgets, checkLicenses, listFiles } from './rules.ts';

const root = fileURLToPath(new URL('../../', import.meta.url));
const files = listFiles(root);
const budgets = JSON.parse(readFileSync(new URL('./budgets.json', import.meta.url), 'utf8')) as AssetBudget[];
const problems = [...checkLicenses(root, files), ...checkBudgets(root, files, budgets), ...checkArchitecture(root, files)];

for (const p of problems) console.error(`✘ ${p.file}: ${p.message}`);
console.log(problems.length ? `${problems.length} problema(s)` : `Validación correcta: ${files.length} ficheros`);
process.exitCode = problems.length ? 1 : 0;
