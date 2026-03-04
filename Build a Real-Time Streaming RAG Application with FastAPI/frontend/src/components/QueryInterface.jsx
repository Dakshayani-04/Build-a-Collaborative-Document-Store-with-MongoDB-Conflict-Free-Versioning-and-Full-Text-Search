import React, { useState, useRef, useEffect } from "react";
import "./QueryInterface.css";

function QueryInterface() {
  const [query, setQuery] = useState("");
  const [response, setResponse] = useState("");
  const [citations, setCitations] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState("disconnected");
  const [contextWindow, setContextWindow] = useState(5);
  const wsRef = useRef(null);
  const responseContainerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  const handleQuery = async () => {
    if (!query.trim()) return;

    setIsLoading(true);
    setResponse("");
    setCitations([]);

    try {
      // Connect to WebSocket
      wsRef.current = new WebSocket("ws://localhost:8000/ws/query");

      wsRef.current.onopen = () => {
        setConnectionStatus("connected");
        // Send query
        wsRef.current.send(
          JSON.stringify({
            query: query,
            context_window: contextWindow,
          }),
        );
      };

      wsRef.current.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);

          if (message.type === "token") {
            setResponse((prev) => prev + message.payload);
          } else if (message.type === "citation") {
            setCitations((prev) => {
              const exists = prev.some(
                (c) => c.source === message.payload.source,
              );
              if (!exists) {
                return [...prev, message.payload];
              }
              return prev;
            });
          } else if (message.type === "status") {
            console.log("Status:", message.payload);
          } else if (message.type === "error") {
            setResponse((prev) => prev + `\n[ERROR: ${message.payload}]`);
          }

          // Scroll to bottom
          if (responseContainerRef.current) {
            responseContainerRef.current.scrollTop =
              responseContainerRef.current.scrollHeight;
          }
        } catch (e) {
          console.error("Error parsing message:", e);
        }
      };

      wsRef.current.onerror = (error) => {
        console.error("WebSocket error:", error);
        setResponse("Connection error. Please try again.");
        setConnectionStatus("error");
      };

      wsRef.current.onclose = () => {
        setConnectionStatus("disconnected");
        setIsLoading(false);
      };
    } catch (error) {
      console.error("Error:", error);
      setResponse("Error connecting to server");
      setIsLoading(false);
    }
  };

  const clearResponse = () => {
    setResponse("");
    setCitations([]);
    setQuery("");
  };

  return (
    <div className="query-interface">
      <div className="query-container">
        <div className="input-section">
          <label>Your Question</label>
          <div className="input-group">
            <textarea
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.ctrlKey && e.key === "Enter") {
                  handleQuery();
                }
              }}
              placeholder="Ask a question about your documents... (Ctrl+Enter to submit)"
              disabled={isLoading}
              rows={4}
            />
            <div className="input-controls">
              <div className="context-control">
                <label>Context Window:</label>
                <input
                  type="number"
                  min="1"
                  max="20"
                  value={contextWindow}
                  onChange={(e) =>
                    setContextWindow(Math.max(1, parseInt(e.target.value) || 1))
                  }
                  disabled={isLoading}
                />
              </div>
              <div className="button-group">
                <button
                  onClick={handleQuery}
                  disabled={isLoading || !query.trim()}
                  className="submit-button"
                >
                  {isLoading ? "Processing..." : "Ask"}
                </button>
                <button
                  onClick={clearResponse}
                  disabled={isLoading}
                  className="clear-button"
                >
                  Clear
                </button>
              </div>
            </div>
          </div>
        </div>

        {response && (
          <div className="response-section">
            <h3>Response</h3>
            <div className="response-container" ref={responseContainerRef}>
              <p className="response-text">{response}</p>
            </div>

            {citations.length > 0 && (
              <div className="citations-section">
                <h4>Sources</h4>
                <ul className="citations-list">
                  {citations.map((citation, idx) => (
                    <li key={idx} className="citation-item">
                      <span className="citation-source">{citation.source}</span>
                      {citation.page && (
                        <span className="citation-page">
                          Page {citation.page}
                        </span>
                      )}
                      <span className="citation-score">
                        Relevance: {(citation.relevance_score * 100).toFixed(0)}
                        %
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>

      <div className="connection-status">
        <div className={`status-indicator ${connectionStatus}`} />
        <span>
          {connectionStatus.charAt(0).toUpperCase() + connectionStatus.slice(1)}
        </span>
      </div>
    </div>
  );
}

export default QueryInterface;
