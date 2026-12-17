import { api } from "./client";

export const searchTmdb = (q, type, page = 1) =>
  api.get("/tmdb/search/", { params: { q, type, page } }).then((r) => r.data);
export const getDiscoverRows = (type) =>
  api.get("/tmdb/discover/rows/", { params: { type } }).then((r) => r.data);
export const getTmdbDetail = (type, tmdbId) =>
  api.get(`/tmdb/${type === "tv" ? "tv" : "movie"}/${tmdbId}/`).then((r) => r.data);
