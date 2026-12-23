import { useQuery } from "@tanstack/react-query";

import { api, toApiError } from "./client";

export function useServices() {
  return useQuery({
    queryKey: ["services"],
    queryFn: async () => {
      const { data, error, response } = await api.GET("/api/services");
      if (data === undefined) throw toApiError(response, error);
      return data;
    },
    staleTime: 5 * 60_000,
  });
}

/** Horários livres de hoje até o limite de dias à frente, para os serviços escolhidos. */
export function useAvailability(serviceIds: string[]) {
  // Ordenados: a mesma escolha em outra ordem reaproveita o cache.
  const ids = [...serviceIds].sort();
  return useQuery({
    queryKey: ["availability", ids],
    queryFn: async () => {
      const { data, error, response } = await api.GET("/api/availability", {
        params: { query: { service_ids: ids } },
      });
      if (data === undefined) throw toApiError(response, error);
      return data;
    },
    enabled: ids.length > 0,
    staleTime: 30_000,
  });
}
