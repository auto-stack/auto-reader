// Development preparation only. Accept a generated app and its installed Vite.
// The executable UI checks never invoke a compiler or package manager.
import { resolve, relative, isAbsolute } from 'node:path'
import { pathToFileURL } from 'node:url'
import { createHash } from 'node:crypto'
import { gzipSync, gunzipSync } from 'node:zlib'
import { readdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs'

const [project, output, modules] = process.argv.slice(2)
if (!project || !output || !modules) throw Error('usage: node tests/product/prepare_reader_ui.mjs <generated-vue> <new-output> <node_modules>')
const root = resolve(project), outDir = resolve(output)
if (existsSync(outDir) || !relative(root, outDir).startsWith('..') && !isAbsolute(relative(root, outDir)))
  throw Error('Use a new and separate output directory')
const pages = readdirSync(resolve(root, 'src/pages'))
for (const route of ['bookshelf', 'book_detail', 'reading_page', 'settings']) {
  if (!pages.includes(route + '.vue')) throw Error('diagnostic or missing route: ' + route)
}
const { build } = await import(pathToFileURL(resolve(modules, 'vite/dist/node/index.js')).href)
process.chdir(root)
const started = performance.now()
await build({
  root, mode: 'development', base: './', cacheDir: outDir + '-cache',
  build: { minify: false, outDir, emptyOutDir: false, sourcemap: false, reportCompressedSize: false },
})
const hashes = {}
function collect(folder) {
  for (const entry of readdirSync(folder, { withFileTypes: true })) {
    const path = resolve(folder, entry.name)
    if (entry.isDirectory()) collect(path)
    else if (entry.isFile()) hashes[relative(outDir,path).replaceAll('\\','/')] =
      createHash('sha256').update(readFileSync(path)).digest('hex')
  }
}
collect(outDir)
// Preserve dev output byte-for-byte. A compressed representation avoids
// transferring the large unminified modules for every cold window.
for (const key of Object.keys(hashes)) {
  if (!/\.(js|css)$/.test(key)) continue
  const source = readFileSync(resolve(outDir, key))
  if (source.length < 32768) continue
  const packed = gzipSync(source, {level: 3})
  if (!source.equals(gunzipSync(packed))) throw Error('gzip mismatch: ' + key)
  writeFileSync(resolve(outDir, key + '.gz'), packed, {flag: 'wx'})
  hashes[key + '.gz'] = createHash('sha256').update(packed).digest('hex')
}
writeFileSync(outDir + '.json', JSON.stringify(hashes, null, 2))
console.log('development UI preparation (s)', (performance.now() - started) / 1000)
