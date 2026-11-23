import { defineConfig } from 'vite';

export default defineConfig({
    publicDir: false,
    base: '/build/',
    build: {
        outDir: 'static/build',
        emptyOutDir: true,
        manifest: true,
        rollupOptions: { input: 'frontend/app.jsx', output: { entryFileNames: 'amanlink.js', assetFileNames: '[name][extname]' } },
    },
});
