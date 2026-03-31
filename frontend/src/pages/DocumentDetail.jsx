import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { getDocument, updateDocument, finalizeDocument, retryDocument, exportDocument } from '../services/api';

function DocumentDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [editMode, setEditMode] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    category: '',
    summary: '',
    keywords: ''
  });
  
  const { data: document, isLoading } = useQuery(
    ['document', id],
    () => getDocument(id),
    { 
      refetchInterval: (data) => {
        if (data?.status === 'processing') return 2000;
        return false;
      }
    }
  );
  
  const updateMutation = useMutation(
    (data) => updateDocument(id, data),
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['document', id]);
        setEditMode(false);
      }
    }
  );
  
  const finalizeMutation = useMutation(
    () => finalizeDocument(id),
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['document', id]);
      }
    }
  );
  
  const retryMutation = useMutation(
    () => retryDocument(id),
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['document', id]);
      }
    }
  );
  
  useEffect(() => {
    if (document) {
      setFormData({
        title: document.title || '',
        category: document.category || '',
        summary: document.summary || '',
        keywords: document.keywords?.join(', ') || '',
      });
    }
  }, [document]);
  
  const handleExport = async (format) => {
    try {
      const response = await exportDocument(id, format);
      
      // Create blob and download
      const blob = new Blob([response.data], { 
        type: format === 'json' ? 'application/json' : 'text/csv' 
      });
      
      // Create download link using window.document
      const url = window.URL.createObjectURL(blob);
      const link = window.document.createElement('a');
      link.href = url;
      link.setAttribute('download', `document_${id}.${format}`);
      window.document.body.appendChild(link);
      link.click();
      
      // Cleanup
      window.document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      
    } catch (error) {
      console.error('Export failed:', error);
      alert(`Export failed: ${error.response?.data?.detail || error.message || 'Please try again'}`);
    }
  };
  
  const handleSave = () => {
    updateMutation.mutate({
      title: formData.title,
      category: formData.category,
      summary: formData.summary,
      keywords: formData.keywords.split(',').map(k => k.trim()).filter(k => k),
    });
  };
  
  if (isLoading) {
    return (
      <div className="bg-white dark:bg-dark-100 rounded-xl shadow-sm border border-gray-200 dark:border-dark-200 p-8 text-center">
        <div className="w-8 h-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent mx-auto mb-4"></div>
        <div className="text-gray-500 dark:text-gray-400">Loading document details...</div>
      </div>
    );
  }
  
  if (!document) {
    return (
      <div className="bg-white dark:bg-dark-100 rounded-xl shadow-sm border border-gray-200 dark:border-dark-200 p-8 text-center">
        <div className="text-red-500 dark:text-red-400">Document not found</div>
        <button
          onClick={() => navigate('/')}
          className="mt-4 text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300"
        >
          ← Back to Dashboard
        </button>
      </div>
    );
  }
  
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white dark:bg-dark-100 rounded-xl shadow-sm border border-gray-200 dark:border-dark-200 p-6">
        <div className="flex justify-between items-start flex-wrap gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="text-2xl">📄</span>
              <h1 className="text-2xl font-bold text-gray-800 dark:text-white break-all">{document.filename}</h1>
            </div>
            <p className="text-gray-500 dark:text-gray-400 text-sm">
              Uploaded: {new Date(document.created_at).toLocaleString()}
            </p>
            <p className="text-gray-500 dark:text-gray-400 text-sm">
              Size: {(document.file_size / 1024).toFixed(2)} KB
            </p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => handleExport('json')}
              className="px-4 py-2 bg-gray-600 dark:bg-gray-700 text-white rounded-lg hover:bg-gray-700 dark:hover:bg-gray-600 transition shadow-sm"
            >
              📄 Export JSON
            </button>
            <button
              onClick={() => handleExport('csv')}
              className="px-4 py-2 bg-gray-600 dark:bg-gray-700 text-white rounded-lg hover:bg-gray-700 dark:hover:bg-gray-600 transition shadow-sm"
            >
              📊 Export CSV
            </button>
          </div>
        </div>
      </div>
      
      {/* Progress */}
      <div className="bg-white dark:bg-dark-100 rounded-xl shadow-sm border border-gray-200 dark:border-dark-200 p-6">
        <h2 className="text-lg font-semibold text-gray-800 dark:text-white mb-4">Processing Status</h2>
        <div className="flex items-center gap-4">
          <div className="flex-1">
            <div className="w-full bg-gray-200 dark:bg-dark-200 rounded-full h-4">
              <div
                className="bg-blue-600 h-4 rounded-full transition-all duration-500"
                style={{ width: `${document.progress}%` }}
              />
            </div>
          </div>
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">{document.progress}%</span>
          {document.status === 'failed' && (
            <button
              onClick={() => retryMutation.mutate()}
              className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition"
            >
              🔄 Retry
            </button>
          )}
        </div>
        <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
          Status: <span className="font-semibold capitalize">{document.status}</span>
          {document.error_message && (
            <span className="text-red-600 dark:text-red-400 ml-2">Error: {document.error_message}</span>
          )}
        </p>
      </div>
      
      {/* Extracted Data */}
      {document.status === 'completed' && (
        <div className="bg-white dark:bg-dark-100 rounded-xl shadow-sm border border-gray-200 dark:border-dark-200 p-6">
          <div className="flex justify-between items-center mb-4 flex-wrap gap-2">
            <h2 className="text-lg font-semibold text-gray-800 dark:text-white">Extracted Information</h2>
            <div className="flex gap-2">
              {!editMode ? (
                <button
                  onClick={() => setEditMode(true)}
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
                >
                  ✏️ Edit
                </button>
              ) : (
                <>
                  <button
                    onClick={handleSave}
                    disabled={updateMutation.isLoading}
                    className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition disabled:opacity-50"
                  >
                    {updateMutation.isLoading ? 'Saving...' : '💾 Save'}
                  </button>
                  <button
                    onClick={() => setEditMode(false)}
                    className="px-4 py-2 bg-gray-600 dark:bg-gray-700 text-white rounded-lg hover:bg-gray-700 dark:hover:bg-gray-600 transition"
                  >
                    ❌ Cancel
                  </button>
                </>
              )}
              {!document.is_finalized && (
                <button
                  onClick={() => finalizeMutation.mutate()}
                  disabled={finalizeMutation.isLoading}
                  className="px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition disabled:opacity-50"
                >
                  {finalizeMutation.isLoading ? 'Finalizing...' : '✓ Finalize'}
                </button>
              )}
            </div>
          </div>
          
          {editMode ? (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Title</label>
                <input
                  type="text"
                  value={formData.title}
                  onChange={(e) => setFormData({...formData, title: e.target.value})}
                  className="w-full border border-gray-300 dark:border-dark-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white dark:bg-dark-200 text-gray-800 dark:text-white"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Category</label>
                <input
                  type="text"
                  value={formData.category}
                  onChange={(e) => setFormData({...formData, category: e.target.value})}
                  className="w-full border border-gray-300 dark:border-dark-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white dark:bg-dark-200 text-gray-800 dark:text-white"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Summary</label>
                <textarea
                  value={formData.summary}
                  onChange={(e) => setFormData({...formData, summary: e.target.value})}
                  rows={4}
                  className="w-full border border-gray-300 dark:border-dark-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white dark:bg-dark-200 text-gray-800 dark:text-white"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Keywords (comma separated)</label>
                <input
                  type="text"
                  value={formData.keywords}
                  onChange={(e) => setFormData({...formData, keywords: e.target.value})}
                  placeholder="e.g., document, processing, async"
                  className="w-full border border-gray-300 dark:border-dark-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white dark:bg-dark-200 text-gray-800 dark:text-white"
                />
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-3 bg-gray-50 dark:bg-dark-200 rounded-lg">
                  <strong className="text-gray-700 dark:text-gray-300">Title:</strong>
                  <p className="mt-1 text-gray-900 dark:text-white">{document.title || 'N/A'}</p>
                </div>
                <div className="p-3 bg-gray-50 dark:bg-dark-200 rounded-lg">
                  <strong className="text-gray-700 dark:text-gray-300">Category:</strong>
                  <p className="mt-1 text-gray-900 dark:text-white">{document.category || 'N/A'}</p>
                </div>
              </div>
              <div className="p-3 bg-gray-50 dark:bg-dark-200 rounded-lg">
                <strong className="text-gray-700 dark:text-gray-300">Summary:</strong>
                <p className="mt-1 text-gray-900 dark:text-white">{document.summary || 'N/A'}</p>
              </div>
              <div className="p-3 bg-gray-50 dark:bg-dark-200 rounded-lg">
                <strong className="text-gray-700 dark:text-gray-300">Keywords:</strong>
                <div className="mt-1 flex flex-wrap gap-2">
                  {document.keywords?.length > 0 ? (
                    document.keywords.map((keyword, idx) => (
                      <span key={idx} className="px-2 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-400 text-sm rounded-lg">
                        #{keyword}
                      </span>
                    ))
                  ) : (
                    <span className="text-gray-500 dark:text-gray-400">N/A</span>
                  )}
                </div>
              </div>
              {document.extracted_data && (
                <div className="p-3 bg-gray-50 dark:bg-dark-200 rounded-lg">
                  <strong className="text-gray-700 dark:text-gray-300">Additional Data:</strong>
                  <pre className="mt-2 p-3 bg-gray-100 dark:bg-dark-300 rounded-lg text-sm overflow-x-auto text-gray-800 dark:text-gray-300">
                    {JSON.stringify(document.extracted_data, null, 2)}
                  </pre>
                </div>
              )}
              {document.is_finalized && (
                <div className="mt-4 p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 text-green-700 dark:text-green-400 rounded-lg">
                  ✓ This document has been finalized
                </div>
              )}
            </div>
          )}
        </div>
      )}
      
      <button
        onClick={() => navigate('/')}
        className="text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 font-medium"
      >
        ← Back to Dashboard
      </button>
    </div>
  );
}

export default DocumentDetail;