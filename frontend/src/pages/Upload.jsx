import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { uploadDocument } from '../services/api';

function Upload() {
  const navigate = useNavigate();
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState({});

  const handleFileChange = (e) => {
    setFiles(Array.from(e.target.files));
    setUploadStatus({});
  };

  const handleUpload = async () => {
    setUploading(true);
    for (const file of files) {
      try {
        setUploadStatus(prev => ({ ...prev, [file.name]: 'uploading' }));
        const result = await uploadDocument(file);
        setUploadStatus(prev => ({ ...prev, [file.name]: 'success' }));
        setTimeout(() => {
          navigate(`/document/${result.id}`);
        }, 1000);
      } catch (error) {
        console.error('Upload failed:', error);
        setUploadStatus(prev => ({ ...prev, [file.name]: 'failed' }));
      }
    }
    setUploading(false);
  };

  return (
    <div className="bg-white dark:bg-dark-100 rounded-xl shadow-sm border border-gray-200 dark:border-dark-200 p-6">
      <h1 className="text-2xl font-bold text-gray-800 dark:text-white mb-6">Upload Documents</h1>
      
      <div className="border-2 border-dashed border-gray-300 dark:border-dark-200 rounded-lg p-8 text-center">
        <input
          type="file"
          multiple
          onChange={handleFileChange}
          className="hidden"
          id="file-upload"
        />
        <label
          htmlFor="file-upload"
          className="cursor-pointer inline-block px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
        >
          📁 Select Files
        </label>
        
        {files.length > 0 && (
          <div className="mt-4">
            <div className="text-left mb-4">
              <p className="font-semibold text-gray-700 dark:text-gray-300 mb-2">Selected Files:</p>
              <ul className="space-y-1">
                {files.map((file, idx) => (
                  <li key={idx} className="text-sm text-gray-600 dark:text-gray-400">
                    📄 {file.name} ({(file.size / 1024).toFixed(2)} KB)
                    {uploadStatus[file.name] === 'uploading' && ' ⏳ Uploading...'}
                    {uploadStatus[file.name] === 'success' && ' ✓ Uploaded'}
                    {uploadStatus[file.name] === 'failed' && ' ✗ Failed'}
                  </li>
                ))}
              </ul>
            </div>
            <button
              onClick={handleUpload}
              disabled={uploading}
              className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition disabled:opacity-50"
            >
              {uploading ? '⏳ Uploading...' : `📤 Upload ${files.length} File(s)`}
            </button>
          </div>
        )}
      </div>
      
      {/* Tips Section */}
      <div className="mt-6 p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-800">
        <h3 className="font-semibold text-blue-800 dark:text-blue-400 mb-2">💡 Tips:</h3>
        <ul className="text-sm text-blue-700 dark:text-blue-300 space-y-1">
          <li>• You can upload multiple files at once</li>
          <li>• Supported formats: PDF, TXT, Images, and more</li>
          <li>• Files will be processed automatically in the background</li>
          <li>• You can track progress in real-time from the dashboard</li>
        </ul>
      </div>
    </div>
  );
}

export default Upload;