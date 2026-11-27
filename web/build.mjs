import { createHash } from 'node:crypto';
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));
const out = resolve(root, 'dist');
const assets = resolve(out, 'assets');
await rm(out, { recursive: true, force: true });
await mkdir(assets, { recursive: true });

async function emit(source, extension) {
  const content = await readFile(resolve(root, source));
  const hash = createHash('sha256').update(content).digest('hex').slice(0, 12);
  const name = `${source.replaceAll('/', '-').replace(/\.[^.]+$/, '')}-${hash}.${extension}`;
  await writeFile(resolve(assets, name), content);
  return `/ui/assets/${name}`;
}

// The full Level 2 workspace is maintained in app.js/styles.css. This build
// creates immutable, fingerprinted production assets without requiring an
// internet connection or downloading frontend packages on first launch.
const js = await emit('app.js', 'js');
const css = await emit('styles.css', 'css');
const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#0b1220">
  <meta name="description" content="AI Film Studio Level 2 Professional — integrated AI film production workspace.">
  <title>AI Film Studio | Level 2 Professional</title>
  <link rel="stylesheet" href="${css}">
  <link rel="icon" href="data:,">
</head>
<body>
  <div id="root"></div>
  <script defer src="${js}"></script>
</body>
</html>
`;
await writeFile(resolve(out, 'index.html'), html);
console.log(`Production frontend built: ${out}`);
console.log(`JavaScript: ${js}`);
console.log(`Stylesheet: ${css}`);
