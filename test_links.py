import requests
import json
import os
import time

def test_links():
    url = "http://127.0.0.1:8000/process-ecg"
    headers = {
        "X-Token": "secret-token-123",
        "Content-Type": "application/json"
    }
    
    # Ensure we have the long sample data
    if not os.path.exists("sample_ecg.json"):
        print("Creating sample data...")
        # (Re-create data if missing, using the logic from create_data.py)
        import numpy as np
        fs = 75
        duration = 60
        t = np.linspace(0, duration, duration * fs)
        signal = 2000 + 500 * np.sin(2 * np.pi * 1 * t) + np.random.normal(0, 20, len(t))
        data = {"sample_rate_hz": fs, "samples": signal.astype(int).tolist()}
        with open("sample_ecg.json", "w") as f:
            json.dump(data, f)

    with open("sample_ecg.json", "r") as f:
        data = json.load(f)

    print(f"Sending request with {len(data['samples'])} samples...")

    try:
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            images = result.get("images", [])
            print(f"Response keys: {result.keys()}")
            print(f"Images found: {len(images)}")
            
            if len(images) > 0:
                first_image = images[0]
                print(f"First image: {first_image}")
                if first_image.startswith("http"):
                    print("Success! Returned valid URLs.")
                else:
                    print("Failed! Returned base64 or invalid format.")
            else:
                print("Warning: No images returned (check data length).")
        else:
            print(f"Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_links()
