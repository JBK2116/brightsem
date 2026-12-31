/**
 * Custom error class for Fetch API errors.
 *
 * Think of HTTP 400, 404, 500, etc.
 */
export abstract class BaseAPIError extends Error {
	readonly message: string;
	readonly code: number;

	constructor(message: string, code: number) {
		super(message);
		this.message = message;
		this.code = code;
	}
}

/**
 * Custom error class for authentication-related errors.
 *
 * Think of HTTP 401, 403, etc.
 */
export class AuthError extends BaseAPIError {
	override readonly name: string = 'AuthError';
	readonly details: string | null = null;
	constructor(message: string, code: number, details: string | null) {
		super(message, code);
		this.details = details;
	}
}

/** Custom error class for Backend API-related errors.
 *
 * Think of HTTP 500, 502, etc.
 */
export class BackendAPIError extends BaseAPIError {
	override readonly name: string = 'BackendAPIError';
	constructor(message: string, code: number) {
		super(message, code);
	}
}

/**
 * Custom error class for request validation errors.
 *
 * Think of HTTP 422.
 */
export class ValidationError extends BaseAPIError {
	override readonly name: string = 'ValidationError';
	readonly errors: Record<string, string[]>;

	constructor(message: string, code: number, errors: Record<string, string[]>) {
		super(message, code);
		this.errors = errors;
	}
}

/**
 * Custom error class for rate limit errors.
 *
 * Think of HTTP 429.
 */
export class RateLimitError extends BaseAPIError {
	override readonly name: string = 'RateLimitError';
	constructor(message: string, code: number) {
		super(message, code);
	}
}

/**
 * Custom error class for network-related errors.
 *
 * Think of network connectivity issues, DNS resolution failures, etc.
 */
export class NetworkError extends Error {
	override readonly name: string = 'NetworkError';
	override readonly cause: unknown;
	constructor(message: string, cause: unknown) {
		super(message);
		this.message = message;
		this.cause = cause;
	}
}
