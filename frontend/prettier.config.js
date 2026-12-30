/** @type {import("prettier").Config} */
const config = {
	arrowParens: 'always',
	bracketSameLine: false,
	bracketSpacing: true,
	htmlWhitespaceSensitivity: 'css',
	objectWrap: 'collapse',
	printWidth: 100,
	semi: true,
	singleQuote: true,
	trailingComma: 'none',
	useTabs: true,
	plugins: ['prettier-plugin-svelte', 'prettier-plugin-tailwindcss'],
	overrides: [
		{ files: '*.svelte', options: { parser: 'svelte' } },
		{ files: '**/*.html', options: { printWidth: 150 } }
	],
	tailwindStylesheet: './src/routes/layout.css'
};

export default config;
