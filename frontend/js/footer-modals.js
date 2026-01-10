/**
 * Footer Modals Handler
 * Handles the functionality for showing modals when footer links are clicked
 */

document.addEventListener('DOMContentLoaded', () => {
    // Wait for the DOM to be fully loaded before setting up the modals
    setupFooterModals();
});

function setupFooterModals() {
    // Get all footer links that are not social links
    const footerLinks = document.querySelectorAll('footer a[href="#"]:not(.author-social-link)');
    
    footerLinks.forEach((link, index) => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            
            switch(index) {
                case 0: // Features
                    showFeaturesModal();
                    break;
                case 1: // Security
                    showSecurityModal();
                    break;
                case 2: // API Docs
                    showAPIDocsModal();
                    break;
                case 3: // Privacy
                    showPrivacyModal();
                    break;
                case 4: // Terms
                    showTermsModal();
                    break;
                case 5: // License
                    showLicenseModal();
                    break;
            }
        });
    });
}

function showFeaturesModal() {
    const content = `
        <div class="space-y-4">
            <div class="p-4 bg-primary/5 border border-primary/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">Core Features</h4>
                <ul class="text-sm text-gray-400 space-y-2 list-disc pl-4">
                    <li><strong>Metadata Analysis</strong>: Detects GPS, author info, device details, and version history</li>
                    <li><strong>Deep Scrubbing</strong>: Irreversibly removes metadata while preserving file content</li>
                    <li><strong>Privacy Reporting</strong>: Generates risk assessments and verification reports</li>
                    <li><strong>Batch Processing</strong>: Handle multiple files simultaneously</li>
                </ul>
            </div>
            
            <div class="p-4 bg-emerald-500/5 border border-emerald-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">Supported Formats</h4>
                <ul class="text-sm text-gray-400 space-y-2 list-disc pl-4">
                    <li><strong>Images</strong>: .jpg, .jpeg, .png, .tiff - EXIF, XMP, IPTC, GPS, Thumbnails</li>
                    <li><strong>Documents</strong>: .pdf - Author, Creator, Keywords, JS, Embedded Files</li>
                    <li><strong>Office</strong>: .docx, .xlsx, .pptx - Core Props, Comments, Revisions, Personal Info</li>
                </ul>
            </div>
            
            <div class="p-4 bg-amber-500/5 border border-amber-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">Advanced Features</h4>
                <ul class="text-sm text-gray-400 space-y-2 list-disc pl-4">
                    <li><strong>Steganography Detection</strong>: Identifies hidden data in images</li>
                    <li><strong>Threat Detection</strong>: Flags malicious JavaScript in PDFs</li>
                    <li><strong>Privacy Scoring</strong>: Generates risk assessments</li>
                </ul>
            </div>
        </div>
    `;
    
    Utils.showModal('Features', content);
}

function showSecurityModal() {
    const content = `
        <div class="space-y-4">
            <div class="p-4 bg-red-500/5 border border-red-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">Security Model</h4>
                <ul class="text-sm text-gray-400 space-y-2 list-disc pl-4">
                    <li><strong>Local Only</strong>: No data leaves the server</li>
                    <li><strong>Auto Cleanup</strong>: Files are deleted 1 hour after processing</li>
                    <li><strong>Sandboxing</strong>: File processing is isolated to prevent exploits</li>
                    <li><strong>Validation</strong>: Strict mime-type and magic-byte checking</li>
                </ul>
            </div>
            
            <div class="p-4 bg-blue-500/5 border border-blue-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">Data Handling</h4>
                <p class="text-sm text-gray-400">
                    Uploaded files are stored in temporary storage and cleaned up periodically. 
                    No data is transmitted to external servers, ensuring complete privacy.
                </p>
            </div>
            
            <div class="p-4 bg-amber-500/5 border border-amber-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">Vulnerability Reporting</h4>
                <p class="text-sm text-gray-400">
                    Please report vulnerabilities to the maintainers. We take security seriously 
                    and will address any issues promptly.
                </p>
            </div>
        </div>
    `;
    
    Utils.showModal('Security', content);
}

