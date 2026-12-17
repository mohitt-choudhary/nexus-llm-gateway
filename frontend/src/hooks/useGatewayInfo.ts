import { useEffect, useState } from "react";
import { fetchGatewayInfo, fetchHealth } from "../services/api";
import type { GatewayInfo } from "../types/gateway";

interface UseGatewayInfoResult {
  info: GatewayInfo | null;
  isHealthy: boolean | null;
  loading: boolean;
}

export function useGatewayInfo(): UseGatewayInfoResult {
  const [info, setInfo] = useState<GatewayInfo | null>(null);
  const [isHealthy, setIsHealthy] = useState<boolean | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [gatewayInfo, health] = await Promise.all([
          fetchGatewayInfo(),
          fetchHealth(),
        ]);
        if (active) {
          setInfo(gatewayInfo);
          setIsHealthy(health.status === "ok");
        }
      } catch {
        if (active) {
          setIsHealthy(false);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  return { info, isHealthy, loading };
}
