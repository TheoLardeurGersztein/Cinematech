import { api } from "./client";

const kind = (k) => (k === "episode" ? "episode" : "movie");

export const putProgress = (k, id, body) =>
  api.put(`/progress/${kind(k)}/${id}/`, body).then((r) => r.data);
export const deleteProgress = (k, id) => api.delete(`/progress/${kind(k)}/${id}/`);
