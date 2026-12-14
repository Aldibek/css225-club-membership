// Thin wrapper around fetch(): JSON in/out, bearer token, status checks and friendly errors.
import { clearSession, getToken, loginUrl } from "./auth.js";
import { flash } from "./ui.js";

export class ApiError extends Error {
  constructor(status, message, fieldErrors = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.fieldErrors = fieldErrors; // [{field, message}] for 422 responses
  }
}

const FALLBACK_MESSAGES = {
  400: "This action is not allowed.",
  401: "Please log in to continue.",
  403: "You do not have permission to do this.",
  404: "We could not find what you were looking for.",
  409: "This conflicts with the current state. Refresh and try again.",
  422: "Please check the highlighted fields.",
  500: "Something went wrong on the server. Please try again.",
};

export async function api(path, { method = "GET", body, auth = true, signal } = {}) {
  const headers = { Accept: "application/json" };
  const token = auth ? getToken() : null;
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError(0, "Cannot reach the server. Check your connection and try again.");
  }

  if (response.status === 204) return null;

  let data = null;
  if ((response.headers.get("content-type") || "").includes("application/json")) {
    data = await response.json().catch(() => null);
  }

  if (!response.ok) {
    if (response.status === 401 && token) {
      // The stored token is no longer valid: drop it and send the user to the login page.
      clearSession();
      flash("Your session has expired. Please log in again.", "info");
      location.assign(loginUrl());
    }
    const message =
      data && typeof data.detail === "string"
        ? data.detail
        : FALLBACK_MESSAGES[response.status] || `Request failed (${response.status}).`;
    throw new ApiError(response.status, message, data?.errors || []);
  }
  return data;
}

let categoriesPromise;
/** Club categories from the backend, fetched once per page. */
export function getCategories() {
  categoriesPromise ??= api("/clubs/categories", { auth: false });
  return categoriesPromise;
}
