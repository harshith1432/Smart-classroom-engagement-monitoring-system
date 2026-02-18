// Smart Classroom Dashboard JavaScript
// Handles real-time updates, API calls, and user interactions

// Global state
let currentSessionId = null;
let updateInterval = null;
let sessionStartTime = null;
let engagementChart = null;
let allStudents = [];

// API Base URL
const API_BASE = window.location.origin;

// Initialize dashboard
document.addEventListener('DOMContentLoaded', () => {
    console.log('📊 Dashboard initializing...');
    initializeControls();
    initializeChart();
    initializeStudentManagement();
    // checkActiveSession(); // Commented out - sessions now only start manually
    loadStudents();
});

// ========================
// SESSION CONTROLS
// ========================

function initializeControls() {
    const startBtn = document.getElementById('startBtn');
    const endBtn = document.getElementById('endBtn');

    startBtn.addEventListener('click', startSession);
    endBtn.addEventListener('click', endSession);

    // Search and filter
    document.getElementById('searchInput').addEventListener('input', filterStudents);
    document.getElementById('statusFilter').addEventListener('change', filterStudents);
}

async function startSession() {
    const className = document.getElementById('className').value.trim();
    const subject = document.getElementById('subject').value.trim();

    if (!className) {
        showAlert('Please enter a class name');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/sessions/start`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ class_name: className, subject: subject })
        });

        const data = await response.json();

        if (response.ok) {
            currentSessionId = data.session_id;
            sessionStartTime = Date.now();
            document.getElementById('sessionStatus').textContent = '● Session Active';
            document.getElementById('sessionStatus').className = 'status-active';
            document.getElementById('startBtn').disabled = true;
            document.getElementById('endBtn').disabled = false;
            document.getElementById('viewCameraBtn').disabled = false; // Enable View Camera button

            // Start real-time updates
            startRealtimeUpdates();
            showAlert(`Session started for ${className}`, 'success');
        } else {
            showAlert(data.error || 'Failed to start session');
        }
    } catch (error) {
        console.error('Error starting session:', error);
        showAlert('Failed to connect to server');
    }
}

async function endSession() {
    if (!currentSessionId) return;

    if (!confirm('Are you sure you want to end this session?')) return;

    try {
        const response = await fetch(`${API_BASE}/api/sessions/${currentSessionId}/end`, {
            method: 'POST'
        });

        if (response.ok) {
            stopRealtimeUpdates();
            currentSessionId = null;
            sessionStartTime = null;

            document.getElementById('sessionStatus').textContent = '● Session Ended';
            document.getElementById('sessionStatus').className = 'status-inactive';
            document.getElementById('startBtn').disabled = false;
            document.getElementById('endBtn').disabled = true;
            document.getElementById('viewCameraBtn').disabled = true; // Disable View Camera button

            // Hide camera container
            document.getElementById('cameraPreviewContainer').style.display = 'none';

            showAlert('Session ended successfully', 'success');
        }
    } catch (error) {
        console.error('Error ending session:', error);
        showAlert('Failed to end session');
    }
}

async function checkActiveSession() {
    try {
        const response = await fetch(`${API_BASE}/api/sessions/active`);

        if (response.ok) {
            const session = await response.json();
            currentSessionId = session.id;
            sessionStartTime = new Date(session.start_time).getTime();

            document.getElementById('className').value = session.class_name;
            document.getElementById('subject').value = session.subject || '';
            document.getElementById('sessionStatus').textContent = '● Session Active';
            document.getElementById('sessionStatus').className = 'status-active';
            document.getElementById('startBtn').disabled = true;
            document.getElementById('endBtn').disabled = false;

            startRealtimeUpdates();
            console.log('✅ Resumed active session:', session.id);
        }
    } catch (error) {
        console.log('No active session found');
    }
}

// ========================
// REAL-TIME UPDATES
// ========================

function startRealtimeUpdates() {
    console.log('▶️ Starting real-time updates');
    updateDashboard(); // Initial update
    updateInterval = setInterval(updateDashboard, 5000); // Update every 5 seconds
    setInterval(updateSessionDuration, 1000); // Update duration every second
}

function stopRealtimeUpdates() {
    console.log('⏹️ Stopping real-time updates');
    if (updateInterval) {
        clearInterval(updateInterval);
        updateInterval = null;
    }
}

async function updateDashboard() {
    try {
        const response = await fetch(`${API_BASE}/api/dashboard/live`);

        if (!response.ok) {
            console.error('Failed to fetch dashboard data');
            return;
        }

        const data = await response.json();

        // Update statistics
        document.getElementById('totalCount').textContent = data.total_students;
        document.getElementById('presentCount').textContent = data.present_students;
        document.getElementById('attentiveCount').textContent = data.attentive_count;
        document.getElementById('distractedCount').textContent = data.distracted_count;
        document.getElementById('sleepyCount').textContent = data.sleepy_count;
        document.getElementById('avgEngagement').textContent = data.avg_engagement;

        // Store students for filtering
        allStudents = data.students || [];

        // Update table
        updateStudentTable(allStudents);

        // Update chart
        updateEngagementChart(data.avg_engagement);

        // Update timestamp
        document.getElementById('lastUpdate').textContent = new Date().toLocaleTimeString();

        // Check for alerts
        checkAlerts(data);

    } catch (error) {
        console.error('Error updating dashboard:', error);
    }
}

function updateSessionDuration() {
    if (!sessionStartTime) return;

    const elapsed = Math.floor((Date.now() - sessionStartTime) / 1000);
    const hours = Math.floor(elapsed / 3600);
    const minutes = Math.floor((elapsed % 3600) / 60);
    const seconds = elapsed % 60;

    document.getElementById('sessionDuration').textContent =
        `Duration: ${hours}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
}

// ========================
// STUDENT TABLE
// ========================

function updateStudentTable(students) {
    const tbody = document.getElementById('studentTableBody');

    if (students.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="no-data">No students registered for this class</td></tr>';
        return;
    }

    tbody.innerHTML = students.map(student => `
        <tr>
            <td><strong>${escapeHtml(student.name)}</strong></td>
            <td>
                <span class="badge ${student.present ? 'badge-present' : 'badge-absent'}">
                    ${student.present ? '✓ Present' : '✗ Absent'}
                </span>
            </td>
            <td>
                <span class="badge badge-${getAttentionClass(student.attention_status)}">
                    ${getAttentionIcon(student.attention_status)} ${formatStatus(student.attention_status)}
                </span>
            </td>
            <td>${formatTime(student.active_time)}</td>
            <td>
                <div class="engagement-bar">
                    <div class="engagement-fill" style="width: ${student.engagement_score}%"></div>
                </div>
                <span style="font-weight: bold">${student.engagement_score.toFixed(1)}%</span>
            </td>
            <td>${student.sleep_events}</td>
            <td>${student.distraction_count}</td>
        </tr>
    `).join('');
}

function filterStudents() {
    const searchTerm = document.getElementById('searchInput').value.toLowerCase();
    const statusFilter = document.getElementById('statusFilter').value;

    let filtered = allStudents.filter(student => {
        // Search filter
        const matchesSearch = student.name.toLowerCase().includes(searchTerm);

        // Status filter
        let matchesStatus = true;
        if (statusFilter === 'present') matchesStatus = student.present;
        else if (statusFilter === 'attentive') matchesStatus = student.attention_status === 'attentive';
        else if (statusFilter === 'distracted') matchesStatus = student.is_distracted;
        else if (statusFilter === 'sleepy') matchesStatus = student.is_drowsy;

        return matchesSearch && matchesStatus;
    });

    updateStudentTable(filtered);
}

// ========================
// ENGAGEMENT CHART
// ========================

function initializeChart() {
    const ctx = document.getElementById('engagementChart').getContext('2d');

    engagementChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Class Engagement %',
                data: [],
                borderColor: '#6366f1',
                backgroundColor: 'rgba(99, 102, 241, 0.1)',
                borderWidth: 3,
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                        callback: function (value) {
                            return value + '%';
                        }
                    }
                }
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            }
        }
    });
}

