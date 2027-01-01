import { resolve } from '$app/paths';
import { redirect } from '@sveltejs/kit';
import { userState } from '../state/user.svelte';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ parent }) => {
	await parent();

	if (userState.current) {
		redirect(307, resolve('/dashboard'));
	}
};
