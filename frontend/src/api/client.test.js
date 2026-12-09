import { AxiosError } from "axios";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { api, setAuthHandlers, setProfileId, setTokens } from "./client";

function httpError(config, status) {
  return new AxiosError("fail", "ERR_BAD_REQUEST", config, null, {
    status,
    data: { detail: "x" },
    headers: {},
    statusText: "",
    config,
  });
}

let refreshCalls;
let refreshShouldFail;
let seen;

beforeEach(() => {
  refreshCalls = 0;
  refreshShouldFail = false;
  seen = [];
  setTokens({ access: "old", refresh: "r1" });
  setProfileId(null);
  setAuthHandlers({});
  api.defaults.adapter = async (config) => {
    seen.push(config);
    const auth = config.headers.Authorization;
    if (config.url === "/account/token/refresh/") {
      refreshCalls += 1;
      await new Promise((r) => setTimeout(r, 20));
      if (refreshShouldFail) throw httpError(config, 401);
      return { status: 200, data: { access: "new", refresh: "r2" }, headers: {}, config };
    }
    if (config.url === "/offline/") throw new AxiosError("Network Error", "ERR_NETWORK", config);
    if (auth !== "Bearer new") throw httpError(config, 401);
    return { status: 200, data: { ok: config.url }, headers: {}, config };
  };
});

describe("api client", () => {
  it("sends Authorization and X-Profile-ID headers", async () => {
    setTokens({ access: "new", refresh: "r2" });
    setProfileId(7);
    await api.get("/home/");
    expect(seen[0].headers.Authorization).toBe("Bearer new");
    expect(seen[0].headers["X-Profile-ID"]).toBe("7");
  });

  it("runs ONE refresh for concurrent 401s, then retries every request once", async () => {
    const onTokens = vi.fn();
    setAuthHandlers({ onTokens });
    const results = await Promise.all([api.get("/a/"), api.get("/b/"), api.get("/c/")]);
    expect(refreshCalls).toBe(1);
    expect(results.map((r) => r.data.ok)).toEqual(["/a/", "/b/", "/c/"]);
    expect(onTokens).toHaveBeenCalledWith({ access: "new", refresh: "r2" });
  });

  it("clears tokens and notifies when the refresh fails", async () => {
    refreshShouldFail = true;
    const onAuthFailure = vi.fn();
    setAuthHandlers({ onAuthFailure });
    await expect(Promise.all([api.get("/a/"), api.get("/b/")])).rejects.toMatchObject({
      response: { status: 401 },
    });
    expect(refreshCalls).toBe(1);
    expect(onAuthFailure).toHaveBeenCalledTimes(1);
    await expect(api.get("/c/")).rejects.toBeDefined();
    // tokens were cleared: no Authorization header any more
    expect(seen.at(-1).headers.Authorization).toBeUndefined();
  });

  it("does not crash on network errors (no response) and does not refresh", async () => {
    await expect(api.get("/offline/")).rejects.toMatchObject({ code: "ERR_NETWORK" });
    expect(refreshCalls).toBe(0);
  });

  it("does not try to refresh a failed login", async () => {
    await expect(api.post("/account/token/", {})).rejects.toMatchObject({
      response: { status: 401 },
    });
    expect(refreshCalls).toBe(0);
  });
});
