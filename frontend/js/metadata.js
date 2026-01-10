/**
 * MetaClean Pro - Metadata Renderer (Modern Redesign)
 */

const MetadataRenderer = {

    /**
     * Render analysis results
     */
    renderResults: (data) => {
        const container = document.getElementById('extractor-results');
        
        // Render Summary Card
        const privacy = data.overall_privacy || { score: 100, level: 'EXCELLENT' };
        const scoreColor = MetadataRenderer.getScoreColor(privacy.score);
        
        let html = `
            <div class="glass-card p-10 rounded-[2.5rem] border-t-8 mb-12" style="border-top-color: ${scoreColor}">
                <div class="flex flex-col lg:flex-row justify-between items-start lg:items-center gap-10">
                    <div class="flex-1">
                        <div class="flex flex-wrap items-center gap-3 mb-6">
                            <span class="px-4 py-1.5 rounded-xl text-[10px] font-black uppercase tracking-[0.2em] bg-slate-900 text-gray-400 border border-white/5">Analysis Result</span>
                            <span class="px-4 py-1.5 rounded-xl text-[10px] font-black uppercase tracking-[0.2em]" style="background: ${scoreColor}15; color: ${scoreColor}; border: 1px solid ${scoreColor}30">
                                PRIVACY STATUS: ${privacy.level}
                            </span>
                        </div>
                        <h3 class="text-4xl font-black text-white mb-4 tracking-tight">Privacy Health Score</h3>
                        <p class="text-gray-400 text-lg font-medium leading-relaxed max-w-xl">
                            Our deep analysis has assigned a safety rating based on metadata density and potential risk factors found in your files.
                        </p>
                    </div>
                    
                    <div class="flex flex-col sm:flex-row items-center gap-10 bg-black/20 p-8 rounded-[2rem] border border-white/5 w-full lg:w-auto">
                        <!-- Score Gauge -->
                        <div class="relative w-32 h-32">
                            <svg class="w-full h-full -rotate-90" viewBox="0 0 36 36">
                                <circle cx="18" cy="18" r="16" fill="none" class="stroke-slate-800" stroke-width="3" />
                                <circle cx="18" cy="18" r="16" fill="none" class="stroke-current transition-all duration-1000" style="color: ${scoreColor}" stroke-width="3" stroke-dasharray="${privacy.score}, 100" stroke-linecap="round" />
                            </svg>
                            <div class="absolute inset-0 flex flex-col items-center justify-center">
                                <span class="text-3xl font-black text-white leading-none">${privacy.score}</span>
                                <span class="text-[8px] font-black text-gray-500 uppercase tracking-widest mt-1">Health</span>
                            </div>
                        </div>

                        <div class="flex flex-col gap-4 w-full sm:w-auto">
                            <button onclick="MetadataRenderer.resetScanner()" class="flex items-center gap-4 p-4 bg-primary hover:bg-primary/90 rounded-2xl text-white transition-all group w-full">
                                <div class="w-10 h-10 rounded-xl bg-white/20 flex items-center justify-center">
                                    <i class="fas fa-plus text-sm"></i>
                                </div>
                                <span class="text-[10px] font-black uppercase tracking-widest">New Scan</span>
                            </button>
                            <div class="flex items-center gap-4 p-4 bg-slate-900 rounded-2xl border border-white/5 min-w-[160px]">
                                <div class="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center text-primary border border-primary/20">
                                    <i class="fas fa-files text-sm"></i>
                                </div>
                                <div>
                                    <div class="text-xl font-black text-white leading-none">${data.file_count}</div>
                                    <div class="text-[9px] text-gray-500 uppercase font-black tracking-widest mt-1">Total Files</div>
                                </div>
                            </div>
                            <button onclick="MetadataRenderer.exportResultsJSON()" class="flex items-center gap-4 p-4 bg-white/5 hover:bg-white/10 rounded-2xl border border-white/10 text-gray-400 hover:text-white transition-all group w-full">
                                <div class="w-10 h-10 rounded-xl bg-white/5 flex items-center justify-center group-hover:bg-primary/20 group-hover:text-primary transition-all">
                                    <i class="fas fa-file-export text-sm"></i>
                                </div>
                                <span class="text-[10px] font-black uppercase tracking-widest">Export Results</span>
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <div class="grid grid-cols-1 gap-8">
                ${data.results.map((result, index) => MetadataRenderer.renderFileCard(result, index)).join('')}
            </div>

            <div class="flex justify-center pt-16">
                <button onclick="App.switchView('remover')" class="btn-primary flex items-center gap-4 px-12 py-5 text-lg">
                    <span>Proceed to Scrubbing</span>
                    <i class="fas fa-arrow-right"></i>
                </button>
            </div>
        `;
        
        container.innerHTML = html;
        container.classList.remove('hidden');

        // Scroll to results
        container.scrollIntoView({ behavior: 'smooth' });
    },

    resetScanner: () => {
        const uploadZone = document.getElementById('upload-zone');
        const resultsContainer = document.getElementById('extractor-results');
        if (uploadZone) uploadZone.classList.remove('hidden');
        if (resultsContainer) {
            resultsContainer.classList.add('hidden');
            resultsContainer.innerHTML = '';
        }
        UploadHandler.clearFiles();
        window.scrollTo({ top: 0, behavior: 'smooth' });
    },

    renderFileCard: (result, index) => {
        const privacy = result.privacy_health || { score: 100, level: 'EXCELLENT', impact_areas: {} };
        const scoreColor = MetadataRenderer.getScoreColor(privacy.score);
        const icon = MetadataRenderer.getFileIcon(result.category);

        return `
            <div class="glass-card overflow-hidden rounded-[2rem] border border-white/5 hover:border-white/10 transition-all group shadow-2xl">
                <div class="p-8 flex flex-col sm:flex-row items-center justify-between gap-6 border-b border-white/5 bg-white/2">
                    <div class="flex items-center gap-6 w-full sm:w-auto">
                        <div class="w-16 h-16 rounded-2xl bg-slate-900 flex items-center justify-center text-2xl text-primary border border-white/5 shadow-inner group-hover:scale-110 transition-transform">
                            <i class="${icon}"></i>
                        </div>
                        <div class="flex-1 min-w-0">
                            <h4 class="text-xl font-black text-white truncate max-w-sm">${result.original_name}</h4>
                            <div class="flex items-center gap-3 mt-1">
                                <span class="text-[10px] text-gray-500 font-black uppercase tracking-widest">${result.category}</span>
                                <span class="text-gray-700">•</span>
                                <span class="text-[10px] text-gray-500 font-black uppercase tracking-widest">${Utils.formatBytes(result.size || 0)}</span>
                            </div>
                        </div>
                    </div>
                    <div class="flex items-center gap-8 w-full sm:w-auto justify-between sm:justify-end">
                        <div class="hidden md:flex gap-2">
                            ${Object.entries(privacy.impact_areas).map(([area, value]) => `
                                <div class="flex flex-col items-center gap-1">
                                    <div class="w-2.5 h-10 rounded-full bg-slate-800 relative overflow-hidden" title="${area}: ${value}% impact">
                                        <div class="absolute bottom-0 left-0 right-0 bg-primary/60 shadow-[0_0_10px_rgba(59,130,246,0.5)]" style="height: ${value}%"></div>
                                    </div>
                                    <span class="text-[6px] text-gray-600 font-black uppercase">${area.substring(0, 3)}</span>
                                </div>
                            `).join('')}
                        </div>
                        <div class="px-6 py-2.5 rounded-2xl text-[10px] font-black uppercase tracking-widest flex items-center gap-3 shadow-lg" style="background: ${scoreColor}15; color: ${scoreColor}; border: 1px solid ${scoreColor}30">
                            <div class="w-2.5 h-2.5 rounded-full animate-pulse shadow-[0_0_10px_currentcolor]" style="background: ${scoreColor}"></div>
                            Health: ${privacy.score}
                        </div>
                    </div>
                </div>
                
                <div class="p-8">
                    <div class="grid grid-cols-1 lg:grid-cols-2 gap-12">
                        <div>
                            <div class="flex items-center justify-between mb-6">
                                <h5 class="text-xs font-black text-gray-500 uppercase tracking-[0.2em]">Metadata Footprint</h5>
                                <div class="px-3 py-1 bg-white/5 rounded-lg text-[9px] font-mono text-gray-400 border border-white/5">
                                    ${Object.keys(result.metadata).length} indicators detected
                                </div>
                            </div>
                            <div class="space-y-3 max-h-[30rem] overflow-y-auto pr-4 custom-scrollbar">
                                ${MetadataRenderer.formatMetadata(result.metadata, index)}
                            </div>
                        </div>
                        <div>
                            <h5 class="text-xs font-black text-gray-500 uppercase tracking-[0.2em] mb-6">Privacy Risk Assessment</h5>
                            <div class="flex flex-col gap-4">
                                ${MetadataRenderer.formatConcerns(result.risk_assessment?.concerns)}
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    },

    formatMetadata: (metadata, fileIndex) => {
        if (!metadata || Object.keys(metadata).length === 0) {
            return `<div class="text-sm text-gray-600 italic font-medium p-4 bg-slate-900/40 rounded-2xl border border-white/5">No sensitive metadata detected.</div>`;
        }

        return Object.entries(metadata).map(([key, value]) => {
            if (key === 'file_info') return '';
            const isObject = typeof value === 'object' && value !== null;
            let valStr = isObject ? 'View Structured Object' : String(value);
            if (valStr.length > 50) valStr = valStr.substring(0, 50) + '...';

            const clickableClass = isObject ? 'cursor-pointer hover:bg-slate-800/80 hover:border-primary/40 transition-all group/item' : 'hover:bg-slate-800/20';
            const clickHandler = isObject ? `onclick="MetadataRenderer.showMetadataDetail(${fileIndex}, '${key.replace(/'/g, "\\'")}')"` : '';
            
            const rawValue = isObject ? JSON.stringify(value).replace(/'/g, "\\'") : String(value).replace(/'/g, "\\'");

            return `
                <div class="flex justify-between items-center p-3.5 bg-slate-900/60 rounded-xl border border-white/5 transition-all ${clickableClass}">
                    <div class="flex items-center gap-3" ${clickHandler}>
                        <div class="w-1.5 h-1.5 rounded-full ${isObject ? 'bg-primary animate-pulse' : 'bg-gray-700'}"></div>
                        <span class="text-[10px] font-black text-gray-500 uppercase tracking-widest">${Utils.formatKey(key)}</span>
                        ${isObject ? '<i class="fas fa-eye text-[10px] text-primary opacity-0 group-hover/item:opacity-100 transition-opacity"></i>' : ''}
                    </div>
                    <div class="flex items-center gap-4 overflow-hidden">
                        <span class="text-xs text-white font-black truncate ml-4 ${isObject ? 'text-primary' : ''}" title="${isObject ? 'Click to view details' : String(value)}" ${clickHandler}>
                            ${valStr}
                        </span>
                        <button onclick="MetadataRenderer.copyToClipboard('${rawValue}', this)" class="w-8 h-8 rounded-lg bg-white/5 flex items-center justify-center text-gray-600 hover:text-white hover:bg-white/10 transition-all" title="Copy to clipboard">
                            <i class="fas fa-copy text-[10px]"></i>
                        </button>
                    </div>
                </div>
            `;
        }).join('');
    },

    copyToClipboard: (text, btn) => {
        navigator.clipboard.writeText(text).then(() => {
            const icon = btn.querySelector('i');
            const originalClass = icon.className;
            icon.className = 'fas fa-check text-emerald-500 text-[10px]';
            Utils.showToast('Value copied to clipboard', 'success', 2000);
            setTimeout(() => {
                icon.className = originalClass;
            }, 2000);
        });
    },

    formatConcerns: (concerns) => {
        if (!concerns || concerns.length === 0) {
            return `
                <div class="p-6 bg-emerald-500/5 border border-emerald-500/20 rounded-2xl flex items-center gap-4">
                    <div class="w-12 h-12 bg-emerald-500/10 rounded-xl flex items-center justify-center text-emerald-500 border border-emerald-500/20">
                        <i class="fas fa-check-double text-xl"></i>
                    </div>
                    <div>
                        <div class="text-emerald-400 font-black text-sm uppercase tracking-widest">Safe Status</div>
                        <p class="text-xs text-emerald-200/60 font-medium mt-1">No significant privacy risks identified in this file.</p>
                    </div>
                </div>
            `;
        }

        return concerns.map(c => `
            <div class="p-6 bg-red-500/5 border border-red-500/20 rounded-2xl flex items-start gap-4 hover:bg-red-500/10 transition-all">
                <div class="w-12 h-12 bg-red-500/10 rounded-xl flex items-center justify-center text-red-500 border border-red-500/20 shrink-0">
                    <i class="fas fa-triangle-exclamation text-xl"></i>
                </div>
                <div>
                    <div class="text-red-400 font-black text-[10px] uppercase tracking-widest mb-1">Privacy Risk</div>
                    <p class="text-sm text-red-100/80 font-medium leading-relaxed">${c}</p>
                </div>
            </div>
        `).join('');
    },

    renderScrubbed: (data) => {
        const container = document.getElementById('remover-results');
        
        let html = `
            <div class="flex flex-col gap-4">
                ${data.results.map(result => {
                    const success = result.status === 'success';
                    return `
                        <div class="glass-card p-6 rounded-[1.5rem] flex items-center justify-between border-l-8 ${success ? 'border-emerald-500' : 'border-red-500'} bg-slate-900/40">
                            <div class="flex items-center gap-6">
                                <div class="w-14 h-14 rounded-2xl ${success ? 'bg-emerald-500/10 text-emerald-500 border-emerald-500/20' : 'bg-red-500/10 text-red-500 border-red-500/20'} border flex items-center justify-center text-xl">
                                    <i class="fas ${success ? 'fa-check-double' : 'fa-xmark'}"></i>
                                </div>
                                <div>
                                    <div class="text-lg font-black text-white mb-1">${result.original_name}</div>
                                    <div class="flex items-center gap-3">
                                        <span class="text-[10px] font-black uppercase tracking-widest ${success ? 'text-emerald-500' : 'text-red-500'}">
                                            ${success ? 'Sanitized Successfully' : 'Sanitization Failed'}
                                        </span>
                                        ${success ? `
                                            <span class="text-gray-700">•</span>
                                            <span class="text-[10px] text-gray-500 font-black uppercase tracking-widest">${Utils.formatBytes(result.clean_size)}</span>
                                        ` : `
                                            <span class="text-gray-700">•</span>
                                            <span class="text-[10px] text-red-400/60 font-black uppercase tracking-widest">${result.error}</span>
                                        `}
                                    </div>
                                </div>
                            </div>
                    ${success ? `
                                <button onclick="MetadataRenderer.downloadScrubbedFile('${result.original_name.replace(/'/g, "\\'")}', ${App.lastAnalysisResult?.results.findIndex(r => r.original_name === result.original_name)})" class="w-12 h-12 bg-primary/10 hover:bg-primary/20 text-primary rounded-2xl border border-primary/20 flex items-center justify-center transition-all shadow-lg shadow-primary/10" title="Save to Location">
                                    <i class="fas fa-download text-lg"></i>
                                </button>
                            ` : ''}
                        </div>
                    `;
                }).join('')}
            </div>
            
            <div class="mt-16 flex flex-wrap justify-center gap-6">
                <button onclick="App.downloadAllFiles()" class="btn-primary bg-emerald-500 shadow-emerald-500/20 hover:shadow-emerald-500/40 px-10 py-5 flex items-center gap-3">
                    <i class="fas fa-folder-arrow-down text-lg"></i>
                    <span>Save All to Folder</span>
                </button>
                <button onclick="App.downloadReport()" class="bg-white/5 hover:bg-white/10 text-white font-black py-5 px-10 rounded-2xl border border-white/10 transition-all flex items-center gap-3 uppercase text-xs tracking-widest">
                    <i class="fas fa-file-shield text-lg text-primary"></i>
                    <span>Security Report</span>
                </button>
            </div>
        `;
        
        container.innerHTML = html;
        container.classList.remove('hidden');
    },

    downloadScrubbedFile: async (fileName, fileIndex) => {
        try {
            Utils.showToast('Preparing download...');
            const response = await fetch(`${Utils.API_URL}/scrub/${App.currentJobId}/download?file_index=${fileIndex}`);
            if (!response.ok) throw new Error('Download failed');
            
            const blob = await response.blob();
            const cleanName = fileName.replace(/(\.[^.]+)$/, '_clean$1');
            await Utils.saveFileWithPicker(blob, cleanName, blob.type);
        } catch (error) {
            console.error('Download error:', error);
            Utils.showToast('Failed to download file.', 'error');
        }
    },

    getScoreColor: (score) => {
        if (score >= 90) return '#10b981'; // Excellent - Emerald
        if (score >= 70) return '#3b82f6'; // Good - Blue
        if (score >= 40) return '#f59e0b'; // Poor - Amber
        return '#ef4444'; // Critical - Red
    },

    exportResultsJSON: async () => {
        if (!App.lastAnalysisResult) {
            Utils.showToast('No analysis data available to export.', 'error');
            return;
        }
        
        try {
            const dataStr = JSON.stringify(App.lastAnalysisResult, null, 2);
            const blob = new Blob([dataStr], { type: 'application/json' });
            const suggestedName = `metaclean-analysis-${App.currentJobId}.json`;
            
            await Utils.saveFileWithPicker(blob, suggestedName, 'application/json');
        } catch (error) {
            console.error('Export error:', error);
            Utils.showToast('Failed to export analysis.', 'error');
        }
    },

    showMetadataDetail: (fileIndex, key) => {
        const result = App.lastAnalysisResult?.results[fileIndex];
        if (!result) return;

        const data = result.metadata[key];
        const title = `${Utils.formatKey(key)} Details`;
        
        let content = '';
        if (typeof data === 'object') {
            content = `
                <div class="bg-black/40 rounded-2xl p-6 font-mono text-xs text-primary/80 overflow-x-auto custom-scrollbar">
                    <pre class="whitespace-pre-wrap">${JSON.stringify(data, null, 4)}</pre>
                </div>
                <div class="mt-4 p-4 bg-slate-800/50 rounded-xl border border-white/5">
                    <div class="text-[10px] font-bold text-gray-500 uppercase mb-2">Technical Insight</div>
                    <p class="text-xs text-gray-400 leading-relaxed">
                        This section contains structured data extracted from the file. These fields often reveal hidden device parameters, 
                        GPS history, or software signatures used during creation.
                    </p>
                </div>
            `;
        } else {
            content = `<div class="text-white">${data}</div>`;
        }

        Utils.showModal(title, content);
    },

    getRiskColor: (level) => {
        switch (level) {
            case 'CRITICAL': return '#ef4444';
            case 'HIGH': return '#f97316';
            case 'MEDIUM': return '#f59e0b';
            case 'LOW': return '#3b82f6';
            default: return '#10b981';
        }
    },

    getFileIcon: (category) => {
        switch (category) {
            case 'image': return 'fas fa-image';
            case 'pdf': return 'fas fa-file-pdf';
            case 'office': return 'fas fa-file-word';
            default: return 'fas fa-file';
        }
    },

    countRisks: (results) => {
        return results.reduce((acc, curr) => acc + (curr.risk_assessment?.concerns?.length || 0), 0);
    }
};

Utils.formatKey = (key) => key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
