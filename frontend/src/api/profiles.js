import { api } from "./client";

export const listProfiles = () => api.get("/profiles/").then((r) => r.data);
export const createProfile = (body) => api.post("/profiles/", body).then((r) => r.data);
export const updateProfile = (id, body) => api.patch(`/profiles/${id}/`, body).then((r) => r.data);
export const deleteProfile = (id) => api.delete(`/profiles/${id}/`);