function updateEngagementChart(engagement) {
    if (!engagementChart) return;

    const now = new Date().toLocaleTimeString();

    engagementChart.data.labels.push(now);
    engagementChart.data.datasets[0].data.push(engagement);

    // Keep only last 20 data points
    if (engagementChart.data.labels.length > 20) {
        engagementChart.data.labels.shift();
        engagementChart.data.datasets[0].data.shift();
    }

    engagementChart.update();
}

// ========================
// ALERTS
// ========================

function checkAlerts(data) {
    const alertBox = document.getElementById('alertBox');

    if (data.sleepy_count > 3) {
        showAlert(`⚠️ Alert: ${data.sleepy_count} students appear sleepy!`, 'warning', true);
    } else if (data.distracted_count > 5) {
        showAlert(`⚠️ Alert: ${data.distracted_count} students are distracted!`, 'warning', true);
    } else if (data.avg_engagement < 50) {
        showAlert(`📉 Alert: Low class engagement (${data.avg_engagement.toFixed(1)}%)`, 'warning', true);
    } else {
        alertBox.style.display = 'none';
    }
}

function showAlert(message, type = 'danger', persistent = false) {
    const alertBox = document.getElementById('alertBox');
    alertBox.textContent = message;
    alertBox.style.display = 'block';
    alertBox.style.background = type === 'success' ? '#10b981' :
        type === 'warning' ? '#f59e0b' : '#ef4444';

    if (!persistent) {
        setTimeout(() => {
            alertBox.style.display = 'none';
        }, 5000);
    }
}

