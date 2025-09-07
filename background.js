// File: background.js (Cập nhật cho Giai đoạn 3)

let isRecording = false;
let recordedActions = [];
let suggestionTimer = null;

const BACKEND_URL = "http://127.0.0.1:8000/analyze";

// Hàm gửi dữ liệu đến backend và nhận gợi ý
async function analyzeSessionWithAI() {
    if (recordedActions.length === 0) return;

    try {
        const response = await fetch(BACKEND_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ actions: recordedActions })
        });
        if (!response.ok) {
            console.error("Error from backend:", response.statusText);
            return;
        }
        const data = await response.json();
        if (data.suggestions && data.suggestions.length > 0) {
            console.log("Received suggestions:", data.suggestions);
            // Lưu gợi ý và gửi tin nhắn cho popup để hiển thị
            chrome.storage.local.set({ suggestions: data.suggestions });
            chrome.runtime.sendMessage({ type: "UPDATE_SUGGESTIONS", suggestions: data.suggestions });
        }
    } catch (error) {
        console.error("Could not connect to the backend AI.", error);
    }
}

// ... hàm formatAction giữ nguyên như cũ ...
function formatAction(action) {
    let details = `[${new Date(action.timestamp).toLocaleTimeString()}] `;
    switch(action.type) {
        case 'CLICK':
            details += `CLICKED on a ${action.targetTag}`;
            if (action.targetId) details += ` with id "${action.targetId}"`;
            if (action.targetText) details += ` and text "${action.targetText}"`;
            break;
        case 'KEYPRESS':
            details += `TYPED key "${action.key}" into a ${action.targetTag}`;
            if (action.targetId) details += ` with id "${action.targetId}"`;
            break;
        default:
            details += `Unknown action: ${JSON.stringify(action)}`;
    }
    return details;
}


chrome.runtime.onMessage.addListener(
  function(request, sender, sendResponse) {
    // Tin nhắn từ content.js
    if (['CLICK', 'KEYPRESS'].includes(request.type)) {
      if (isRecording) {
        console.log("Action Recorded:", request);
        recordedActions.push(request);

        // Đặt lại bộ đếm thời gian mỗi khi có hành động mới
        clearTimeout(suggestionTimer);
        suggestionTimer = setTimeout(analyzeSessionWithAI, 3000); // Gửi phân tích sau 3s không có hành động mới
      }
      return true;
    }
    
    // ... các case khác từ popup.js giữ nguyên ...
    switch(request.type) {
        case 'START_RECORDING':
            isRecording = true;
            recordedActions = []; // Xóa phiên cũ
            chrome.storage.local.set({ isRecording: true, suggestions: [] });
            console.log('Recording started');
            break;
        case 'STOP_RECORDING':
            isRecording = false;
            clearTimeout(suggestionTimer); // Dừng gửi khi nhấn stop
            chrome.storage.local.set({ isRecording: false });
            console.log('Recording stopped. Actions captured:', recordedActions.length);
            break;
        case 'EXPORT_SESSION':
            // ... code export giữ nguyên ...
            if (recordedActions.length === 0) {
              console.log('No actions to export.');
              return true;
            }
            const sessionText = recordedActions.map(formatAction).join('\n');
            const dataUrl = 'data:text/plain;charset=utf-8,' + encodeURIComponent(sessionText);
            chrome.downloads.download({
              url: dataUrl,
              filename: `qa_sensei_session_${Date.now()}.txt`
            });
            console.log('Exporting session...');
            break;

            case 'SAVE_SESSION':
                if (recordedActions.length === 0) {
                   console.log('No session to save.');
                    return true;
                }
                // Gửi toàn bộ phiên và nhãn về cho backend
                fetch("http://127.0.0.1:8000/save_session", {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        actions: recordedActions,
                        label: request.label // "buggy"
                    })
                })
                .then(response => response.json())
                .then(data => console.log('Save status:', data))
                .catch(error => console.error('Error saving session:', error));
                break;
    }
    return true;
  }
);