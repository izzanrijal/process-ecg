import json
import numpy as np

def create_sample_data():
    # Generate synthetic ECG-like data (sine wave + noise)
    # 1 minute at 75 Hz = 4500 samples
    fs = 75
    duration = 60
    t = np.linspace(0, duration, duration * fs)
    
    # Simple synthetic signal: 1Hz heartbeat + 50Hz noise + baseline wander
    signal = 2000 + 500 * np.sin(2 * np.pi * 1 * t) + \
             50 * np.sin(2 * np.pi * 50 * t) + \
             100 * np.sin(2 * np.pi * 0.1 * t) + \
             np.random.normal(0, 20, len(t))
    
    data = {
        "sample_rate_hz": fs,
        "samples": signal.astype(int).tolist()
    }
    
    with open("sample_ecg.json", "w") as f:
        json.dump(data, f)
    
    print(f"Created sample_ecg.json with {len(data['samples'])} samples.")

if __name__ == "__main__":
    create_sample_data()
