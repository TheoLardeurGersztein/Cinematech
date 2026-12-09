import fr from "./fr";

const dictionaries = { fr };
let locale = "fr";

export function setLocale(next) {
  if (dictionaries[next]) locale = next;
}

/** t("home.rows.genre", { name: "Action" }) -> "Action". Unknown key returns the key. */
export function t(key, params = {}) {
  const value = key.split(".").reduce((node, part) => node?.[part], dictionaries[locale]);
  if (typeof value !== "string") return key;
  return value.replace(/\{(\w+)\}/g, (_, name) => (params[name] != null ? params[name] : ""));
}
