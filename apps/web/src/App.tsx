// Routes. The main page lists everything; each record has its own page, in src/pages/<type>/.

import { Navigate, Route, Routes } from "react-router"

import { AppLayout } from "@/components/layout/AppLayout"
import ClientsPage from "@/pages/clients/ClientsPage"
import ComponentsPage from "@/pages/components/ComponentsPage"
import HomePage from "@/pages/home/HomePage"
import WorkflowsPage from "@/pages/workflows/WorkflowsPage"

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<HomePage />} />
        {/* The lists are sections of the main page. Breadcrumbs and older links use these paths. */}
        {["workflows", "components", "clients"].map((id) => (
          <Route key={id} path={id} element={<Navigate to={`/#${id}`} replace />} />
        ))}
        <Route path="workflows/:workflowId" element={<WorkflowsPage />} />
        <Route path="components/:componentName" element={<ComponentsPage />} />
        <Route path="clients/:clientName" element={<ClientsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
