# File: backend/train.py
import numpy as np
from sklearn.model_selection import train_test_split
from tensorflow import keras
from keras.models import Sequential
from keras.layers import Embedding, LSTM, Dense, Dropout
from keras.callbacks import EarlyStopping

MAX_SEQ_LENGTH = 100
VOCAB_SIZE = 501 # 500 features từ TfidfVectorizer + 1 cho padding

def train_model():
    # Tải dữ liệu đã xử lý
    X = np.load('X_data.npy')
    y = np.load('y_data.npy')

    # Chia dữ liệu thành tập huấn luyện và tập kiểm thử
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    print(f"Training on {len(X_train)} samples, validating on {len(X_test)} samples.")

    # Xây dựng kiến trúc mô hình LSTM
    model = Sequential([
        Embedding(input_dim=VOCAB_SIZE, output_dim=64, input_length=MAX_SEQ_LENGTH),
        LSTM(64, return_sequences=True),
        Dropout(0.5),
        LSTM(32),
        Dropout(0.5),
        Dense(16, activation='relu'),
        Dense(1, activation='sigmoid') # Output 1 node với sigmoid cho bài toán phân loại nhị phân
    ])

    # Compile mô hình
    model.compile(optimizer='adam',
                  loss='binary_crossentropy',
                  metrics=['accuracy'])

    model.summary()

    # Huấn luyện mô hình
    callbacks = [EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True)]
    
    model.fit(X_train, y_train,
              epochs=50,
              batch_size=32,
              validation_data=(X_test, y_test),
              callbacks=callbacks)

    # Lưu lại mô hình đã huấn luyện
    model.save('lstm_bug_predictor.h5')
    print("Model saved to lstm_bug_predictor.h5")

if __name__ == "__main__":
    train_model()