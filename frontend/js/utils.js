/**
 * MetaClean Pro - Utility Functions
 * Helper functions for formatting, validation, and API communication
 */

const Utils = {
    // =========================================================================
    // API CONFIGURATION
    // =========================================================================
    API_URL: '/api',

    // =========================================================================
    // FORMATTING
    // =========================================================================

    /**
     * Format bytes to human-readable string
     * @param {number} bytes - Size in bytes
     * @param {number} decimals - Number of decimal places
     * @returns {string} Formatted string (e.g., "1.5 MB")
     */
    formatBytes: (bytes, decimals = 2) => {
        if (bytes === 0) return '0 Bytes';

        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB', 'PB'];

        const i = Math.floor(Math.log(bytes) / Math.log(k));

        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    },

    /**
     * Format date string to relative time or locale string
     * @param {string} dateString - ISO date string
     * @returns {string} Formatted date
     */
    formatDate: (dateString) => {
        if (!dateString) return 'Unknown';
        const date = new Date(dateString);
        return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
    },

    /**
     * Truncate string with ellipsis
     * @param {string} str - String to truncate
     * @param {number} length - Max length
     * @returns {string} Truncated string
     */
    truncate: (str, length = 20) => {
        if (!str) return '';
        if (str.length <= length) return str;
        return str.substring(0, length) + '...';
    },

    // =========================================================================
    // UI HELPERS
    // =========================================================================

    /**
     * Show toast notification (Redesigned)
     */
    showToast: (message, type = 'info', duration = 4000) => {
        const container = document.getElementById('toast-container');
        if (!container) return;

        const toast = document.createElement('div');
        const icon = type === 'success' ? 'fa-check-circle' : type === 'error' ? 'fa-exclamation-circle' : 'fa-info-circle';
        const color = type === 'success' ? 'border-emerald-500 text-emerald-400' : type === 'error' ? 'border-red-500 text-red-400' : 'border-primary text-primary';

        toast.className = `glass-card p-4 rounded-xl border-l-4 ${color} shadow-2xl flex items-center gap-3 min-w-[300px] transform translate-x-10 opacity-0 transition-all duration-300`;
        toast.innerHTML = `
            <i class="fas ${icon} text-lg"></i>
            <span class="text-sm font-bold text-white">${message}</span>
        `;

        container.appendChild(toast);

        // Animate in
        setTimeout(() => {
            toast.classList.remove('translate-x-10', 'opacity-0');
        }, 100);

        // Remove after duration
        setTimeout(() => {
            toast.classList.add('translate-x-10', 'opacity-0');
            setTimeout(() => toast.remove(), 300);
        }, duration);
    },

    showModal: (title, content) => {
        const overlay = document.getElementById('modal-overlay');
        const modal = document.getElementById('modal-content');
        const body = document.getElementById('modal-body');
        const titleEl = document.getElementById('modal-title');
        
        if (!overlay || !modal || !body) return;

        titleEl.textContent = title;
        body.innerHTML = content;
        
        overlay.classList.add('active');
        
        // Modal content animation reset
        modal.style.opacity = '0';
        modal.style.transform = 'scale(0.95)';
        
        setTimeout(() => {
            modal.style.transition = 'all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1)';
            modal.style.opacity = '1';
            modal.style.transform = 'scale(1)';
        }, 50);
    },

    hideModal: () => {
        const overlay = document.getElementById('modal-overlay');
        const modal = document.getElementById('modal-content');
        
        if (!overlay || !modal) return;

        modal.style.opacity = '0';
        modal.style.transform = 'scale(0.95)';
        
        setTimeout(() => {
            overlay.classList.remove('active');
        }, 300);
    },

    /**
     * Modern Save File Picker (Requirement: Open explorer for location)
     * @param {Blob} blob - The file content
     * @param {string} suggestedName - Suggested filename
     * @param {string} mimeType - File mime type
     */
    saveFileWithPicker: async (blob, suggestedName, mimeType) => {
        try {
            // Check for File System Access API support
            if ('showSaveFilePicker' in window) {
                const handle = await window.showSaveFilePicker({
                    suggestedName: suggestedName,
                    types: [{
                        description: 'File',
                        accept: { [mimeType]: [`.${suggestedName.split('.').pop()}`] }
                    }]
                });
                const writable = await handle.createWritable();
                await writable.write(blob);
                await writable.close();
                Utils.showToast('File saved successfully.');
                return true;
            } else {
                // Fallback for non-supported browsers
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = suggestedName;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);
                Utils.showToast('Download started (default folder).');
                return true;
            }
        } catch (err) {
            if (err.name === 'AbortError') return false; // User cancelled
            console.error('Save error:', err);
            Utils.showToast('Failed to save file.', 'error');
            return false;
        }
    },

    /**
     * Modern Directory Picker (Requirement: Save multiple files without zipping)
     */
    saveFilesToDirectory: async (files) => {
        try {
            if (!('showDirectoryPicker' in window)) {
                throw new Error('Directory access not supported by this browser.');
            }

            const dirHandle = await window.showDirectoryPicker();
            let savedCount = 0;

            for (const file of files) {
                try {
                    const fileHandle = await dirHandle.getFileHandle(file.name, { create: true });
                    const writable = await fileHandle.createWritable();
                    await writable.write(file.blob);
                    await writable.close();
                    savedCount++;
                } catch (e) {
                    console.error(`Failed to save ${file.name}:`, e);
                }
            }

            Utils.showToast(`Saved ${savedCount} files to folder.`);
            return savedCount > 0;
        } catch (err) {
            if (err.name === 'AbortError') return false;
            console.error('Directory save error:', err);
            Utils.showToast(err.message || 'Failed to save to folder.', 'error');
            return false;
        }
    },

    // =========================================================================
    // API CALLS
    // =========================================================================

    /**
     * Generic API fetch wrapper
     * @param {string} endpoint - API endpoint
     * @param {object} options - Fetch options
     * @returns {Promise<any>} Response data
     */
    apiCall: async (endpoint, options = {}) => {
        try {
            const response = await fetch(`${Utils.API_URL}${endpoint}`, options);

            // Handle HTTP errors
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail?.message || errorData.detail?.error || `API Error: ${response.status}`);
            }

            // Handle empty responses
            if (response.status === 204) return null;

            return await response.json();
        } catch (error) {
            console.error('API Call Failed:', error);
            Utils.showToast(error.message, 'error');
            throw error;
        }
    }
};
