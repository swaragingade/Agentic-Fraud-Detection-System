
import requests
import json

def check_ollama():
    base_url = "http://localhost:11434"
    
    print("Checking Ollama connection...")
    try:
        # Check version
        resp = requests.get(f"{base_url}/api/version", timeout=5)
        if resp.status_code == 200:
            print(f"✅ Ollama is running! Version: {resp.json().get('version')}")
        else:
            print(f"❌ Ollama responded with status {resp.status_code}")
            return False

        # List models
        print("\nChecking available models...")
        resp = requests.get(f"{base_url}/api/tags", timeout=5)
        if resp.status_code == 200:
            models = resp.json().get('models', [])
            print(f"Found {len(models)} models:")
            model_names = []
            for m in models:
                name = m.get('name')
                model_names.append(name)
                print(f"  - {name} ({m.get('size') / 1024 / 1024 / 1024:.2f} GB)")
            
            return model_names
        else:
            print("❌ Failed to list models")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to Ollama at http://localhost:11434")
        print("   Please ensure Ollama is running.")
        return False
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

def test_inference(model_name):
    url = "http://localhost:11434/api/generate"
    print(f"\nTesting inference with model: {model_name}...")
    
    payload = {
        "model": model_name,
        "prompt": "Say 'Hello, I am working!' and nothing else.",
        "stream": False
    }
    
    try:
        resp = requests.post(url, json=payload, timeout=30)
        if resp.status_code == 200:
            response_text = resp.json().get('response', '').strip()
            print(f"✅ Response received: \"{response_text}\"")
            return True
        else:
            print(f"❌ Model failed to respond. Status: {resp.status_code}")
            print(resp.text)
            return False
    except Exception as e:
        print(f"❌ Inference failed: {str(e)}")
        return False

if __name__ == "__main__":
    models = check_ollama()
    if models:
        # Check if qwen3:4b exists
        target_model = "qwen3:4b"
        if target_model in models:
            test_inference(target_model)
        else:
            print(f"\n⚠️ Model '{target_model}' not found in list.")
            # Try to find a fallback
            fallback = next((m for m in models if "qwen" in m or "llama" in m), None)
            if fallback:
                print(f"Trying fallback model: {fallback}")
                test_inference(fallback)
