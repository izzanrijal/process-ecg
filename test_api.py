import requests
import json
import base64
import os
import time

def test_api():
    url = "http://127.0.0.1:8000/process-ecg"
    headers = {
        "X-Token": "secret-token-123",
        "Content-Type": "application/json"
    }
    
    # Wait for server to start
    print("Waiting for server to be ready...")
    for _ in range(10):
        try:
            requests.get("http://127.0.0.1:8000/docs")
            break
        except:
            time.sleep(1)
    
    # Read sample data
    if not os.path.exists("sample_ecg.json"):
        print("❌ sample_ecg.json not found. Please run create_data.py first.")
        return

    with open("sample_ecg.json", "r") as f:
        data = json.load(f)

    print(f"Sending request with {len(data['samples'])} samples...")

    try:
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            images = result.get("images", [])
            print(f"✅ Success! Received {len(images)} images.")
            
            # Save images
            for i, img_b64 in enumerate(images):
                with open(f"output_test_{i}.png", "wb") as f:
                    f.write(base64.b64decode(img_b64))
                print(f"   💾 Saved output_test_{i}.png")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Exception: {e}")

if __name__ == "__main__":
    test_api()
