export const AVATAR_COLORS = {
  violet: "#9c27b0",
  rouge: "#e53935",
  bleu: "#1e88e5",
  vert: "#43a047",
  orange: "#fb8c00",
  rose: "#ec407a",
};

export const DEFAULT_AVATAR = "violet";

export function avatarColor(avatar) {
  if (AVATAR_COLORS[avatar]) return AVATAR_COLORS[avatar];
  if (typeof avatar === "string" && /^#[0-9a-f]{3,8}$/i.test(avatar)) return avatar;
  return AVATAR_COLORS[DEFAULT_AVATAR];
}
