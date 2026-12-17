import { api } from "./client";

export const getHome = () => api.get("/home/").then((r) => r.data);
