import { useMutation, useQueryClient } from "@tanstack/react-query";
import { deleteProgress, putProgress } from "../../api/progress";

/** "Marquer comme vu" (PUT completed: true) / "non vu" (DELETE progress). kind: "movie" | "episode". */
export function useSetWatched() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ kind, id, watched }) =>
      watched ? putProgress(kind, id, { completed: true }) : deleteProgress(kind, id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["library-item"] });
      queryClient.invalidateQueries({ queryKey: ["library"] });
      queryClient.invalidateQueries({ queryKey: ["home"] });
    },
  });
}
