<script lang="ts">
	import { resolve } from '$app/paths';
	import type { LucideIcon } from '@lucide/svelte';
	import SearchX from '@lucide/svelte/icons/search-x';
	import ShieldBan from '@lucide/svelte/icons/shield-ban';
	import Timer from '@lucide/svelte/icons/timer';
	import TriangleAlert from '@lucide/svelte/icons/triangle-alert';
	import Navbar from '#lib/components/Navbar.svelte';
	import type { ErrorProps } from './$types';

	let { error }: ErrorProps = $props();

	type ErrorContent = {
		title: string;
		description: string;
		icon: LucideIcon;
		iconClass: string;
		retry: boolean;
	};

	const year = new Date().getFullYear();

	const primaryAction =
		'rounded-md bg-action px-4 py-2 text-sm font-medium text-on-action transition-colors duration-150 hover:bg-action-hover active:bg-action-active motion-reduce:transition-none';
	const secondaryAction =
		'rounded-md border border-border-input px-4 py-2 text-sm font-medium text-text transition-colors duration-150 hover:bg-surface-raised active:bg-surface-raised motion-reduce:transition-none';

	function contentFor(status: number): ErrorContent {
		if (status === 404) {
			return {
				title: 'Page not found',
				description: "The page you're looking for doesn't exist or has moved.",
				icon: SearchX,
				iconClass: 'text-text-secondary',
				retry: false
			};
		}

		if (status === 403) {
			return {
				title: 'Access denied',
				description: "You don't have permission to view this page.",
				icon: ShieldBan,
				iconClass: 'text-text-secondary',
				retry: false
			};
		}

		if (status === 429) {
			return {
				title: 'Too many requests',
				description: "You're going too fast. Wait a moment and try again.",
				icon: Timer,
				iconClass: 'text-text-secondary',
				retry: true
			};
		}

		return {
			title: 'Something went wrong',
			description: 'We hit an unexpected error on our side. Please try again.',
			icon: TriangleAlert,
			iconClass: 'text-danger',
			retry: true
		};
	}

	const content = $derived(contentFor(error.status));
	const Icon = $derived(content.icon);
</script>

<svelte:head>
	<title>{content.title} · BrightSem</title>
</svelte:head>

<div class="flex min-h-screen flex-col">
	<Navbar />

	<main class="mx-auto flex w-full max-w-5xl flex-1 items-center justify-center px-6 pt-32 pb-16">
		<section
			class="w-full max-w-lg rounded-md border border-border bg-surface p-8"
			aria-labelledby="error-heading"
		>
			<div class="flex items-center justify-between gap-4">
				<div class="flex size-10 items-center justify-center rounded-md bg-surface-raised">
					<Icon class="size-5 {content.iconClass}" strokeWidth={1.75} aria-hidden="true" />
				</div>
				<p class="font-mono text-xs text-text-muted tabular-nums">Error {error.status}</p>
			</div>

			<h1 id="error-heading" class="mt-5 text-2xl font-semibold text-text sm:text-3xl">
				{content.title}
			</h1>
			<p class="mt-2 text-sm text-text-secondary">{content.description}</p>

			<div class="mt-6 flex flex-wrap gap-3">
				{#if content.retry}
					<button type="button" onclick={() => window.location.reload()} class={primaryAction}>
						Try again
					</button>
					<a href={resolve('/')} class={secondaryAction}>Go home</a>
				{:else}
					<a href={resolve('/')} class={primaryAction}>Go home</a>
				{/if}
			</div>
		</section>
	</main>

	<footer>
		<div class="mx-auto max-w-5xl px-6">
			<div
				class="flex flex-col gap-2 border-t border-border py-5 sm:flex-row sm:items-center sm:justify-between"
			>
				<p class="text-[13px] text-text-muted">© {year} BrightSem</p>
				<ul class="flex flex-wrap gap-5">
					<li>
						<a
							href={resolve('/privacy')}
							class="text-[13px] text-text-muted transition-colors duration-150 hover:text-text motion-reduce:transition-none"
						>
							Privacy
						</a>
					</li>
					<li>
						<a
							href={resolve('/terms')}
							class="text-[13px] text-text-muted transition-colors duration-150 hover:text-text motion-reduce:transition-none"
						>
							Terms
						</a>
					</li>
					<li>
						<a
							href="mailto:support@brightsem.com"
							class="text-[13px] text-text-muted transition-colors duration-150 hover:text-text motion-reduce:transition-none"
						>
							support@brightsem.com
						</a>
					</li>
				</ul>
			</div>
		</div>
	</footer>
</div>
