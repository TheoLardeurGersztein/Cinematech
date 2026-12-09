import { api } from "./client";

const kindPath = (type) => (type === "series" ? "series" : "movies");

export const listLibrary = (type, params = {}) =>
  api.get(`/library/${kindPath(type)}/`, { params }).then((r) => r.data);
export const getLibraryItem = (type, id) =>
  api.get(`/library/${kindPath(type)}/${id}/`).then((r) => r.data);
export const getEpisode = (id) => api.get(`/library/episodes/${id}/`).then((r) => r.data);
export const listGenres = (type) =>
  api.get("/library/genres/", { params: { type } }).then((r) => r.data);
