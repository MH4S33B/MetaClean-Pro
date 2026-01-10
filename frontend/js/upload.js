/**
 * MetaClean Pro - Upload Handler (Redesigned)
 */

const UploadHandler = {
    selectedFiles: [],
    maxFiles: 100,
    maxSizeMB: 50,

    init: () => {
        const uploadZone = document.getElementById('upload-zone');
        const fileInput = document.getElementById('file-input');

        if (!uploadZone || !fileInput) return;

        // File input change
        fileInput.addEventListener('change', (e) => UploadHandler.handleFiles(e.target.files));

        // Drag and drop events
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            uploadZone.addEventListener(eventName, UploadHandler.preventDefaults, false);
        });

        ['dragenter', 'dragover'].forEach(eventName => {
            uploadZone.addEventListener(eventName, () => {
                uploadZone.classList.add('upload-zone-active');
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            uploadZone.addEventListener(eventName, () => {
                uploadZone.classList.remove('upload-zone-active');
            }, false);
        });

        uploadZone.addEventListener('drop', (e) => UploadHandler.handleDrop(e), false);
    },

    preventDefaults: (e) => {
        e.preventDefault();
        e.stopPropagation();
    },

    handleDrop: (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        UploadHandler.handleFiles(files);
    },

    _isProcessing: false,
    handleFiles: (files) => {
        if (!files || files.length === 0 || UploadHandler._isProcessing) return;
        UploadHandler._isProcessing = true;

        // Immediately blur everything to kill potential Enter key repeats
        if (document.activeElement) document.activeElement.blur();

        const validFiles = Array.from(files).filter(file => UploadHandler.validateFile(file));

        if (validFiles.length > 0) {
            UploadHandler.selectedFiles = validFiles;
            
            // Auto-start analysis
            App.startAnalysis(validFiles).finally(() => {
                // Wait for the browser to breathe before unlocking
                setTimeout(() => {
                    UploadHandler._isProcessing = false;
                    const fileInput = document.getElementById('file-input');
                    if (fileInput) fileInput.value = '';
                }, 500);
            });
        } else {
            UploadHandler._isProcessing = false;
        }
    },

    validateFile: (file) => {
        if (file.size > UploadHandler.maxSizeMB * 1024 * 1024) {
            Utils.showToast(`File too large: ${file.name}. Max ${UploadHandler.maxSizeMB}MB`, 'error');
            return false;
        }
        return true;
    },

    clearFiles: () => {
        UploadHandler.selectedFiles = [];
        const fileInput = document.getElementById('file-input');
        if (fileInput) fileInput.value = '';
    },

    uploadFiles: async () => {
        if (UploadHandler.selectedFiles.length === 0) return null;

        const formData = new FormData();
        const isMultiple = UploadHandler.selectedFiles.length > 1;
        const endpoint = isMultiple ? '/upload/multiple' : '/upload';

        if (isMultiple) {
            UploadHandler.selectedFiles.forEach(file => formData.append('files', file));
        } else {
            formData.append('file', UploadHandler.selectedFiles[0]);
        }

        const response = await fetch(`${Utils.API_URL}${endpoint}`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            let errorMsg = 'Upload failed';
            try {
                const errorData = await response.json();
                errorMsg = errorData.error || errorData.detail?.message || errorData.detail || errorMsg;
            } catch (e) {}
            throw new Error(errorMsg);
        }

        const data = await response.json();
        return data.job_id;
    }
};
