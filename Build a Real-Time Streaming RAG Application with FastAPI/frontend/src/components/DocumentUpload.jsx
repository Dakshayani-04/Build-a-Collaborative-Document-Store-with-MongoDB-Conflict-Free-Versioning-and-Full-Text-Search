import React, { useState, useRef } from "react";
import "./DocumentUpload.css";

function DocumentUpload({ onUploadSuccess }) {
  const [files, setFiles] = useState([]);
  const [uploadProgress, setUploadProgress] = useState({});
  const [uploadStatus, setUploadStatus] = useState({});
  const fileInputRef = useRef(null);

  const handleFileSelect = (e) => {
    const selectedFiles = Array.from(e.target.files);
    setFiles((prev) => [...prev, ...selectedFiles]);
  };

  const handleRemoveFile = (index) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
    delete uploadProgress[index];
    delete uploadStatus[index];
  };

  const handleUpload = async (index) => {
    const file = files[index];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    try {
      setUploadStatus((prev) => ({
        ...prev,
        [index]: { state: "uploading", message: "Uploading..." },
      }));

      const response = await fetch("http://localhost:8000/ingest", {
        method: "POST",
        body: formData,
      });

      if (response.ok) {
        const data = await response.json();
        setUploadStatus((prev) => ({
          ...prev,
          [index]: {
            state: "success",
            message: `Uploaded successfully (Task: ${data.task_id})`,
            taskId: data.task_id,
          },
        }));
        onUploadSuccess?.();
      } else {
        throw new Error("Upload failed");
      }
    } catch (error) {
      setUploadStatus((prev) => ({
        ...prev,
        [index]: {
          state: "error",
          message: error.message || "Upload failed",
        },
      }));
    }
  };

  const handleUploadAll = async () => {
    for (let i = 0; i < files.length; i++) {
      if (!uploadStatus[i]?.state) {
        await handleUpload(i);
        await new Promise((resolve) => setTimeout(resolve, 500));
      }
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.currentTarget.classList.add("drag-active");
  };

  const handleDragLeave = (e) => {
    e.currentTarget.classList.remove("drag-active");
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.currentTarget.classList.remove("drag-active");
    const droppedFiles = Array.from(e.dataTransfer.files);
    setFiles((prev) => [...prev, ...droppedFiles]);
  };

  const handleClear = () => {
    setFiles([]);
    setUploadProgress({});
    setUploadStatus({});
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const getStatusIcon = (state) => {
    switch (state) {
      case "success":
        return "✓";
      case "error":
        return "✗";
      case "uploading":
        return "⟳";
      default:
        return "○";
    }
  };

  return (
    <div className="document-upload">
      <div className="upload-container">
        <h2>Upload Documents</h2>
        <p>Add documents to your knowledge base for RAG queries</p>

        <div
          className="drag-drop-zone"
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
        >
          <div className="drag-drop-content">
            <span className="drag-drop-icon">📄</span>
            <p>Drag and drop files here or</p>
            <label className="file-input-label">
              click to select
              <input
                ref={fileInputRef}
                type="file"
                multiple
                onChange={handleFileSelect}
                accept=".txt,.pdf,.md,.docx"
                hidden
              />
            </label>
            <p className="file-types">Supported: txt, pdf, md, docx</p>
          </div>
        </div>

        {files.length > 0 && (
          <div className="files-section">
            <h3>Files to Upload ({files.length})</h3>
            <div className="files-list">
              {files.map((file, index) => {
                const status = uploadStatus[index];
                return (
                  <div
                    key={index}
                    className={`file-item ${status?.state || "pending"}`}
                  >
                    <div className="file-info">
                      <span className="file-icon">📄</span>
                      <div className="file-details">
                        <p className="file-name">{file.name}</p>
                        <p className="file-size">
                          {(file.size / 1024).toFixed(2)} KB
                        </p>
                      </div>
                    </div>

                    <div className="file-status">
                      {status && (
                        <>
                          <span className={`status-icon ${status.state}`}>
                            {getStatusIcon(status.state)}
                          </span>
                          <span className="status-message">
                            {status.message}
                          </span>
                        </>
                      )}
                    </div>

                    <div className="file-actions">
                      {!status || status.state === "error" ? (
                        <button
                          onClick={() => handleUpload(index)}
                          className="upload-single-button"
                          disabled={uploadStatus[index]?.state === "uploading"}
                        >
                          Upload
                        </button>
                      ) : null}
                      {status?.state !== "uploading" && (
                        <button
                          onClick={() => handleRemoveFile(index)}
                          className="remove-button"
                        >
                          Remove
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="upload-buttons">
              <button onClick={handleUploadAll} className="upload-all-button">
                Upload All
              </button>
              <button onClick={handleClear} className="clear-all-button">
                Clear All
              </button>
            </div>
          </div>
        )}

        <div className="upload-info">
          <h3>Information</h3>
          <ul>
            <li>Documents are processed asynchronously in the background</li>
            <li>Each document is split into chunks for efficient retrieval</li>
            <li>Chunks are embedded and indexed in the vector database</li>
            <li>New documents become searchable within seconds of upload</li>
            <li>Maximum file size: 50 MB per document</li>
          </ul>
        </div>
      </div>
    </div>
  );
}

export default DocumentUpload;
