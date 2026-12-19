// Explicit development preparation only. No PDF test invokes this file.
// Bundle the existing generated Notes product without changing its checkout.
import { resolve, relative, isAbsolute } from 'node:path'
import { pathToFileURL } from 'node:url'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'

const [input, output] = process.argv.slice(2)
if (!input || !output) throw Error('usage: node tests/pdf_prepare_notes_ui.mjs <notes/gen/front/vue> <isolated-output>')
const root = resolve(input), outDir = resolve(output)
const rel = relative(root, outDir)
if (!isAbsolute(rel) && !rel.startsWith('..')) throw Error('Use a separate scratch directory')
const moduleAt = name => pathToFileURL(resolve(root, 'node_modules', name)).href
const { build } = await import(moduleAt('vite/dist/node/index.js'))
const { default: vue } = await import(moduleAt('@vitejs/plugin-vue/dist/index.mjs'))
process.chdir(root)
const started = performance.now()
await build({
    root, configFile: false, mode: 'development', base: './', plugins: [vue()],
    cacheDir: outDir + '-cache', resolve: { alias: { '@': root + '/src' } },
    build: { outDir, minify: false, emptyOutDir: false, rollupOptions: { output: {
        entryFileNames: 'assets/index.js', chunkFileNames: 'assets/[name].js',
        assetFileNames: 'assets/[name].[ext]',
    } } },
})
console.log('Notes Vue preparation (s)', (performance.now() - started) / 1000)
for (const file of ['index.html', 'assets/index.css', 'assets/index.js']) {
    console.log(file, createHash('sha256').update(readFileSync(resolve(outDir, file))).digest('hex'))
}
