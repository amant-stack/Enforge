import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { viteSingleFile } from 'vite-plugin-singlefile'
// singlefile: the build is ONE html file (data and fonts included) that also works when double-clicked
export default defineConfig({ plugins: [react(), viteSingleFile()], base: './', build: { assetsInlineLimit: 100000000 } })
