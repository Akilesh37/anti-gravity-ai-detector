// Anti-Gravity: Automated Deepfake Forensic & Control Framework
// Frontend Application for Media Analysis and Verification
const API_URL = 'http://localhost:5001';
let currentFile = null;

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    checkAPIHealth();
    setupEventListeners();
});

function setupEventListeners() {
    const fileInput = document.getElementById('fileInput');
    fileInput.addEventListener('change', handleFileSelect);

    // Drag and drop
    const uploadBox = document.querySelector('.upload-box');
    uploadBox.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadBox.classList.add('drag-over');
    });

    uploadBox.addEventListener('dragleave', () => {
        uploadBox.classList.remove('drag-over');
    });

    uploadBox.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadBox.classList.remove('drag-over');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });
}

async function checkAPIHealth() {
    const statusBadge = document.getElementById('apiStatus');
    try {
        const response = await fetch(`${API_URL}/health`);
        if (response.ok) {
            statusBadge.textContent = 'Online';
            statusBadge.className = 'status-badge online';
        } else {
            throw new Error('API not responding');
        }
    } catch (error) {
        statusBadge.textContent = 'Offline';
        statusBadge.className = 'status-badge offline';
        console.error('API health check failed:', error);
    }
}

function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) {
        handleFile(file);
    }
}

function handleFile(file) {
    // Validate file type - be more permissive
    const validTypes = [
        'video/mp4', 'video/avi', 'video/quicktime', 'video/x-msvideo',
        'image/jpeg', 'image/jpg', 'image/png', 'image/webp', 'image/gif'
    ];

    // Also check file extension as fallback
    const fileName = file.name.toLowerCase();
    const validExtensions = ['.mp4', '.avi', '.mov', '.jpg', '.jpeg', '.png', '.webp', '.gif'];
    const hasValidExtension = validExtensions.some(ext => fileName.endsWith(ext));

    if (!validTypes.includes(file.type) && !hasValidExtension) {
        showError('Invalid file type. Please upload a video (MP4, AVI, MOV) or image (JPG, PNG, WEBP, GIF).');
        return;
    }

    // Validate file size (100MB max)
    if (file.size > 100 * 1024 * 1024) {
        showError('File too large. Maximum size is 100MB.');
        return;
    }

    currentFile = file;
    document.getElementById('fileName').textContent = `Selected: ${file.name}`;

    // Auto-start analysis
    setTimeout(() => analyzeMedia(), 500);
}

async function analyzeMedia() {
    if (!currentFile) return;

    // Show analysis section
    showSection('analysisSection');

    const formData = new FormData();
    formData.append('file', currentFile);

    try {
        // Simulate progress
        simulateProgress();

        const response = await fetch(`${API_URL}/api/analyze`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error('Analysis failed');
        }

        const result = await response.json();

        if (result.success) {
            displayResults(result.data);
        } else {
            throw new Error(result.error || 'Unknown error');
        }

    } catch (error) {
        showError(error.message);
    }
}

function simulateProgress() {
    const progressBar = document.getElementById('progressBar');
    const progressText = document.getElementById('progressText');

    const steps = [
        { progress: 20, text: 'Extracting frames...' },
        { progress: 40, text: 'Analyzing frequency domain...' },
        { progress: 60, text: 'Detecting biological signals...' },
        { progress: 80, text: 'Running statistical analysis...' },
        { progress: 100, text: 'Finalizing results...' }
    ];

    let currentStep = 0;
    const interval = setInterval(() => {
        if (currentStep < steps.length) {
            progressBar.style.width = steps[currentStep].progress + '%';
            progressText.textContent = steps[currentStep].text;
            currentStep++;
        } else {
            clearInterval(interval);
        }
    }, 800);
}

function displayResults(data) {
    showSection('resultsSection');

    const score = data.score;
    const isDeepfake = data.is_deepfake;

    // Display score
    const scoreCircle = document.getElementById('scoreCircle');
    const scoreValue = document.getElementById('scoreValue');
    scoreValue.textContent = score;

    // Color code based on score
    if (score >= 75) {
        scoreCircle.className = 'score-circle authentic';
    } else if (score >= 50) {
        scoreCircle.className = 'score-circle uncertain';
    } else {
        scoreCircle.className = 'score-circle deepfake';
    }

    // Display verdict
    const verdict = document.getElementById('verdict');
    if (isDeepfake) {
        verdict.innerHTML = '<span class="verdict-icon">⚠️</span> LIKELY DEEPFAKE';
        verdict.className = 'verdict warning';
    } else {
        verdict.innerHTML = '<span class="verdict-icon">✅</span> LIKELY AUTHENTIC';
        verdict.className = 'verdict success';
    }

    // Display analysis details
    const analysis = data.analysis;
    document.getElementById('freqScore').textContent = (analysis.frequency_score * 100).toFixed(1) + '%';
    document.getElementById('bioScore').textContent = (analysis.biological_score * 100).toFixed(1) + '%';
    document.getElementById('statScore').textContent = (analysis.statistical_score * 100).toFixed(1) + '%';
    document.getElementById('confidence').textContent = data.confidence;
    document.getElementById('framesAnalyzed').textContent = data.frames_analyzed;
    document.getElementById('contentHash').textContent = data.content_hash.substring(0, 16) + '...';
    document.getElementById('contentHash').title = data.content_hash;

    // Animate score
    animateScore(score);
}

function animateScore(targetScore) {
    const scoreElement = document.getElementById('scoreValue');
    let currentScore = 0;
    const increment = targetScore / 50;

    const interval = setInterval(() => {
        currentScore += increment;
        if (currentScore >= targetScore) {
            currentScore = targetScore;
            clearInterval(interval);
        }
        scoreElement.textContent = Math.round(currentScore);
    }, 20);
}

function showError(message) {
    showSection('errorSection');
    document.getElementById('errorMessage').textContent = message;
}

function showSection(sectionId) {
    // Hide all sections
    const sections = ['uploadSection', 'analysisSection', 'resultsSection', 'errorSection'];
    sections.forEach(id => {
        document.getElementById(id).classList.add('hidden');
    });

    // Show target section
    document.getElementById(sectionId).classList.remove('hidden');
}

function resetApp() {
    currentFile = null;
    document.getElementById('fileName').textContent = '';
    document.getElementById('fileInput').value = '';
    showSection('uploadSection');
}

// Utility: Format hash for display
function formatHash(hash) {
    if (!hash) return '--';
    return `${hash.substring(0, 6)}...${hash.substring(hash.length - 6)}`;
}
