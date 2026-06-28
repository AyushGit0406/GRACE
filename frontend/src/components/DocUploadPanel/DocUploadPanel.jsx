import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, X, FileText } from 'lucide-react';
import { useChat } from '../../hooks/useChat';
import './DocUploadPanel.css';

const ACCEPTED = {
  'application/pdf': ['.pdf'],
  'application/vnd.ms-excel': ['.xls'],
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
  'text/csv': ['.csv'],
  'application/vnd.ms-powerpoint': ['.ppt'],
  'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['.pptx'],
};

export default function DocUploadPanel({ onClose }) {
  const { uploadDocument } = useChat();
  const [progress, setProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');

  const onDrop = useCallback(
    async (accepted) => {
      if (!accepted.length) return;
      const file = accepted[0];
      setError('');
      setUploading(true);
      setProgress(0);

      try {
        await uploadDocument(file, setProgress);
        // Short delay so user sees 100% before close
        setTimeout(() => {
          setUploading(false);
          onClose?.();
        }, 600);
      } catch (err) {
        setError(err.response?.data?.detail || 'Upload failed');
        setUploading(false);
      }
    },
    [uploadDocument, onClose]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED,
    maxFiles: 1,
    disabled: uploading,
  });

  return (
    <div className="upload-overlay" onClick={onClose}>
      <div className="upload-panel" onClick={(e) => e.stopPropagation()}>
        {/* Header */}
        <div className="upload-header">
          <h3>Upload Document</h3>
          <button className="upload-close btn btn-ghost" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        {/* Dropzone */}
        <div
          {...getRootProps()}
          className={`dropzone ${isDragActive ? 'drag-active' : ''} ${uploading ? 'uploading' : ''}`}
        >
          <input {...getInputProps()} />

          {uploading ? (
            <div className="upload-progress-wrap">
              <div className="upload-spinner" />
              <p className="upload-progress-label">Uploading… {progress}%</p>
              <div className="progress-bar">
                <div className="progress-fill" style={{ width: `${progress}%` }} />
              </div>
            </div>
          ) : (
            <div className="dropzone-content">
              <div className="dropzone-icon">
                <Upload size={28} />
              </div>
              <p className="dropzone-title">
                {isDragActive ? 'Drop it here' : 'Drag & drop your file'}
              </p>
              <p className="dropzone-sub">or click to browse</p>
              <div className="supported-types">
                {['PDF', 'Excel', 'CSV', 'PPT'].map((t) => (
                  <span key={t} className="type-badge">{t}</span>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Error */}
        {error && (
          <div className="upload-error">
            <FileText size={14} />
            {error}
          </div>
        )}
      </div>
    </div>
  );
}
