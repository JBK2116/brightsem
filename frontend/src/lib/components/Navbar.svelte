<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import CircleUser from '@lucide/svelte/icons/circle-user';
	import LogOut from '@lucide/svelte/icons/log-out';
	import Menu from '@lucide/svelte/icons/menu';
	import X from '@lucide/svelte/icons/x';
	import { apiFetch } from '#lib/types/api.js';
	import { userState } from '../../state/user.svelte';

	let navEl: HTMLElement | undefined = $state();
	let accountOpen = $state(false);
	let mobileOpen = $state(false);

	const loggedIn = $derived(userState.current !== null);

	const glassPanel =
		'rounded-[18px] border border-glass-border bg-glass shadow-glass backdrop-blur-[16px] backdrop-saturate-150';
	const linkBase =
		'rounded-md px-2 py-1 text-sm transition-colors duration-150 hover:bg-surface-raised hover:text-text motion-reduce:transition-none';

	function isCurrent(href: string): boolean {
		return page.url.pathname === href;
	}

	function closeMenus(): void {
		accountOpen = false;
		mobileOpen = false;
	}

	async function logOut(): Promise<void> {
		try {
			await apiFetch(fetch, '/api/auth/logout', { method: 'POST' });
		} catch {
			// The local session is discarded either way.
		}
		userState.current = null;
		closeMenus();
		await goto(resolve('/'));
	}

	$effect(() => {
		if (!accountOpen && !mobileOpen) return;

		const onPointerDown = (event: PointerEvent) => {
			if (navEl && !navEl.contains(event.target as Node)) closeMenus();
		};

		document.addEventListener('pointerdown', onPointerDown);
		return () => document.removeEventListener('pointerdown', onPointerDown);
	});
</script>

<svelte:window
	onkeydown={(event: KeyboardEvent) => {
		if (event.key === 'Escape') closeMenus();
	}}
/>

<nav
	bind:this={navEl}
	aria-label="Main"
	class="fixed inset-x-0 top-4 z-50 mx-auto w-fit max-w-[720px] px-3 py-2 {glassPanel}"
>
	<div class="flex items-center gap-3">
		<a
			href={resolve('/')}
			class="rounded-md px-2 py-1 font-display text-base font-semibold text-text transition-colors duration-150 hover:bg-surface-raised motion-reduce:transition-none"
		>
			Bright<span class="text-link">Sem</span>
		</a>

		<a href={resolve('#features')} class="hidden {linkBase} text-text-secondary sm:inline-block">
			Features
		</a>

		<div class="ml-auto flex items-center gap-3">
			{#if loggedIn}
				<a
					href={resolve('/dashboard')}
					aria-current={isCurrent(resolve('/dashboard')) ? 'page' : undefined}
					class="hidden {linkBase} {isCurrent(resolve('/dashboard'))
						? 'bg-surface-raised text-text'
						: 'text-text-secondary'} sm:inline-block"
				>
					Dashboard
				</a>

				<div class="relative hidden sm:block">
					<button
						type="button"
						aria-haspopup="menu"
						aria-expanded={accountOpen}
						aria-label="Account menu"
						onclick={() => (accountOpen = !accountOpen)}
						class="rounded-md p-1.5 text-text-secondary transition-colors duration-150 hover:bg-surface-raised hover:text-text motion-reduce:transition-none"
					>
						<CircleUser class="size-4" strokeWidth={1.75} aria-hidden="true" />
					</button>

					{#if accountOpen}
						<div role="menu" class="absolute right-0 mt-2 w-40 p-2 {glassPanel}">
							<button
								type="button"
								role="menuitem"
								onclick={logOut}
								class="flex w-full items-center gap-2 rounded-md px-2 py-2 text-sm text-text transition-colors duration-150 hover:bg-surface-raised motion-reduce:transition-none"
							>
								<LogOut class="size-4" strokeWidth={1.75} aria-hidden="true" />
								Log out
							</button>
						</div>
					{/if}
				</div>
			{:else}
				<a
					href={resolve('/login')}
					class="hidden {linkBase} text-text-secondary hover:underline sm:inline-block"
				>
					Log in
				</a>
				<a
					href={resolve('/signup')}
					class="hidden rounded-md bg-action px-3 py-1.5 text-sm font-medium text-on-action transition-colors duration-150 hover:bg-action-hover active:bg-action-active motion-reduce:transition-none sm:inline-block"
				>
					Get started
				</a>
			{/if}

			<button
				type="button"
				aria-expanded={mobileOpen}
				aria-controls="mobile-menu"
				aria-label="Menu"
				onclick={() => (mobileOpen = !mobileOpen)}
				class="rounded-md p-1.5 text-text-secondary transition-colors duration-150 hover:bg-surface-raised hover:text-text motion-reduce:transition-none sm:hidden"
			>
				{#if mobileOpen}
					<X class="size-4" strokeWidth={1.75} aria-hidden="true" />
				{:else}
					<Menu class="size-4" strokeWidth={1.75} aria-hidden="true" />
				{/if}
			</button>
		</div>
	</div>

	{#if mobileOpen}
		<div
			id="mobile-menu"
			class="mt-2 flex flex-col gap-1 border-t border-glass-border pt-2 sm:hidden"
		>
			<a href={resolve('#features')} onclick={closeMenus} class={linkBase}>Features</a>
			{#if loggedIn}
				<a
					href={resolve('/dashboard')}
					onclick={closeMenus}
					aria-current={isCurrent(resolve('/dashboard')) ? 'page' : undefined}
					class="{linkBase} {isCurrent(resolve('/dashboard'))
						? 'bg-surface-raised text-text'
						: 'text-text-secondary'}"
				>
					Dashboard
				</a>
				<button
					type="button"
					onclick={logOut}
					class="flex items-center gap-2 rounded-md px-2 py-1 text-sm text-text-secondary transition-colors duration-150 hover:bg-surface-raised hover:text-text motion-reduce:transition-none"
				>
					<LogOut class="size-4" strokeWidth={1.75} aria-hidden="true" />
					Log out
				</button>
			{:else}
				<a href={resolve('/login')} onclick={closeMenus} class={linkBase}>Log in</a>
				<a
					href={resolve('/signup')}
					onclick={closeMenus}
					class="rounded-md bg-action px-3 py-1.5 text-center text-sm font-medium text-on-action transition-colors duration-150 hover:bg-action-hover active:bg-action-active motion-reduce:transition-none"
				>
					Get started
				</a>
			{/if}
		</div>
	{/if}
</nav>

<style>
	nav :focus-visible {
		outline-color: var(--color-focus);
	}
</style>