// ========================
// UTILITY FUNCTIONS
// ========================

function formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}m ${secs}s`;
}

function formatStatus(status) {
    return status.charAt(0).toUpperCase() + status.slice(1).replace('_', ' ');
}

function getAttentionClass(status) {
    const map = {
        'attentive': 'attentive',
        'distracted': 'distracted',
        'sleepy': 'sleepy',
        'looking_away': 'looking-away'
    };
    return map[status] || 'looking-away';
}

function getAttentionIcon(status) {
    const icons = {
        'attentive': '✓',
        'distracted': '👀',
        'sleepy': '😴',
        'looking_away': '↔️'
    };
    return icons[status] || '?';
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ========================
// STUDENT MANAGEMENT
// ========================

let webcamStream = null;
let capturedPhotoBase64 = null;

function initializeStudentManagement() {
    const modal = document.getElementById('studentModal');
    const addBtn = document.getElementById('addStudentBtn');
    const closeBtn = document.querySelector('.close');
    const cancelBtn = document.getElementById('cancelBtn');
    const captureBtn = document.getElementById('captureBtn');
    const uploadBtn = document.getElementById('uploadBtn');
    const snapBtn = document.getElementById('snapBtn');
    const retakeBtn = document.getElementById('retakeBtn');
    const cancelCameraBtn = document.getElementById('cancelCameraBtn');
    const form = document.getElementById('studentForm');

    // Open modal
    addBtn.addEventListener('click', () => {
        modal.style.display = 'block';
        resetForm();
    });

    // Close modal
    closeBtn.addEventListener('click', closeModal);
    cancelBtn.addEventListener('click', closeModal);

    window.addEventListener('click', (e) => {
        if (e.target === modal) closeModal();
    });

    // Webcam capture
    captureBtn.addEventListener('click', openWebcam);
    cancelCameraBtn.addEventListener('click', stopWebcam);
    snapBtn.addEventListener('click', capturePhoto);
    retakeBtn.addEventListener('click', () => {
        document.getElementById('previewContainer').style.display = 'none';
        document.querySelector('.photo-options').style.display = 'flex';
        capturedPhotoBase64 = null;
    });

    // Photo upload
    uploadBtn.addEventListener('click', () => {
        document.getElementById('photoUpload').click();
    });

    document.getElementById('photoUpload').addEventListener('change', handlePhotoUpload);

    // Form submission
    form.addEventListener('submit', handleStudentRegistration);
}

async function openWebcam() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            video: { width: 640, height: 480 }
        });

        webcamStream = stream;
        const video = document.getElementById('webcam');
        video.srcObject = stream;

        document.querySelector('.photo-options').style.display = 'none';
        document.getElementById('videoContainer').style.display = 'block';

    } catch (error) {
        console.error('Error accessing webcam:', error);
        showFormMessage('Failed to access webcam. Please check permissions.', 'error');
    }
}

function stopWebcam() {
    if (webcamStream) {
        webcamStream.getTracks().forEach(track => track.stop());
        webcamStream = null;
    }

    document.getElementById('videoContainer').style.display = 'none';
    document.querySelector('.photo-options').style.display = 'flex';
}

function capturePhoto() {
    const video = document.getElementById('webcam');
    const canvas = document.getElementById('photoCanvas');
    const preview = document.getElementById('photoPreview');

    // Set canvas size to match video
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    // Draw video frame to canvas
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0);

    // Convert to base64
    capturedPhotoBase64 = canvas.toDataURL('image/jpeg', 0.9);

    // Show preview
    preview.src = capturedPhotoBase64;

    // Stop webcam
    stopWebcam();

    // Show preview container
    document.getElementById('previewContainer').style.display = 'block';

    showFormMessage('Photo captured! Click "Register Student" to save.', 'success');
}

function handlePhotoUpload(event) {
    const file = event.target.files[0];

    if (!file) return;

    // Validate file type
    if (!file.type.startsWith('image/')) {
        showFormMessage('Please upload an image file.', 'error');
        return;
    }

    // Read file as base64
    const reader = new FileReader();

    reader.onload = (e) => {
        capturedPhotoBase64 = e.target.result;

        // Show preview
        const preview = document.getElementById('photoPreview');
        preview.src = capturedPhotoBase64;

        document.querySelector('.photo-options').style.display = 'none';
        document.getElementById('previewContainer').style.display = 'block';

        showFormMessage('Photo uploaded! Click "Register Student" to save.', 'success');
    };

    reader.readAsDataURL(file);
}

async function handleStudentRegistration(e) {
    e.preventDefault();

    const name = document.getElementById('studentName').value.trim();
    const rollNumber = document.getElementById('rollNumber').value.trim();
    const studentClass = document.getElementById('studentClass').value.trim();

    if (!capturedPhotoBase64) {
        showFormMessage('Please capture or upload a photo.', 'error');
        return;
    }

    showFormMessage('Registering student...', 'info');
    document.getElementById('submitBtn').disabled = true;

    try {
        const response = await fetch(`${API_BASE}/api/students/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name: name,
                roll_number: rollNumber,
                class: studentClass,
                photo: capturedPhotoBase64
            })
        });

        const data = await response.json();

        if (response.ok) {
            showFormMessage(`✅ ${data.message}`, 'success');

            setTimeout(() => {
                closeModal();
                loadStudents(); // Refresh student list
            }, 1500);
        } else {
            showFormMessage(`❌ ${data.error}`, 'error');
        }
    } catch (error) {
        console.error('Registration error:', error);
        showFormMessage('Failed to register student. Please try again.', 'error');
    } finally {
        document.getElementById('submitBtn').disabled = false;
    }
}

