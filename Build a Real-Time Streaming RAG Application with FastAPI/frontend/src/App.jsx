import React, { useState, useRef, useEffect } from "react";
import "./App.css";
import QueryInterface from "./components/QueryInterface";
import DocumentUpload from "./components/DocumentUpload";

function App() {
  const [activeTab, setActiveTab] = useState("query");
  const [systemStatus, setSystemStatus] = useState({
    status: "checking",
    message: "Checking system status...",
  });

  useEffect(() => {
    // Check system health on mount
    checkHealth();
  }, []);

  const checkHealth = async () => {
    try {
      const response = await fetch("http://localhost:8000/health");
      if (response.ok) {
        const data = await response.json();
        setSystemStatus({
          status: data.status,
          message: `${data.status === "healthy" ? "✓" : "⚠"} System ${data.status}`,
        });
      }
    } catch (error) {
      setSystemStatus({
        status: "offline",
        message: "✗ Cannot connect to backend",
      });
    }
  };

  return (
    <div className="app-container">
      <header className="app-header">
        <div className="header-content">
          <h1>Real-Time Streaming RAG</h1>
          <p>Retrieval-Augmented Generation with Live Responses</p>
          <div className={`status-badge ${systemStatus.status}`}>
            {systemStatus.message}
          </div>
        </div>
      </header>

      <nav className="app-nav">
        <button
          className={`tab-button ${activeTab === "query" ? "active" : ""}`}
          onClick={() => setActiveTab("query")}
        >
          Query
        </button>
        <button
          className={`tab-button ${activeTab === "upload" ? "active" : ""}`}
          onClick={() => setActiveTab("upload")}
        >
          Upload Documents
        </button>
      </nav>

      <main className="app-main">
        {activeTab === "query" ? (
          <QueryInterface />
        ) : (
          <DocumentUpload onUploadSuccess={checkHealth} />
        )}
      </main>

      <footer className="app-footer">
        <p>Real-Time Streaming RAG Application v1.0.0</p>
      </footer>
    </div>
  );
}

export default App;
