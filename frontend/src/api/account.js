import { api } from "./client";

export const login = (username, password) =>
  api.post("/account/token/", { username, password }, { skipAuth: true }).then((r) => r.data);
export const getMe = () => api.get("/account/me/").then((r) => r.data);