function showFormMessage(message, type) {
    const messageDiv = document.getElementById('formMessage');
    messageDiv.textContent = message;
    messageDiv.className = `form-message ${type}`;
}

function resetForm() {
    document.getElementById('studentForm').reset();
    document.getElementById('formMessage').className = 'form-message';
    document.querySelector('.photo-options').style.display = 'flex';
    document.getElementById('videoContainer').style.display = 'none';
    document.getElementById('previewContainer').style.display = 'none';
    capturedPhotoBase64 = null;

    if (webcamStream) {
        webcamStream.getTracks().forEach(track => track.stop());
        webcamStream = null;
    }
}

function closeModal() {
    resetForm();
    document.getElementById('studentModal').style.display = 'none';
}

async function loadStudents() {
    try {
        const response = await fetch(`${API_BASE}/api/students`);

        if (response.ok) {
            const students = await response.json();
            displayStudents(students);
        }
    } catch (error) {
        console.error('Error loading students:', error);
    }
}

function displayStudents(students) {
    const container = document.getElementById('studentsList');

    if (students.length === 0) {
        container.innerHTML = '<p style="color: #64748b; font-style: italic;">No students registered yet. Click "Add New Student" to get started.</p>';
        return;
    }

    container.innerHTML = students.slice(0, 10).map(student => `
        <div class="student-card-mini">
            <span style="font-weight: 600;">${escapeHtml(student.name)}</span>
            <span class="badge badge-present">${escapeHtml(student.roll_number)}</span>
        </div>
    `).join('');

    if (students.length > 10) {
        container.innerHTML += `<p style="color: #64748b; font-size: 0.9rem;">+${students.length - 10} more students</p>`;
    }
}

// ========================
// CAMERA PREVIEW
// ========================

let cameraPreviewInterval = null;

function startCameraPreview() {
    const canvas = document.getElementById('cameraCanvas');
    const ctx = canvas.getContext('2d');

    // Set canvas size
    canvas.width = 640;
    canvas.height = 480;

    // Draw placeholder
    ctx.fillStyle = '#1e293b';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = '#ffffff';
    ctx.font = '20px Arial';
    ctx.textAlign = 'center';
    ctx.fillText('Camera processing in background...', canvas.width / 2, canvas.height / 2);
    ctx.font = '16px Arial';
    ctx.fillText('Watch the dashboard stats update in real-time!', canvas.width / 2, canvas.height / 2 + 30);

    console.log('📹 Camera preview started (processing in background)');
}


