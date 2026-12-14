import { build } from 'esbuild';
import { spawnSync } from 'node:child_process';
import { mkdirSync, copyFileSync, appendFileSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';

const require = createRequire(import.meta.url);
const output = resolve('../src/figurecheck/web/static/glass');
mkdirSync(output, { recursive: true });
await build({
  entryPoints: ['src/main.tsx'], outfile: resolve(output, 'glass.js'),
  bundle: true, minify: true, format: 'iife', target: ['es2022'],
  jsx: 'automatic', legalComments: 'linked',
  define: { 'process.env.NODE_ENV': '"production"' },
});
appendFileSync(resolve(output, 'glass.js.LEGAL.txt'),
  '\nPapa Parse\n' + readFileSync(resolve(dirname(require.resolve('papaparse')), 'LICENSE'), 'utf8').replaceAll('\r\n','\n'));
const cli = resolve(dirname(require.resolve('@tailwindcss/cli/package.json')), 'dist/index.mjs');
const css = spawnSync(process.execPath, [cli, '-i', 'src/glass.css', '-o', resolve(output, 'glass.css'), '--minify'], { stdio: 'inherit' });
if (css.status !== 0) process.exit(css.status || 1);
copyFileSync('vendor/liquid-glass/LICENSE', resolve(output, 'LICENSE.txt'));
const typeface = resolve('node_modules/@fontsource-variable/dm-sans');
copyFileSync(resolve(typeface, 'files/dm-sans-latin-wght-normal.woff2'), resolve(output, 'dm-sans.woff2'));
copyFileSync(resolve(typeface, 'LICENSE'), resolve(output, 'dm-sans-LICENSE.txt'));
