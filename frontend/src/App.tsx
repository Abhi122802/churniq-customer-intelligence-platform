import { BrowserRouter as Router, Navigate, Route, Routes } from 'react-router-dom';
import DashboardLayout from './layouts/DashboardLayout';
import { AuthProvider } from './hooks/useAuth';

import ExecutiveOverview from './pages/ExecutiveOverview';
import CustomerAnalytics from './pages/CustomerAnalytics';
import ChurnAnalysis from './pages/ChurnAnalysis';
import MLPredictions from './pages/MLPredictions';
import HighRiskCustomers from './pages/HighRiskCustomers';
import RetentionCampaigns from './pages/RetentionCampaigns';
import NextBestAction from './pages/NextBestAction';
import ROISimulator from './pages/ROISimulator';
import Customer360 from './pages/Customer360';
import ModelPerformance from './pages/ModelPerformance';

export function App() {
  return (
    <AuthProvider>
      <Router>
        <DashboardLayout>
          <Routes>
            <Route path="/" element={<Navigate to="/overview" replace />} />
            <Route path="/overview" element={<ExecutiveOverview />} />
            <Route path="/customer-analytics" element={<CustomerAnalytics />} />
            <Route path="/churn-analysis" element={<ChurnAnalysis />} />
            <Route path="/ml-predictions" element={<MLPredictions />} />
            <Route path="/high-risk-customers" element={<HighRiskCustomers />} />
            <Route path="/retention-campaigns" element={<RetentionCampaigns />} />
            <Route path="/next-best-action" element={<NextBestAction />} />
            <Route path="/roi-simulator" element={<ROISimulator />} />
            <Route path="/customer-360" element={<Customer360 />} />
            <Route path="/customers/:id" element={<Customer360 />} />
            <Route path="/model-performance" element={<ModelPerformance />} />
            <Route path="*" element={<Navigate to="/overview" replace />} />
          </Routes>
        </DashboardLayout>
      </Router>
    </AuthProvider>
  );
}

export default App;