function toggleCameraView() {
    const container = document.getElementById('cameraPreviewContainer');
    const toggleText = document.getElementById('cameraToggleText');
    const cameraPreview = container.querySelector('.camera-preview');

    if (cameraPreview.style.display === 'none') {
        cameraPreview.style.display = 'block';
        toggleText.textContent = 'Hide Camera';
    } else {
        cameraPreview.style.display = 'none';
        toggleText.textContent = 'Show Camera';
    }
}

function stopCameraPreview() {
    if (cameraPreviewInterval) {
        clearInterval(cameraPreviewInterval);
        cameraPreviewInterval = null;
    }
    document.getElementById('cameraPreviewContainer').style.display = 'none';
}

// Toggle camera container visibility (called from View Camera button)
function toggleCameraContainer() {
    const container = document.getElementById('cameraPreviewContainer');
    const btn = document.getElementById('viewCameraBtn');
    const cameraFeed = document.getElementById('cameraFeed');

    if (container.style.display === 'none') {
        container.style.display = 'block';
        btn.textContent = '🙈 Hide Camera';

        // Start optimized MJPEG stream
        cameraFeed.src = '/api/video_feed?' + new Date().getTime(); // Add timestamp to prevent caching
    } else {
        container.style.display = 'none';
        btn.textContent = '📹 View Camera';

        // Stop stream
        cameraFeed.src = '';
    }
}

// ========================
// WEBRTC VIDEO STREAMING
// ========================

let peerConnection = null;

async function startWebRTCStream() {
    console.log('🔗 Starting WebRTC stream...');

    try {
        // Stop existing connection if any
        if (peerConnection) {
            peerConnection.close();
            peerConnection = null;
        }

        // Create new RTCPeerConnection
        peerConnection = new RTCPeerConnection({
            iceServers: [{ urls: 'stun:stun.l.google.com:19302' }]
        });

        // Handle incoming video track
        peerConnection.ontrack = (event) => {
            console.log('📹 Received remote video track');
            const videoElement = document.getElementById('cameraFeed');
            if (videoElement && event.streams && event.streams[0]) {
                videoElement.srcObject = event.streams[0];
                console.log('✅ Video stream attached to element');
            }
        };

        // Handle connection state changes
        peerConnection.onconnectionstatechange = () => {
            console.log('🔗 Connection state:', peerConnection.connectionState);
            if (peerConnection.connectionState === 'failed') {
                console.error('❌ WebRTC connection failed, falling back to MJPEG');
                fallbackToMJPEG();
            }
        };

        // Create offer
        const offer = await peerConnection.createOffer({
            offerToReceiveAudio: false,
            offerToReceiveVideo: true
        });

        await peerConnection.setLocalDescription(offer);
        console.log('📤 Sending offer to server...');

        // Send offer to server and get answer
        const response = await fetch(`${API_BASE}/api/webrtc/offer`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                sdp: offer.sdp,
                type: offer.type
            })
        });

        if (!response.ok) {
            throw new Error('Failed to get WebRTC answer from server');
        }

        const answer = await response.json();
        console.log('📥 Received answer from server');

        // Set remote description
        await peerConnection.setRemoteDescription(
            new RTCSessionDescription({
                type: answer.type,
                sdp: answer.sdp
            })
        );

        console.log('✅ WebRTC connection established!');

    } catch (error) {
        console.error('❌ WebRTC error:', error);
        showAlert('WebRTC failed, falling back to standard streaming');
        fallbackToMJPEG();
    }
}

function fallbackToMJPEG() {
    console.log('🔄 Falling back to MJPEG streaming');
    const videoElement = document.getElementById('cameraFeed');

    // Replace video with img for MJPEG
    const img = document.createElement('img');
    img.id = 'cameraFeed';
    img.src = '/api/video_feed';
    img.alt = 'Live Camera Feed';
    img.style = videoElement.style.cssText;

    videoElement.parentNode.replaceChild(img, videoElement);
}

function stopWebRTCStream() {
    console.log('🛑 Stopping WebRTC stream');

    if (peerConnection) {
        peerConnection.close();
        peerConnection = null;
    }

    const videoElement = document.getElementById('cameraFeed');
    if (videoElement && videoElement.srcObject) {
        videoElement.srcObject = null;
    }
}

console.log('✅ Dashboard script loaded with WebRTC support');
