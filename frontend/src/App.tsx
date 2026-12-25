import { useEffect, useState } from 'react';
import { api } from './api';
import { Layout } from './components/Layout';
import { BusinessAnalyticsPage } from './pages/BusinessAnalyticsPage';
import { DataExplorerPage } from './pages/DataExplorerPage';
import { DataQualityPage } from './pages/DataQualityPage';
import { EtlMonitoringPage } from './pages/EtlMonitoringPage';
import { ExecutiveBIPage } from './pages/ExecutiveBIPage';
import { OverviewPage } from './pages/OverviewPage';
import { PipelineControlsPage } from './pages/PipelineControlsPage';
import type { HealthResponse, PageId } from './types';

export function App() {
  const [activePage, setActivePage] = useState<PageId>('executive-bi');
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, [refreshKey]);

  const handleRefresh = () => setRefreshKey((k) => k + 1);

  return (
    <Layout
      activePage={activePage}
      onSelectPage={setActivePage}
      health={health}
      onRefresh={handleRefresh}
    >
      {activePage === 'executive-bi' && <ExecutiveBIPage refreshKey={refreshKey} />}
      {activePage === 'overview' && <OverviewPage refreshKey={refreshKey} />}
      {activePage === 'business-analytics' && <BusinessAnalyticsPage refreshKey={refreshKey} />}
      {activePage === 'data-explorer' && <DataExplorerPage refreshKey={refreshKey} />}
      {activePage === 'data-quality' && <DataQualityPage refreshKey={refreshKey} />}
      {activePage === 'etl-monitoring' && <EtlMonitoringPage refreshKey={refreshKey} />}
      {activePage === 'pipeline-controls' && <PipelineControlsPage />}
    </Layout>
  );
}

export default App;
