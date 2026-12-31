import { apiFetch } from '#lib/types/api.js';
import { AuthError, BackendAPIError, NetworkError, RateLimitError } from '#lib/types/errors.js';
import type { User } from '#lib/types/user.js';
import { error } from '@sveltejs/kit';

class UserState {
	#current = $state<User | null>(null);

	get current(): User | null {
		return this.#current;
	}

	set current(user: User | null) {
		this.#current = user;
	}

	async refresh(customFetch: typeof fetch = fetch): Promise<void> {
		try {
			const response = await apiFetch(customFetch, '/api/auth/me', { method: 'GET' });
			const user = (await response.json()) as User;
			this.#current = user;
		} catch (err) {
			if (err instanceof AuthError) {
				this.#current = null;
				return;
			}
			if (err instanceof RateLimitError) {
				error(429, 'You are being rate limited. Please try again later.');
			}
			if (err instanceof BackendAPIError) {
				error(500, 'A server error occurred. Please try again later.');
			}
			if (err instanceof NetworkError) {
				error(503, 'A network error occurred. Please check your connection and try again.');
			}
			error(500, 'An unexpected error occurred. Please try again later.');
		}
	}
}

export const userState = new UserState();
