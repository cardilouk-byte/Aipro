/** Racine applicative : navigation, layout futuriste, état partagé. */

import { useState } from "react";
import { Sidebar } from "./components/Sidebar";
import { AccountingPage } from "./pages/AccountingPage";
import { AssistantPage } from "./pages/AssistantPage";
import { ConversationsPage } from "./pages/ConversationsPage";
import { FilesPage } from "./pages/FilesPage";
import { HomePage } from "./pages/HomePage";
import { MemoryPage } from "./pages/MemoryPage";
import { ModelsPage } from "./pages/ModelsPage";
import { SearchPage } from "./pages/SearchPage";
import { SecurityPage } from "./pages/SecurityPage";
import { SettingsPage } from "./pages/SettingsPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { ToolsPage } from "./pages/ToolsPage";
import { VisionPage } from "./pages/VisionPage";
import { AppProvider, useApp } from "./state/appState";

function Shell() {
  const [page, setPage] = useState("home");
  const { state } = useApp();

  return (
    <div className="app-shell">
      <Sidebar active={page} onNavigate={setPage} />
      <main className="content">
        {page === "home" && <HomePage onNavigate={setPage} />}
        {page === "assistant" && <AssistantPage />}
        {page === "conversations" && <ConversationsPage />}
        {page === "memory" && <MemoryPage />}
        {page === "vision" && <VisionPage />}
        {page === "search" && <SearchPage />}
        {page === "accounting" && <AccountingPage />}
        {page === "projects" && <ProjectsPage />}
        {page === "tools" && <ToolsPage />}
        {page === "files" && <FilesPage />}
        {page === "models" && <ModelsPage />}
        {page === "settings" && <SettingsPage />}
        {page === "security" && <SecurityPage />}
      </main>
      <div className="hud-glow" data-state={state.avatarState} />
    </div>
  );
}

export function App() {
  return (
    <AppProvider>
      <Shell />
    </AppProvider>
  );
}
