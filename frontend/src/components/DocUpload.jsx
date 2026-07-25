import React, { useState, useRef } from 'react';
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export default function DocUpload({ onUploaded }) {
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState(null);
  const fileRef = useRef(null);

  const handleFile = async (file) => {
    if (!file) return;
    if (!file.name.endsWith('.txt') && !file.name.endsWith('.pdf')) {
      setMessage({ type: 'error', text: 'PDF or TXT only' });
      return;
    }
    setUploading(true);
    setMessage(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await axios.post(`${API_URL}/documents/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setMessage({ type: 'success', text: `✓ ${res.data.filename} · ${res.data.chunks} chunks` });
      if (onUploaded) onUploaded();
    } catch (e) {
      setMessage({ type: 'error', text: e.response?.data?.detail || 'Upload failed' });
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    handleFile(e.dataTransfer.files[0]);
  };

  return (
    <div>
      <div
        className={`upload-zone ${uploading ? 'uploading' : ''}`}
        onDrop={handleDrop}
        onDragOver={(e) => e.preventDefault()}
        onClick={() => fileRef.current?.click()}
      >
        <input
          ref={fileRef}
          type="file"
          accept=".pdf,.txt"
          style={{ display: 'none' }}
          onChange={(e) => handleFile(e.target.files[0])}
        />
        <span className="upload-icon">📄</span>
        <span className="upload-text">
          {uploading ? 'Processing document...' : 'Drop PDF or TXT to add to knowledge base'}
        </span>
      </div>
      {message && (
        <div className={message.type === 'success' ? 'upload-success' : 'upload-error'}>
          {message.text}
        </div>
      )}
    </div>
  );
}