// Session storage for the JWT. Only the token and a cached copy of the user's public profile
// are kept in the browser; all club data always comes from the API (PostgreSQL).

const TOKEN_KEY = "clubhub.token";
const USER_KEY = "clubhub.user";
const EXPIRES_KEY = "clubhub.expires";

export function saveSession({ access_token, expires_in, user }) {
  localStorage.setItem(TOKEN_KEY, access_token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  localStorage.setItem(EXPIRES_KEY, String(Date.now() + expires_in * 1000));
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  localStorage.removeItem(EXPIRES_KEY);
}

export function getToken() {
  const token = localStorage.getItem(TOKEN_KEY);
  const expires = Number(localStorage.getItem(EXPIRES_KEY) || 0);
  if (!token) return null;
  if (expires && Date.now() > expires) {
    clearSession();
    return null;
  }
  return token;
}

export function getUser() {
  if (!getToken()) return null;
  try {
    return JSON.parse(localStorage.getItem(USER_KEY));
  } catch {
    return null;
  }
}

export function updateCachedUser(user) {
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export const isLoggedIn = () => getToken() !== null;

/** Build a login URL that returns the user to the current page afterwards. */
export function loginUrl(next = location.pathname + location.search) {
  return `/login.html?next=${encodeURIComponent(next)}`;
}

/** Only allow redirects to our own pages (prevents open-redirects via ?next=). */
export function safeNext(value, fallback = "/") {
  if (typeof value === "string" && /^\/[a-z-]*(\.html)?(\?[\w=&%.-]*)?$/i.test(value)) {
    return value;
  }
  return fallback;
}
