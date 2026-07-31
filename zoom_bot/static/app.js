document.addEventListener('DOMContentLoaded', () => {
    const joinForm = document.getElementById('joinForm');
    const btnJoin = document.getElementById('btnJoin');
    const btnText = document.getElementById('btnText');
    const btnSpinner = document.getElementById('btnSpinner');
    const btnLeave = document.getElementById('btnLeave');
    
    const statusBadge = document.getElementById('statusBadge');
    const statusMessage = document.getElementById('statusMessage');
    const timeElapsed = document.getElementById('timeElapsed');
    const feedbackStatus = document.getElementById('feedbackStatus');
    const livePreview = document.getElementById('livePreview');
    const receiptsList = document.getElementById('receiptsList');

    // Handle Join Form Submission
    joinForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const meetingId = document.getElementById('meetingId').value.trim();
        const passcode = document.getElementById('passcode').value.trim();
        const email = document.getElementById('studentEmail').value.trim();
        const name = document.getElementById('displayName').value.trim();
        const duration = parseInt(document.getElementById('duration').value, 10);
        const autoFeedback = document.getElementById('autoFeedback').checked;
        const headed = document.getElementById('headedMode').checked;

        if (!meetingId) return;

        btnJoin.disabled = true;
        btnText.textContent = "Connecting Stealth Engine...";
        btnSpinner.classList.remove('hidden');

        try {
            const res = await fetch('/api/join', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ id: meetingId, passcode, email, name, duration, auto_feedback: autoFeedback, headed })
            });

            const data = await res.json();
            if (!res.ok) {
                alert(data.message || "Failed to start bot.");
            }
        } catch (err) {
            alert("Error connecting to server: " + err.message);
        } finally {
            btnJoin.disabled = false;
            btnText.textContent = "🎓 Attend 2-Hour Class Now";
            btnSpinner.classList.add('hidden');
        }
    });

    // Poll Status Function
    async function pollStatus() {
        try {
            const res = await fetch('/api/status');
            const data = await res.json();

            const stateStr = data.state || 'IDLE';
            statusBadge.textContent = stateStr.replace('_', ' ');
            statusBadge.className = `badge badge-${stateStr.toLowerCase()}`;

            statusMessage.textContent = data.message || 'Ready for next class.';

            const elapsed = data.elapsed_seconds || 0;
            const targetMins = data.duration_mins || 120;
            const targetSecs = targetMins * 60;

            const formatSecs = (s) => {
                const h = Math.floor(s / 3600);
                const m = Math.floor((s % 3600) / 60);
                const sec = s % 60;
                return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`;
            };

            timeElapsed.textContent = `${formatSecs(elapsed)} / ${formatSecs(targetSecs)}`;

            if (data.feedback_submitted) {
                feedbackStatus.textContent = "✅ Submitted Successfully";
                feedbackStatus.style.color = "#10b981";
            } else {
                feedbackStatus.textContent = "Waiting for end of class";
                feedbackStatus.style.color = "#94a3b8";
            }

            if (data.is_active) {
                btnLeave.classList.remove('hidden');
            } else {
                btnLeave.classList.add('hidden');
            }

            if (data.is_active || data.has_preview) {
                livePreview.src = `/static/preview.png?t=${Date.now()}`;
            }

        } catch (err) {
            console.error("Status poll error:", err);
        }
    }

    // Fetch Attendance Receipts
    async function fetchAttendanceReceipts() {
        try {
            const res = await fetch('/api/attendance');
            const receipts = await res.json();

            if (!receipts || receipts.length === 0) {
                receiptsList.innerHTML = '<div class="empty-state">No attendance records generated yet.</div>';
                return;
            }

            receiptsList.innerHTML = receipts.map(r => `
                <div class="receipt-item">
                    <div class="receipt-header">
                        <strong>🎓 Class Meeting ID: ${r.zoom_meeting_id}</strong>
                        <span class="badge badge-in_meeting">${r.attendance_percentage}% Attended</span>
                    </div>
                    <div class="receipt-details">
                        <span>👤 Student: <strong>${r.student_name}</strong> (${r.student_email || 'No email'})</span>
                        <span>⏱️ Attended: ${r.actual_attended_mins} mins / ${r.target_duration_mins} mins (2 Hours)</span>
                        <span>📝 Feedback Submitted: <strong>${r.feedback_submitted ? 'Yes ✅' : 'Auto-Handled'}</strong></span>
                        <span>🕒 Time: ${r.joined_at} to ${r.left_at}</span>
                        <span style="font-size: 11px; color: #818cf8; margin-top: 4px;">⚡ Verified by ${r.author || 'Made by Satyaa Yadav'}</span>
                    </div>
                </div>
            `).join('');

        } catch (err) {
            console.error("Receipts fetch error:", err);
        }
    }

    setInterval(pollStatus, 2000);
    setInterval(fetchAttendanceReceipts, 5000);
    pollStatus();
    fetchAttendanceReceipts();
});

// Leave Meeting Handler
async function leaveMeeting() {
    if (!confirm("Are you sure you want the bot to leave the meeting early?")) return;

    try {
        const res = await fetch('/api/leave', { method: 'POST' });
        const data = await res.json();
        alert(data.message);
    } catch (err) {
        alert("Failed to send leave command: " + err.message);
    }
}
