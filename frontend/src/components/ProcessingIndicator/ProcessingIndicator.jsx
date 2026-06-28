import React from 'react';
import { FileText, CheckCircle, Loader, Cpu } from 'lucide-react';
import { useChatStore } from '../../store';
import './ProcessingIndicator.css';

// Status config — what to show for each document state
const STATUS = {
  processing: {
    icon: Loader,
    label: 'Parsing…',
    color: '#F59E0B',
    spin: true,
  },
  rag_ready: {
    icon: FileText,
    label: 'RAG Ready',
    color: '#06B6D4',
    spin: false,
  },
  kg_ready: {
    icon: CheckCircle,
    label: 'KG Ready',
    color: '#10B981',
    spin: false,
  },
};

export default function ProcessingIndicator() {
  const documents = useChatStore((s) => s.documents);

  // Show uploaded documents for the active chat, including completed ones.
  const activeDocuments = documents;

  if (activeDocuments.length === 0) return null;

  return (
    <div className="proc-panel">
      <div className="proc-header">
        <Cpu size={13} />
        <span>Documents</span>
      </div>

      <div className="proc-list">
        {activeDocuments.map((doc) => {
          const cfg = STATUS[doc.status] || STATUS.processing;
          const Icon = cfg.icon;

          return (
            <div key={doc.id} className="proc-item">
              <Icon
                size={13}
                color={cfg.color}
                className={cfg.spin ? 'spin' : ''}
              />
              <div className="proc-info">
                <span className="proc-name">{doc.filename}</span>
                <span className="proc-status" style={{ color: cfg.color }}>
                  {cfg.label}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
