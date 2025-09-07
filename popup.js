// File: popup.js (Cập nhật toàn bộ)
const startBtn = document.getElementById('start-btn');
const stopBtn = document.getElementById('stop-btn');
const exportBtn = document.getElementById('export-btn');
const statusText = document.getElementById('status-text');
const suggestionsList = document.getElementById('suggestions-list');

// Hàm cập nhật danh sách gợi ý trên UI
function updateSuggestionsUI(suggestions = []) {
    suggestionsList.innerHTML = ''; // Xóa gợi ý cũ
    if (suggestions.length === 0) {
        const li = document.createElement('li');
        li.textContent = 'No suggestions yet.';
        suggestionsList.appendChild(li);
    } else {
        suggestions.forEach(text => {
            const li = document.createElement('li');
            li.textContent = text;
            suggestionsList.appendChild(li);
        });
    }
}

function sendMessage(type, payload = {}) {
  chrome.runtime.sendMessage({ type, ...payload });
}

startBtn.addEventListener('click', () => {
  sendMessage('START_RECORDING');
  statusText.textContent = 'Recording...';
  statusText.style.color = '#5cb85c';
  updateSuggestionsUI([]); // Xóa gợi ý khi bắt đầu phiên mới
});

stopBtn.addEventListener('click', () => {
  sendMessage('STOP_RECORDING');
  statusText.textContent = 'Stopped';
  statusText.style.color = '#d9534f';
});

exportBtn.addEventListener('click', () => {
  sendMessage('EXPORT_SESSION');
});

// Lắng nghe tin nhắn từ background script
chrome.runtime.onMessage.addListener((message) => {
    if (message.type === 'UPDATE_SUGGESTIONS') {
        updateSuggestionsUI(message.suggestions);
    }
});

// Cập nhật trạng thái và gợi ý ban đầu khi mở popup
document.addEventListener('DOMContentLoaded', () => {
    chrome.storage.local.get(['isRecording', 'suggestions'], (result) => {
        if (result.isRecording) {
            statusText.textContent = 'Recording...';
            statusText.style.color = '#5cb85c';
        } else {
            statusText.textContent = 'Stopped';
            statusText.style.color = '#d9534f';
        }
        updateSuggestionsUI(result.suggestions);
    });
});

// Thêm vào cuối file popup.js

const markBuggyBtn = document.getElementById('mark-buggy-btn');

markBuggyBtn.addEventListener('click', () => {
    // Gửi tin nhắn đến background script để lưu phiên với nhãn "buggy"
    chrome.runtime.sendMessage({ type: 'SAVE_SESSION', label: 'buggy' });
    alert('Session marked as "buggy" and saved for training!');
});