# File: backend/preprocess.py (Đã sửa lỗi import)
import os
import json
import numpy as np
import pickle
import tensorflow as tf
from sklearn.feature_extraction.text import TfidfVectorizer
# === THAY ĐỔI DÒNG IMPORT DƯỚI ĐÂY ===
#from tensorflow.keras.utils import pad_sequences
from keras.utils import pad_sequences
# ====================================
from sklearn.model_selection import train_test_split

DATA_DIR = "training_data"
MAX_SEQ_LENGTH = 100  # Độ dài tối đa của một chuỗi hành động

def preprocess_data():
    all_sessions = []
    all_labels = []

    # 1. Tải dữ liệu từ các file JSON
    for filename in os.listdir(DATA_DIR):
        if filename.endswith(".json"):
            filepath = os.path.join(DATA_DIR, filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                all_sessions.append(data['actions'])
                all_labels.append(1 if data['label'] == 'buggy' else 0)

    print(f"Loaded {len(all_sessions)} sessions.")

    # 2. Tạo "từ vựng" cho các hành động
    corpus = []
    for session in all_sessions:
        session_str = " ".join([f"{a['type']}_{a.get('targetTag', 'None')}" for a in session])
        corpus.append(session_str)

    vectorizer = TfidfVectorizer(max_features=500)
    vectorizer.fit(corpus)
    
    # 3. Chuyển đổi mỗi session thành chuỗi số
    sequences = []
    for session in all_sessions:
        seq = []
        for action in session:
            action_str = f"{action['type']}_{action.get('targetTag', 'None')}"
            if action_str in vectorizer.vocabulary_:
                seq.append(vectorizer.vocabulary_[action_str] + 1)
        sequences.append(seq)
    
    # 4. Padding để các chuỗi có độ dài bằng nhau
    X = pad_sequences(sequences, maxlen=MAX_SEQ_LENGTH, padding='post', truncating='post')
    y = np.array(all_labels)

    # 5. Lưu lại vectorizer để dùng sau này
    with open('vectorizer.pkl', 'wb') as f:
        pickle.dump(vectorizer, f)

    print("Data preprocessing complete.")
    return X, y

if __name__ == "__main__":
    X_data, y_data = preprocess_data()
    # Lưu dữ liệu đã xử lý
    np.save('X_data.npy', X_data)
    np.save('y_data.npy', y_data)
    print("Processed data saved to X_data.npy and y_data.npy")