<script lang="ts">
	import { resolve } from '$app/paths';
	import Calculator from '@lucide/svelte/icons/calculator';
	import CalendarClock from '@lucide/svelte/icons/calendar-clock';
	import Sparkles from '@lucide/svelte/icons/sparkles';
	import Tags from '@lucide/svelte/icons/tags';
	import Navbar from '#lib/components/Navbar.svelte';

	const year = new Date().getFullYear();
</script>

<svelte:head>
	<title>BrightSem</title>
	<meta
		name="description"
		content="BrightSem keeps your deadlines, grades, and what you need on the remaining work in one place, next to Brightspace."
	/>
</svelte:head>

<Navbar />

<main class="mx-auto max-w-5xl px-6 pt-24 pb-16">
	<section class="max-w-2xl">
		<h1 class="text-4xl font-semibold text-balance text-text sm:text-5xl">
			Your semester,<br />next to Brightspace
		</h1>
		<p class="mt-4 text-lg text-text-secondary">
			Deadlines, grades, and what you need on the final, in one place.
		</p>
	</section>

	<section id="features" class="mt-16 scroll-mt-20" aria-labelledby="features-heading">
		<h2 id="features-heading" class="text-2xl font-semibold text-text">What it does</h2>
		<ul class="mt-6 grid gap-4 lg:grid-cols-3">
			<li class="rounded-md border border-border bg-surface p-6 lg:col-span-3">
				<div class="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
					<div class="lg:max-w-md">
						<div class="flex items-center gap-2">
							<Calculator class="size-4 text-link" strokeWidth={1.75} aria-hidden="true" />
							<h3 class="text-lg font-semibold text-text">Know what you need on the final</h3>
						</div>
						<p class="mt-2 text-sm text-text-secondary">
							Your current standing, the weight still to be earned, and the average you need on the
							remaining work to hit your target.
						</p>
					</div>
					<div class="min-w-[260px] rounded-md border border-border bg-surface-raised p-4">
						<p class="text-xs text-text-muted">Example: 60% of the course graded</p>
						<dl class="mt-3 grid grid-cols-2 gap-x-8 gap-y-4">
							<div>
								<dt class="text-xs whitespace-nowrap text-text-muted">Standing</dt>
								<dd class="mt-1 text-lg font-semibold text-text tabular-nums">78%</dd>
							</div>
							<div>
								<dt class="text-xs whitespace-nowrap text-text-muted">Remaining</dt>
								<dd class="mt-1 text-lg font-semibold text-text tabular-nums">40%</dd>
							</div>
							<div>
								<dt class="text-xs whitespace-nowrap text-text-muted">Target</dt>
								<dd class="mt-1 text-lg font-semibold text-text tabular-nums">80%</dd>
							</div>
							<div>
								<dt class="text-xs whitespace-nowrap text-text-muted">Needed</dt>
								<dd class="mt-1 text-lg font-semibold text-link tabular-nums">83%</dd>
							</div>
						</dl>
					</div>
				</div>
			</li>

			<li class="rounded-md border border-border bg-surface p-6">
				<div class="flex items-center gap-2">
					<CalendarClock class="size-4 text-link" strokeWidth={1.75} aria-hidden="true" />
					<h3 class="text-lg font-semibold text-text">Know what is due today</h3>
				</div>
				<p class="mt-2 text-sm text-text-secondary">
					Today's work, what is overdue, and the next two weeks across every course, with email
					reminders tied to specific items.
				</p>
			</li>

			<li class="rounded-md border border-border bg-surface p-6">
				<div class="flex items-center gap-2">
					<Tags class="size-4 text-link" strokeWidth={1.75} aria-hidden="true" />
					<h3 class="text-lg font-semibold text-text">Every detail on every item</h3>
				</div>
				<p class="mt-2 text-sm text-text-secondary">
					Type, due date, Brightspace link, score, status, and grading component, attached to each
					quiz, assignment, tutorial, midterm, and final.
				</p>
			</li>

			<li class="rounded-md border border-border bg-surface p-6">
				<div class="flex items-center gap-2">
					<Sparkles class="size-4 text-link" strokeWidth={1.75} aria-hidden="true" />
					<h3 class="text-lg font-semibold text-text">Ask AI about your semester</h3>
				</div>
				<p class="mt-2 text-sm text-text-secondary">
					MCP clients read your courses, items, and grades, so an assistant answers with your real
					numbers instead of guesses.
				</p>
			</li>
		</ul>
	</section>

	<section class="mt-20 rounded-md border border-border bg-surface px-6 py-6">
		<div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
			<div>
				<h2 class="text-xl font-semibold text-text">Set up a semester in a day</h2>
				<p class="mt-1 text-sm text-text-secondary">
					Add your courses from the syllabi, enter the items, and the grade math runs from there.
				</p>
			</div>
			<a
				href={resolve('/signup')}
				class="shrink-0 self-start rounded-md bg-action px-4 py-2 text-sm font-medium text-on-action transition-colors duration-150 hover:bg-action-hover active:bg-action-active motion-reduce:transition-none sm:self-center"
			>
				Get started
			</a>
		</div>
	</section>
</main>

<footer class="mt-16">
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
