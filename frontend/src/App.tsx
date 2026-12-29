import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'sonner';
import { ThemeProvider } from './context/ThemeContext';
import { BriefProvider } from './context/BriefContext';
import { AppLayout } from './components/AppLayout';
import { LandingPage } from './components/LandingPage';
import { DashboardOverview } from './components/DashboardOverview';
import { RequestWorkspace } from './components/RequestWorkspace';
import { AnalysisResults } from './components/AnalysisResults';
import { RequirementsExplorer } from './components/RequirementsExplorer';
import { ProjectBriefEditor } from './components/ProjectBriefEditor';
import { DeliverablesChecklist } from './components/DeliverablesChecklist';
import { ClientQuestions } from './components/ClientQuestions';
import { ProjectRoadmap } from './components/ProjectRoadmap';
import { AnalysisHistory } from './components/AnalysisHistory';
import { HowItWorksView } from './components/HowItWorksView';
import { SettingsView } from './components/SettingsView';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10000,
      refetchOnWindowFocus: false,
    },
  },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <BriefProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route element={<AppLayout />}>
                <Route path="/dashboard" element={<DashboardOverview />} />
                <Route path="/analyze" element={<RequestWorkspace />} />
                <Route path="/results" element={<AnalysisResults />} />
                <Route path="/requirements" element={<RequirementsExplorer />} />
                <Route path="/brief" element={<ProjectBriefEditor />} />
                <Route path="/deliverables" element={<DeliverablesChecklist />} />
                <Route path="/questions" element={<ClientQuestions />} />
                <Route path="/roadmap" element={<ProjectRoadmap />} />
                <Route path="/history" element={<AnalysisHistory />} />
                <Route path="/how-it-works" element={<HowItWorksView />} />
                <Route path="/settings" element={<SettingsView />} />
              </Route>
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
            <Toaster position="bottom-right" richColors closeButton />
          </BrowserRouter>
        </BriefProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

export default App;
