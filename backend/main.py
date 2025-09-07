# File: backend/main.py (Phiên bản Giai đoạn 4 hoàn chỉnh)
import json
import os
import datetime
import aiofiles
import numpy as np
import pickle
from fastapi import FastAPI, Response
from pydantic import BaseModel
from typing import List, Dict, Any, Union
from sklearn.ensemble import IsolationForest
from tensorflow import keras
from keras.models import load_model
from keras.preprocessing.sequence import pad_sequences

# --- 1. Khởi tạo và Cấu hình ---
app = FastAPI()

# Các hằng số
DATA_DIR = "training_data"
VECTORIZER_PATH = 'vectorizer.pkl'
MODEL_LSTM_PATH = 'lstm_bug_predictor.h5'

# Tạo thư mục nếu chưa có
os.makedirs(DATA_DIR, exist_ok=True)

# Tải mô hình và vectorizer khi server khởi động
try:
    with open(VECTORIZER_PATH, 'rb') as f:
        vectorizer = pickle.load(f)
    model_lstm = load_model(MODEL_LSTM_PATH)
    print("✅ LSTM model and vectorizer loaded successfully.")
except Exception as e:
    print(f"⚠️ Could not load ML model: {e}. Running with rule-based suggestions only.")
    vectorizer = None
    model_lstm = None


# Giả lập cơ sở dữ liệu và mô hình AI (sẽ được reset mỗi khi server khởi động lại)
performance_data = [] 
model = IsolationForest(contamination=0.05) # 5% được xem là bất thường
is_model_trained = False # Thêm một cờ để biết model đã được huấn luyện chưa

# --- 2. Pydantic Models ---
class Action(BaseModel):
    type: str
    targetId: Union[str, None] = None
    targetTag: Union[str, None] = None
    targetText: Union[str, None] = None
    targetLabel: Union[str, None] = None
    key: Union[str, None] = None
    timestamp: str
    responseTime: Union[float, None] = None

class Session(BaseModel):
    actions: List[Action]

# === THÊM MODEL MỚI ĐỂ NHẬN PHIÊN ĐƯỢC GÁN NHÃN ===
class LabeledSession(BaseModel):
    actions: List[Action]
    label: str  # Sẽ là "clean" hoặc "buggy"

class SaveStatus(BaseModel):
    status: str
    file_saved: str

# --- 3. Logic Gợi ý ---
def generate_suggestions(actions: List[Action]) -> List[str]:
    global is_model_trained # Cho phép hàm thay đổi biến global

    suggestions = []
    
    # === CÁC LUẬT CŨ TỪ GIAI ĐOẠN 3 (giữ nguyên) ===
    # Luật 1: Kiểm tra các trường input chưa được điền
    clicked_inputs = {}
    for action in actions:
        if action.type == 'CLICK' and action.targetTag in ['INPUT', 'TEXTAREA'] and action.targetId:
            identifier = action.targetLabel if action.targetLabel else action.targetId
            clicked_inputs[action.targetId] = identifier

    typed_inputs = { action.targetId for action in actions if action.type == 'KEYPRESS' and action.targetId }
    
    untested_identifiers = [identifier for input_id, identifier in clicked_inputs.items() if input_id not in typed_inputs]

    if untested_identifiers:
        suggestions.append(f"💡 Gợi ý: Bạn chưa nhập dữ liệu vào các trường: {', '.join(untested_identifiers)}")

    # Luật 2: Kiểm tra các link quan trọng chưa được click
    forgot_password_clicked = any(
        "forgot" in (action.targetText or "").lower() or "password" in (action.targetText or "").lower() or "パスワード" in (action.targetText or "")
        for action in actions if action.type == 'CLICK'
    )
    if not forgot_password_clicked:
        suggestions.append("💡 Gợi ý: Thử click vào link 'Quên mật khẩu?' nếu có.")

    # === LOGIC MỚI TỪ GIAI ĐOẠN 4 (đã sửa lỗi) ===
    # Bước 1: Thu thập dữ liệu từ hành động cuối cùng
    last_action = actions[-1]
    if last_action.responseTime is not None:
        performance_data.append([last_action.responseTime])

    # Bước 2: Huấn luyện lại mô hình nếu có đủ dữ liệu mới
    if len(performance_data) > 50:
        model.fit(np.array(performance_data))
        is_model_trained = True
        print(f"🤖 AI model trained/retrained with {len(performance_data)} data points.")
    
    # Bước 3: Đưa ra dự đoán NẾU mô hình đã được huấn luyện
    if is_model_trained and last_action.responseTime is not None:
        is_anomaly = model.predict(np.array([[last_action.responseTime]]))
        if is_anomaly[0] == -1: # -1 là bất thường
            suggestions.append(f"🔥 Hiệu năng bất thường: Hành động vừa rồi mất {last_action.responseTime:.2f}ms để phản hồi, cao hơn mức bình thường.")

# === LOGIC MỚI: DỰ ĐOÁN TỪ MÔ HÌNH LSTM ===
    if model_lstm and vectorizer:
        try:
            # Chuyển đổi session hiện tại thành chuỗi số
            current_session_str = " ".join([f"{a.type}_{a.targetTag}" for a in actions])
            current_seq_raw = []
            for action_str in current_session_str.split():
                if action_str in vectorizer.vocabulary_:
                    current_seq_raw.append(vectorizer.vocabulary_[action_str] + 1)
            
            # Padding
            current_seq = pad_sequences([current_seq_raw], maxlen=100, padding='post', truncating='post')

            # Đưa ra dự đoán
            bug_probability = model_lstm.predict(current_seq)[0][0]
            print(f"Bug probability: {bug_probability:.2f}")

            # Nếu xác suất có bug > 70%, đưa ra cảnh báo
            if bug_probability > 0.7:
                suggestions.append(f"⚠️ Cảnh báo: Luồng test này có {bug_probability:.0%} khả năng gây ra lỗi dựa trên dữ liệu lịch sử.")
        except Exception as e:
            print(f"Error during LSTM prediction: {e}")

    return suggestions

# --- 4. API Endpoint ---
@app.post("/analyze", response_class=Response)
async def analyze_session(session: Session) -> Response:
    if not session.actions:
        return Response(content=json.dumps({"suggestions": []}), media_type="application/json; charset=utf-8")

    print(f"Received session with {len(session.actions)} actions.")
    suggestions = generate_suggestions(session.actions)
    print(f"Generated {len(suggestions)} suggestions.")
    
    response_data = json.dumps({"suggestions": suggestions})
    return Response(content=response_data, media_type="application/json; charset=utf-8")

# === TẠO ENDPOINT MỚI ĐỂ LƯU PHIÊN TEST ===
@app.post("/save_session", response_model=SaveStatus)
async def save_session(session: LabeledSession):
    """
    Nhận một phiên test đã được gán nhãn và lưu nó vào một file JSON.
    """
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{session.label}_{timestamp}.json"
    filepath = os.path.join(DATA_DIR, filename)

    print(f"Saving session to {filepath}...")

    # Dùng aiofiles để ghi file bất đồng bộ
    async with aiofiles.open(filepath, mode='w', encoding='utf-8') as f:
        # Chuyển đổi Pydantic model thành dict rồi thành chuỗi JSON
        await f.write(session.model_dump_json(indent=2))

    return {"status": "success", "file_saved": filepath}