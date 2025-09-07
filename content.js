// File: content.js (Nâng cấp)

console.log("QA Sensei: Content script loaded and running.");

// === THÊM HÀM MỚI ĐỂ TÌM NHÃN ===
function findLabelForElement(el) {
    // Cách 1: Tìm label được liên kết trực tiếp qua thuộc tính 'for'
    const id = el.id;
    if (id) {
        const label = document.querySelector(`label[for="${id}"]`);
        if (label) return label.innerText.trim();
    }

    // Cách 2: Tìm label bao bọc bên ngoài phần tử input
    const parentLabel = el.closest('label');
    if (parentLabel) return parentLabel.innerText.trim();
    
    // Cách 3 (dự phòng): Tìm label gần nhất dựa vào cấu trúc DOM
    // (Có thể thêm các logic phức tạp hơn ở đây nếu cần)

    return null; // Không tìm thấy label
}


function sendAction(action) {
  if (chrome.runtime && chrome.runtime.sendMessage) {
    try {
      chrome.runtime.sendMessage(action);
    } catch (e) {
      console.warn("QA Sensei: Could not send message, likely due to extension reload.", e);
    }
  } else {
    console.warn("QA Sensei: Extension runtime not ready to send message.");
  }
}

// Lắng nghe sự kiện click trên toàn bộ trang
document.addEventListener('click', (event) => {
    // === CẬP NHẬT TRONG SỰ KIỆN CLICK ===
    let label = null;
    if (event.target.tagName === 'INPUT' || event.target.tagName === 'TEXTAREA') {
        label = findLabelForElement(event.target);
    }

    const action = {
        type: 'CLICK',
        targetId: event.target.id,
        targetTag: event.target.tagName,
        targetText: event.target.innerText ? event.target.innerText.substring(0, 100) : '',
        targetLabel: label, // Thêm trường mới
        timestamp: new Date().toISOString()
    };
    sendAction(action);
}, true);


// Lắng nghe sự kiện gõ phím
document.addEventListener('keydown', (event) => {
  if (!event.key) return;

  if (event.key.length === 1 || event.key === 'Enter') {
    // === CẬP NHẬT TRONG SỰ KIỆN KEYDOWN ===
    const label = findLabelForElement(event.target);

    const action = {
      type: 'KEYPRESS',
      key: event.key,
      targetId: event.target.id,
      targetTag: event.target.tagName,
      targetLabel: label, // Thêm trường mới
      timestamp: new Date().toISOString()
    };
    sendAction(action);
  }
}, true);

// FE đo lường thời gian

document.addEventListener('click', async (event) => {
  const startTime = performance.now(); // Ghi nhận thời gian bắt đầu

  // Chờ một chút để cho các tác vụ của trình duyệt (rendering, network) bắt đầu
  await new Promise(resolve => setTimeout(resolve, 500)); 

  const endTime = performance.now();
  const responseTime = endTime - startTime;

  // ... (tạo object 'action' như cũ) ...
  const action = {
      type: 'CLICK',
      targetId: event.target.id,
      // ... các trường khác
      responseTime: responseTime, // <-- Thêm trường mới
      timestamp: new Date().toISOString()
  };
  sendAction(action);
}, true);