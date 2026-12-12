import { defineConfig } from 'astro/config';
import tailwindcss from '@tailwindcss/vite';

const site = process.env.ASTRO_SITE || undefined;
const base = process.env.ASTRO_BASE || '/';

export default defineConfig({
  output: 'static',
  ...(site ? { site } : {}),
  base,
  vite: {
    plugins: [tailwindcss()],
  },
});
