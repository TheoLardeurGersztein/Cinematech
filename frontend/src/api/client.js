import axios from "axios";

// Session state lives here in memory; AuthContext / ProfileContext own persistence.
const session = { access: null, refresh: null, profileId: null };
let handlers = { onTokens: null, onAuthFailure: null };
let refreshPromise = null;

export const api = axios.create({ baseURL: "/api" });

export function setTokens({ access = null, refresh = null } = {}) {
  session.access = access;
  session.refresh = refresh;
}

export function setProfileId(id) {
  session.profileId = id ?? null;
}

export function setAuthHandlers(next) {
  handlers = { onTokens: null, onAuthFailure: null, ...next };
}

const isAuthEndpoint = (url = "") => /account\/token\//.test(url);

api.interceptors.request.use((config) => {
  if (config.skipAuth) return config;
  if (session.access) config.headers.Authorization = `Bearer ${session.access}`;
  if (session.profileId != null) config.headers["X-Profile-ID"] = String(session.profileId);
  return config;
});

function failAuth() {
  setTokens({});
  if (handlers.onAuthFailure) handlers.onAuthFailure();
  else if (typeof window !== "undefined") window.location.assign("/login");
}

/** Single-flight: concurrent callers share ONE refresh request. */
export function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      if (!session.refresh) throw new Error("no refresh token");
      const { data } = await api.post(
        "/account/token/refresh/",
        { refresh: session.refresh },
        { skipAuth: true },
      );
      setTokens({ access: data.access, refresh: data.refresh ?? session.refresh });
      if (handlers.onTokens)
        handlers.onTokens({ access: session.access, refresh: session.refresh });
      return session.access;
    })()
      .catch((err) => {
        failAuth();
        throw err;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const { response, config } = error;
    // Network error (no response), non-401, retried, or auth endpoints: pass through.
    if (!response || response.status !== 401 || !config || config._retried || config.skipAuth) {
      return Promise.reject(error);
    }
    if (isAuthEndpoint(config.url)) return Promise.reject(error);
    config._retried = true;
    const sentWith = config.headers?.Authorization;
    // Another request already refreshed the token since this one was sent: just retry.
    if (!(session.access && sentWith && sentWith !== `Bearer ${session.access}`)) {
      try {
        await refreshAccessToken();
      } catch {
        return Promise.reject(error);
      }
    }
    return api(config);
  },
);

export function errorMessage(error, fallback) {
  const data = error?.response?.data;
  if (data?.detail) return data.detail;
  if (data && typeof data === "object") {
    const first = Object.values(data).flat()[0];
    if (typeof first === "string") return first;
  }
  return fallback;
}
