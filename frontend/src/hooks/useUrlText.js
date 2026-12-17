import { useEffect, useRef, useState } from "react";
import { useDebounced } from "./useDebounced";

/**
 * A text input bound to a URL query value.
 * - typing is debounced, then `commit(value)` writes it to the URL;
 * - when the URL changes by other means (browser back/forward, link), the input follows.
 */
export function useUrlText(urlValue, commit, delay = 300) {
  const [text, setText] = useState(urlValue);
  const [seenUrl, setSeenUrl] = useState(urlValue);
  if (urlValue !== seenUrl) {
    setSeenUrl(urlValue);
    if (urlValue !== text.trim()) setText(urlValue);
  }

  const debounced = useDebounced(text.trim(), delay);
  const latest = useRef({ urlValue, commit });
  useEffect(() => {
    latest.current = { urlValue, commit };
  });
  useEffect(() => {
    if (debounced !== latest.current.urlValue) latest.current.commit(debounced);
  }, [debounced]);

  return [text, setText];
}