function showAPIDocsModal() {
    const content = `
        <div class="space-y-4">
            <div class="p-4 bg-indigo-500/5 border border-indigo-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">API Endpoints</h4>
                <div class="text-sm text-gray-400 space-y-3">
                    <div>
                        <h5 class="font-bold text-white mb-1">/upload</h5>
                        <p>Uploads a file for processing.</p>
                    </div>
                    <div>
                        <h5 class="font-bold text-white mb-1">/analyze</h5>
                        <p>Returns metadata for a file.</p>
                    </div>
                    <div>
                        <h5 class="font-bold text-white mb-1">/clean</h5>
                        <p>Removes metadata from a file.</p>
                    </div>
                </div>
            </div>
            
            <div class="p-4 bg-purple-500/5 border border-purple-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">API Usage</h4>
                <p class="text-sm text-gray-400">
                    All API endpoints require multipart form data for file uploads. 
                    Responses are returned in JSON format with detailed status information.
                </p>
            </div>
        </div>
    `;
    
    Utils.showModal('API Documentation', content);
}

function showPrivacyModal() {
    const content = `
        <div class="space-y-4">
            <div class="p-4 bg-blue-500/5 border border-blue-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">Privacy Policy</h4>
                <p class="text-sm text-gray-400 mb-3">
                    MetaClean Pro is built with privacy as the top priority. We do not collect, 
                    store, or transmit any personal information or file content.
                </p>
                
                <ul class="text-sm text-gray-400 space-y-2 list-disc pl-4">
                    <li>No personal data is collected from users</li>
                    <li>All file processing occurs locally in your environment</li>
                    <li>Files are automatically deleted after processing</li>
                    <li>No analytics, telemetry, or usage tracking</li>
                    <li>No cookies or persistent storage beyond essential functionality</li>
                </ul>
            </div>
            
            <div class="p-4 bg-emerald-500/5 border border-emerald-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">Data Processing</h4>
                <p class="text-sm text-gray-400">
                    When you upload files to MetaClean Pro, processing happens entirely on your 
                    local machine. Files are temporarily stored during processing and then 
                    automatically removed after completion.
                </p>
            </div>
        </div>
    `;
    
    Utils.showModal('Privacy Policy', content);
}

function showTermsModal() {
    const content = `
        <div class="space-y-4">
            <div class="p-4 bg-amber-500/5 border border-amber-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">Terms of Service</h4>
                <p class="text-sm text-gray-400 mb-3">
                    By using MetaClean Pro, you agree to the following terms and conditions:
                </p>
                
                <ul class="text-sm text-gray-400 space-y-2 list-disc pl-4">
                    <li>You are responsible for the files you upload and process</li>
                    <li>Use the software at your own risk</li>
                    <li>The software is provided as-is without warranty</li>
                    <li>We are not liable for any damages resulting from use</li>
                    <li>You acknowledge that the software may not catch all metadata</li>
                </ul>
            </div>
            
            <div class="p-4 bg-red-500/5 border border-red-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">Limitations</h4>
                <p class="text-sm text-gray-400">
                    While MetaClean Pro strives to remove all metadata, users should be aware 
                    that some metadata may remain in certain file types. Users should perform 
                    additional verification if absolute metadata removal is critical.
                </p>
            </div>
        </div>
    `;
    
    Utils.showModal('Terms of Service', content);
}

function showLicenseModal() {
    const content = `
        <div class="space-y-4">
            <div class="p-4 bg-green-500/5 border border-green-500/20 rounded-2xl">
                <h4 class="text-white font-bold mb-2">MIT License</h4>
                <p class="text-sm text-gray-400 mb-3">
                    MetaClean Pro is distributed under the MIT License. This means you are free to:
                </p>
                
                <ul class="text-sm text-gray-400 space-y-2 list-disc pl-4">
                    <li>Use the software for any purpose</li>
                    <li>Modify the software to suit your needs</li>
                    <li>Distribute copies of the software</li>
                    <li>Sell the software if you wish</li>
                </ul>
            </div>
            
            <div class="bg-black/40 rounded-2xl p-4 font-mono text-xs text-primary/80 overflow-x-auto">
                <pre>MIT License

Copyright (c) 2026 MetaClean Pro

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.</pre>
            </div>
        </div>
    `;
    
    Utils.showModal('License', content);
}