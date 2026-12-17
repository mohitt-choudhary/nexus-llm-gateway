import { useState } from "react";
import { useGatewayInfo } from "./hooks/useGatewayInfo";
import { DashboardLayout } from "./layouts/DashboardLayout";
import { ApiKeysPage } from "./pages/ApiKeysPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProvidersPage } from "./pages/ProvidersPage";
import { RequestLogsPage } from "./pages/RequestLogsPage";
import { RoutingPage } from "./pages/RoutingPage";
import { SettingsPage } from "./pages/SettingsPage";
import { UsageAnalyticsPage } from "./pages/UsageAnalyticsPage";
import type { NavSection } from "./types/gateway";

export function App() {
  const [activeSection, setActiveSection] = useState<NavSection>("overview");
  const { info, isHealthy } = useGatewayInfo();

  const renderPage = () => {
    switch (activeSection) {
      case "overview":
        return <OverviewPage />;
      case "providers":
        return <ProvidersPage />;
      case "routing":
        return <RoutingPage />;
      case "api-keys":
        return <ApiKeysPage />;
      case "request-logs":
        return <RequestLogsPage />;
      case "usage-analytics":
        return <UsageAnalyticsPage />;
      case "settings":
        return <SettingsPage />;
    }
  };

  return (
    <DashboardLayout
      activeSection={activeSection}
      onSelectSection={setActiveSection}
      gatewayInfo={info}
      isHealthy={isHealthy}
    >
      {renderPage()}
    </DashboardLayout>
  );
}

export default App;
