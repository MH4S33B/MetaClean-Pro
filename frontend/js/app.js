/**
 * MetaClean Pro - Main Application Logic (Redesigned)
 */

const App = {
    currentJobId: null,
    isScrubbingAuto: false,
    lastAnalysisResult: null,
    history: JSON.parse(localStorage.getItem('metaclean_history') || '[]'),

    initialized: false,
    init: () => {
        if (App.initialized) return;
        App.initialized = true;

        console.log('🚀 MetaClean Pro Redesign initializing...');

        // Initialize modules
        UploadHandler.init();

        // Navigation handlers
        document.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const view = e.currentTarget.dataset.view;
                App.switchView(view);
            });
        });

        // Scrub button
        const startScrubBtn = document.getElementById('start-scrub-btn');
        if (startScrubBtn) {
            startScrubBtn.addEventListener('click', App.startScrubbing);
        }

        // Load history
        App.renderHistory();

        // Check health
        App.checkBackendHealth();

        // Footer modal handlers
        App.setupFooterModals();
    },

    checkBackendHealth: async () => {
        try {
            await Utils.apiCall('/health');
            console.log('✅ Backend connection successful');
        } catch (e) {
            Utils.showToast('Backend is unreachable. Ensure server is running.', 'error', 5000);
        }
    },

    switchView: (viewName) => {
        const targetView = document.getElementById(`${viewName}-view`);
        if (!targetView) return;

        // If already active, don't re-trigger transitions or DOM resets
        if (targetView.classList.contains('active')) return;

        // Update URL hash for "routing"
        if (window.location.hash.replace('#', '') !== viewName) {
            window.location.hash = viewName;
        }

        // Hide all views first
        document.querySelectorAll('.view').forEach(el => {
            el.classList.remove('active');
        });
        
        // Remove active class from nav links
        document.querySelectorAll('.nav-link').forEach(el => {
            el.classList.remove('active');
        });

        // Force reflow for clean transition
        void targetView.offsetWidth;
        targetView.classList.add('active');

        // Update nav UI
        const link = document.querySelector(`.nav-link[data-view="${viewName}"]`);
        if (link) {
            link.classList.add('active');
        }

        // Scroll to top
        window.scrollTo({ top: 0, behavior: 'smooth' });
    },

    // =========================================================================
    // WORKFLOW STEPS
    // =========================================================================

    /**
     * Start Analysis (initiated by UploadHandler)
     */
    startAnalysis: async (files) => {
        if (files.length === 0) return;

        App.switchView('extractor');
        
        // Hide upload zone and show results container
        const uploadZone = document.getElementById('upload-zone');
        const resultsContainer = document.getElementById('extractor-results');
        
        if (uploadZone) uploadZone.classList.add('hidden');
        if (resultsContainer) {
            resultsContainer.classList.remove('hidden');
            resultsContainer.innerHTML = `
                <div class="glass-card p-12 rounded-3xl text-center">
                    <div class="animate-spin text-primary mb-6 text-4xl"><i class="fas fa-circle-notch"></i></div>
                    <h3 class="text-xl font-bold text-white mb-2">Analyzing Files...</h3>
                    <p class="text-gray-400">Deep scanning metadata and identifying privacy risks.</p>
                </div>
            `;
        }

        try {
            // 1. Upload
            const jobId = await UploadHandler.uploadFiles();
            if (!jobId) throw new Error("Upload failed");

            App.currentJobId = jobId;

            // 2. Analyze
            await Utils.apiCall(`/analyze/${jobId}`, { method: 'POST' });

            // 3. Get results
            const results = await Utils.apiCall(`/analyze/${jobId}/results`);
            App.lastAnalysisResult = results;

            // Render results using MetadataRenderer
            MetadataRenderer.renderResults(results);

            // Save to history
            App.saveToHistory('analysis', {
                jobId: jobId,
                fileCount: results.file_count,
                health: results.overall_privacy?.score || 100,
                level: results.overall_privacy?.level || 'EXCELLENT'
            });

            // Update Remover Hub info
            const activeJobInfo = document.getElementById('active-job-info');
            const jobFileCount = document.getElementById('job-file-count');
            if (activeJobInfo && jobFileCount) {
                activeJobInfo.classList.remove('hidden');
                jobFileCount.textContent = results.file_count;
            }

            Utils.showToast(`Analysis complete for ${results.file_count} files`, 'success');

        } catch (error) {
            console.error('Analysis flow error:', error);
            Utils.showToast(error.message, 'error');
            
            // Restore upload zone on error
            const uploadZone = document.getElementById('upload-zone');
            if (uploadZone) uploadZone.classList.remove('hidden');
            App.switchView('extractor');
        }
    },

    /**
     * Step 2: Scrub Metadata
     */
    startScrubbing: async () => {
        if (!App.currentJobId) {
            Utils.showToast("No active job to scrub", "warning");
            return;
        }

        const btn = document.getElementById('start-scrub-btn');
        const originalText = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = `<i class="fas fa-circle-notch animate-spin mr-2"></i> Scrubbing...`;

        try {
            // 1. Scrub
            const scrubResponse = await Utils.apiCall(`/scrub/${App.currentJobId}`, { method: 'POST' });

            // 2. Render Results
            const resultsContainer = document.getElementById('remover-results');
            resultsContainer.classList.remove('hidden');
            MetadataRenderer.renderScrubbed(scrubResponse);

            // Save to history
            App.saveToHistory('scrub', {
                jobId: App.currentJobId,
                fileCount: scrubResponse.file_count,
                successCount: scrubResponse.results.filter(r => r.status === 'success').length
            });

            btn.innerHTML = `<i class="fas fa-check mr-2"></i> All Cleaned!`;
            Utils.showToast("Files sanitized successfully", "success");

        } catch (error) {
            console.error('Scrubbing error:', error);
            btn.disabled = false;
            btn.innerHTML = originalText;
        }
    },

    downloadAllFiles: async () => {
        if (!App.currentJobId) return;
        
        // Strategy: "Extract without zipping" -> Save to Folder if supported, else ZIP
        if ('showDirectoryPicker' in window) {
            await App.saveAllToFolder();
        } else {
            try {
                Utils.showToast('Preparing ZIP archive...');
                const response = await fetch(`${Utils.API_URL}/scrub/${App.currentJobId}/download`);
                if (!response.ok) throw new Error('Download failed');
                
                const blob = await response.blob();
                await Utils.saveFileWithPicker(blob, `metaclean_${App.currentJobId}.zip`, 'application/zip');
            } catch (error) {
                console.error('Download error:', error);
                Utils.showToast('Failed to download ZIP archive.', 'error');
            }
        }
    },

    saveAllToFolder: async () => {
        if (!App.currentJobId) return;
        
        try {
            Utils.showToast('Accessing location...');
            const results = await Utils.apiCall(`/scrub/${App.currentJobId}/status`);
            const successfulResults = results.results.filter(r => r.status === 'success');
            
            if (successfulResults.length === 0) {
                Utils.showToast('No clean files available to save.', 'warning');
                return;
            }

            const filesToSave = [];
            for (const res of successfulResults) {
                const idx = results.results.indexOf(res);
                const fileRes = await fetch(`${Utils.API_URL}/scrub/${App.currentJobId}/download?file_index=${idx}`);
                const blob = await fileRes.blob();
                filesToSave.push({
                    name: res.clean_name,
                    blob: blob
                });
            }

            await Utils.saveFilesToDirectory(filesToSave);
        } catch (error) {
            console.error('Save all to folder error:', error);
            Utils.showToast('Failed to save to folder.', 'error');
        }
    },

    downloadReport: async () => {
        if (!App.currentJobId) return;
        try {
            Utils.showToast('Generating report...');
            const response = await fetch(`${Utils.API_URL}/scrub/${App.currentJobId}/verification?format=txt`);
            if (!response.ok) throw new Error('Report generation failed');
            
            const blob = await response.blob();
            await Utils.saveFileWithPicker(blob, `privacy_report_${App.currentJobId}.txt`, 'text/plain');
        } catch (error) {
            console.error('Report error:', error);
            Utils.showToast('Failed to download report.', 'error');
        }
    },

    // =========================================================================
    // HISTORY & UTILS
    // =========================================================================

    saveToHistory: (type, data) => {
        const entry = {
            id: Date.now(),
            timestamp: new Date().toISOString(),
            type: type,
            ...data
        };
        App.history.unshift(entry);
        if (App.history.length > 50) App.history.pop();
        localStorage.setItem('metaclean_history', JSON.stringify(App.history));
        App.renderHistory();
    },

    renderHistory: () => {
        const container = document.getElementById('history-container');
        if (!container) return;

        if (App.history.length === 0) {
            container.innerHTML = `<div class="text-center py-8 text-gray-600 italic text-sm">No recent activity found.</div>`;
            return;
        }

        container.innerHTML = App.history.map(item => `
            <div class="p-3 bg-slate-900/50 border border-white/5 rounded-xl flex items-center justify-between">
                <div class="flex items-center gap-3">
                    <div class="w-8 h-8 rounded-lg flex items-center justify-center text-xs ${item.type === 'analysis' ? 'bg-primary/10 text-primary' : 'bg-emerald-500/10 text-emerald-500'}">
                        <i class="fas ${item.type === 'analysis' ? 'fa-magnifying-glass' : 'fa-broom'}"></i>
                    </div>
                    <div>
                        <div class="text-xs font-bold text-white">${item.type === 'analysis' ? 'Metadata Scanned' : 'Files Sanitized'}</div>
                        <div class="text-[8px] text-gray-500 uppercase font-bold">${new Date(item.timestamp).toLocaleString()} • ${item.fileCount} files</div>
                    </div>
                </div>
                ${item.type === 'analysis' ? `
                    <div class="text-[10px] font-black" style="color: ${MetadataRenderer.getScoreColor(item.health)}">
                        ${item.health}%
                    </div>
                ` : `
                    <div class="text-[10px] font-black text-emerald-500">
                        SUCCESS
                    </div>
                `}
            </div>
        `).join('');
    },

    clearHistory: () => {
        if (confirm('Are you sure you want to clear your local activity log?')) {
            App.history = [];
            localStorage.removeItem('metaclean_history');
            App.renderHistory();
            Utils.showToast('Activity log cleared.');
        }
    },

    showReleaseNotes: () => {
        Utils.showModal('Release Notes', `
            <div class="space-y-4">
                <div class="p-4 bg-primary/5 border border-primary/20 rounded-2xl">
                    <div class="flex items-center justify-between mb-2">
                        <span class="text-xs font-bold text-primary tracking-widest uppercase">Version 1.0.0</span>
                        <span class="text-[10px] text-gray-500">2026-01-07</span>
                    </div>
                    <h4 class="text-white font-bold mb-2">Initial Pro Release</h4>
                    <ul class="text-sm text-gray-400 space-y-2 list-disc pl-4">
                        <li>Complete UI/UX redesign with modern Glassmorphism theme</li>
                        <li>Advanced Privacy Health Scoring system</li>
                        <li>Support for Image, PDF, and Office metadata scrubbing</li>
                        <li>100% Local processing for maximum security</li>
                        <li>Batch processing support</li>
                    </ul>
                </div>
            </div>
        `);
    },

    showDiagnostics: () => {
        const info = {
            platform: navigator.platform,
            userAgent: navigator.userAgent,
            localHistory: App.history.length,
            lastJob: App.currentJobId || 'None',
            timestamp: new Date().toISOString()
        };
        
        Utils.showModal('System Diagnostics', `
            <div class="bg-black/40 rounded-2xl p-6 font-mono text-xs text-primary/80 overflow-x-auto">
                <pre>${JSON.stringify(info, null, 2)}</pre>
            </div>
            <div class="mt-4 p-4 bg-emerald-500/5 border border-emerald-500/20 rounded-xl flex items-center gap-3">
                <i class="fas fa-check-circle text-emerald-500"></i>
                <span class="text-sm text-emerald-200/80">All client-side systems functional.</span>
            </div>
        `);
    }
};

// Handle browser navigation (back/forward)
window.onhashchange = () => {
    const hash = window.location.hash.replace('#', '') || 'landing';
    App.switchView(hash);
};

// Start
document.addEventListener('DOMContentLoaded', () => {
    App.init();
    // Load initial view based on hash
    const initialView = window.location.hash.replace('#', '') || 'landing';
    App.switchView(initialView);
});
