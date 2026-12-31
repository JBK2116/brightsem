/**
 * Schema for the global User object.
 */
export interface User {
	readonly id: string;
	readonly email: string;
	readonly google_sub: string | null;
	readonly email_verified_at: string | null;
	readonly created_at: string;
	readonly updated_at: string;
}
