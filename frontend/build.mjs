import { build } from 'esbuild';
import { spawnSync } from 'node:child_process';
import { mkdirSync, copyFileSync, appendFileSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';

const require = createRequire(import.meta.url);
const output = resolve('../src/figurecheck/web/static/glass');
mkdirSync(output, { recursive: true });
// esbuild only writes a legal file when a dependency has linked comments.
writeFileSync(resolve(output, 'cloud.js.LEGAL.txt'), '');
// Authentication runs only when cloud saves are configured. Pin it to this release.
await build({
  stdin: { contents: 'export { createClient } from "@supabase/supabase-js"', resolveDir: process.cwd() },
  outfile: resolve(output, 'cloud.js'), globalName: 'supabase',
  // Preserve the SDK's whitespace character set across source-control line endings.
  supported: { 'template-literal': false },
  bundle: true, minify: true, format: 'iife', target: ['es2022'], legalComments: 'linked',
  define: { 'process.env.NODE_ENV': '"production"' },
});
appendFileSync(resolve(output, 'cloud.js.LEGAL.txt'),
  '\nSupabase JS\n' + readFileSync('node_modules/@supabase/supabase-js/LICENSE', 'utf8').replaceAll('\r\n','\n'));
await build({
  entryPoints: ['src/main.tsx'], outfile: resolve(output, 'glass.js'),
  bundle: true, minify: true, format: 'iife', target: ['es2022'],
  jsx: 'automatic', legalComments: 'linked',
  define: { 'process.env.NODE_ENV': '"production"' },
});
appendFileSync(resolve(output, 'glass.js.LEGAL.txt'),
  '\nPapa Parse\n' + readFileSync(resolve(dirname(require.resolve('papaparse')), 'LICENSE'), 'utf8').replaceAll('\r\n','\n'));
// Only rich replies load the Markdown, MathML and layout libraries.
await build({
  entryPoints:['src/answerTools.ts'], outfile:resolve(output,'answer-tools.js'),
  bundle:true, minify:true, format:'esm', target:['es2022'], legalComments:'inline',
});
const diagramRequire = createRequire(require.resolve('@dagrejs/dagre'));
const notices = ['marked','katex','@dagrejs/dagre','@dagrejs/graphlib'].map(name=>{
  const entry = (name === '@dagrejs/graphlib' ? diagramRequire : require).resolve(name);
  return name+'\n'+readFileSync(resolve(dirname(entry),'../LICENSE'),'utf8').replaceAll('\r\n','\n');
});
appendFileSync(resolve(output,'glass.js.LEGAL.txt'),'\n'+notices.join('\n'));
const cli = resolve(dirname(require.resolve('@tailwindcss/cli/package.json')), 'dist/index.mjs');
const css = spawnSync(process.execPath, [cli, '-i', 'src/glass.css', '-o', resolve(output, 'glass.css'), '--minify'], { stdio: 'inherit' });
if (css.status !== 0) process.exit(css.status || 1);
copyFileSync('vendor/liquid-glass/LICENSE', resolve(output, 'LICENSE.txt'));
const typeface = resolve('node_modules/@fontsource-variable/dm-sans');
copyFileSync(resolve(typeface, 'files/dm-sans-latin-wght-normal.woff2'), resolve(output, 'dm-sans.woff2'));
copyFileSync(resolve(typeface, 'LICENSE'), resolve(output, 'dm-sans-LICENSE.txt'));
