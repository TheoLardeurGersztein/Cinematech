import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { login as loginRequest } from "../api/account";
import { setAuthHandlers, setTokens } from "../api/client";

const ACCESS_KEY = "access_token";
const REFRESH_KEY = "refresh_token";

const AuthContext = createContext(null);

function readStoredTokens() {
  try {
    return {
      access: localStorage.getItem(ACCESS_KEY),
      refresh: localStorage.getItem(REFRESH_KEY),
    };
  } catch {
    return { access: null, refresh: null };
  }
}

function persist(tokens) {
  try {
    if (tokens.access) localStorage.setItem(ACCESS_KEY, tokens.access);
    else localStorage.removeItem(ACCESS_KEY);
    if (tokens.refresh) localStorage.setItem(REFRESH_KEY, tokens.refresh);
    else localStorage.removeItem(REFRESH_KEY);
  } catch {
    /* storage unavailable: session only lives in memory */
  }
}

export function AuthProvider({ children }) {
  const queryClient = useQueryClient();
  const [tokens, setTokenState] = useState(() => {
    const stored = readStoredTokens();
    setTokens(stored); // synchronous: queries fired by children already have the token
    return stored;
  });

  const clear = useCallback(() => {
    setTokens({});
    persist({});
    setTokenState({ access: null, refresh: null });
    queryClient.clear();
  }, [queryClient]);

  useEffect(() => {
    setAuthHandlers({
      onTokens: (next) => {
        persist(next);
        setTokenState(next);
      },
      onAuthFailure: clear,
    });
    return () => setAuthHandlers({});
  }, [clear]);

  const login = useCallback(async (username, password) => {
    const data = await loginRequest(username, password);
    const next = { access: data.access, refresh: data.refresh };
    setTokens(next);
    persist(next);
    setTokenState(next);
  }, []);

  const value = useMemo(
    () => ({ token: tokens.access, isAuthenticated: Boolean(tokens.access), login, logout: clear }),
    [tokens.access, login, clear],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
