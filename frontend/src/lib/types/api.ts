import { userState } from '../../state/user.svelte';
import {
	AuthError,
	BackendAPIError,
	NetworkError,
	RateLimitError,
	ValidationError
} from './errors';

/**
 * Refreshes the current authentication tokens by sending a `POST /api/auth/refresh` request with credentials included.
 *
 * @param customFetch The fetch implementation to use, defaulting to the global `fetch`.
 * @returns `true` if the server responded with a successful status, `false` if it responded with a non-5xx error status.
 * @throws {NetworkError} If the request fails.
 * @throws {BackendAPIError} If the server responds with a 5xx error status.
 */
export async function refreshTokens(customFetch: typeof fetch = fetch): Promise<boolean> {
	try {
		const url = `/api/auth/refresh`;
		const headers = { 'Content-Type': 'application/json' };
		const response = await customFetch(url, {
			method: 'POST',
			headers: headers,
			credentials: 'include'
		});
		if (response.status >= 500) {
			throw new BackendAPIError(
				'A server error occurred while refreshing tokens. Please try again later.',
				response.status
			);
		}
		return response.ok;
	} catch (err) {
		if (err instanceof BackendAPIError) {
			throw err;
		}
		throw new NetworkError(
			'A network error occurred while refreshing tokens. Please check your connection and try again.',
			err
		);
	}
}

/**
 * Sends an API request with credentials included and maps common failure statuses to typed errors.
 *
 * On a 401 response, optionally refreshes the authentication tokens and retries the request once.
 *
 * If token refresh is unsuccessful, the user state is cleared and an `AuthError` is thrown. Network and 5xx errors during refresh leave the user state untouched.
 *
 * @param customFetch The fetch implementation to use, defaulting to the global `fetch`.
 * @param url The request URL.
 * @param options The request options, `credentials` is always overridden to `'include'`.
 * @param refreshTokensOnAuthError Whether to refresh tokens and retry once on a 401 response, defaulting to `true`.
 * @returns The response for successful and unhandled statuses.
 * @throws {RateLimitError} If the server responds with 429.
 * @throws {ValidationError} If the server responds with 422, with the parsed response body as error details.
 * @throws {BackendAPIError} If the server responds with a 5xx status.
 * @throws {AuthError} If the server responds with 401 and token refresh is disabled or unsuccessful, or if the retry also returns 401.
 * @throws {NetworkError} If the request or token refresh fails due to a network error.
 */
export async function apiFetch(
	customFetch: typeof fetch = fetch,
	url: string,
	options: RequestInit,
	refreshTokensOnAuthError: boolean = true
): Promise<Response> {
	let response: Response;
	try {
		response = await customFetch(url, { ...options, credentials: 'include' });
	} catch (err) {
		throw new NetworkError(
			'A network error occurred while making the API request. Please check your connection and try again.',
			err
		);
	}

	if (!response.ok) {
		if (response.status === 429) {
			throw new RateLimitError(
				'You are being rate limited. Please try again later',
				response.status
			);
		}
		if (response.status === 422) {
			const errors = (await response.json()) as Record<string, string[]>;
			throw new ValidationError('Validation error occurred', response.status, errors);
		}

		if (response.status >= 500) {
			throw new BackendAPIError(
				'A server error occurred. Please try again later.',
				response.status
			);
		}
		if (response.status === 401) {
			if (refreshTokensOnAuthError) {
				if (!(await refreshTokens(customFetch))) {
					userState.current = null;
					throw new AuthError(
						'Authentication failed and token refresh was unsuccessful.',
						response.status,
						null
					);
				}
				return apiFetch(customFetch, url, options, false);
			}
			throw new AuthError('Authentication failed. Please log in again.', response.status, null);
		}
	}
	return response;
}
