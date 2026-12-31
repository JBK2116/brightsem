// src/routes/+layout.ts
import { userState } from '../state/user.svelte';
import type { LayoutLoad } from './$types';

export const ssr = false;

export const load: LayoutLoad = async ({ fetch }) => {
	await userState.refresh(fetch);
};
