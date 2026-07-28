const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const TOKEN_KEY = "ledgr_token";
const USER_KEY = "ledgr_user";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getCurrentUser() {
  const raw = localStorage.getItem(USER_KEY);
  return raw ? JSON.parse(raw) : null;
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  cache.clear();
}

function decodeJwtSubject(token) {
  const payload = token.split(".")[1];
  const json = atob(payload.replace(/-/g, "+").replace(/_/g, "/"));
  return JSON.parse(json).sub;
}

function storeSession(tokenResponse, email) {
  localStorage.setItem(TOKEN_KEY, tokenResponse.access_token);
  localStorage.setItem(
    USER_KEY,
    JSON.stringify({ id: decodeJwtSubject(tokenResponse.access_token), email })
  );
}

async function request(path, options = {}) {
  const token = getToken();
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });

  if (!res.ok) {
    let detail = `Request failed with status ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // response body wasn't JSON; keep the generic message
    }
    throw new Error(detail);
  }

  if (res.status === 204) return null;
  return res.json();
}

// Optimization (client-side #2): a short-lived in-memory cache for GET
// responses, so repeat navigations within CACHE_TTL_MS (e.g. clicking back
// into a group you just viewed) skip the network call entirely instead of
// re-fetching from the API every time.
const CACHE_TTL_MS = 15000;
const cache = new Map();

function cacheGet(key) {
  const entry = cache.get(key);
  if (!entry) return undefined;
  if (Date.now() > entry.expiresAt) {
    cache.delete(key);
    return undefined;
  }
  return entry.data;
}

function cacheSet(key, data) {
  cache.set(key, { expiresAt: Date.now() + CACHE_TTL_MS, data });
}

function cacheInvalidate(prefix) {
  for (const key of cache.keys()) {
    if (key.startsWith(prefix)) cache.delete(key);
  }
}

async function cachedRequest(key, path) {
  const cached = cacheGet(key);
  if (cached !== undefined) return cached;
  const data = await request(path);
  cacheSet(key, data);
  return data;
}

export const api = {
  async register({ fullName, email, password }) {
    return request("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ full_name: fullName, email, password }),
    });
  },

  async login({ email, password }) {
    const tokenResponse = await request("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    storeSession(tokenResponse, email);
    cache.clear();
    return tokenResponse;
  },

  listGroups() {
    return cachedRequest("groups", "/api/v1/groups");
  },

  async createGroup({ name, memberEmails }) {
    const group = await request("/api/v1/groups", {
      method: "POST",
      body: JSON.stringify({ name, member_emails: memberEmails }),
    });
    cacheInvalidate("groups");
    return group;
  },

  getGroup(groupId) {
    return cachedRequest(`group:${groupId}`, `/api/v1/groups/${groupId}`);
  },

  listExpenses(groupId) {
    return cachedRequest(`expenses:${groupId}`, `/api/v1/groups/${groupId}/expenses`);
  },

  async createExpense(groupId, payload) {
    const expense = await request(`/api/v1/groups/${groupId}/expenses`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    cacheInvalidate(`expenses:${groupId}`);
    return expense;
  },
};
