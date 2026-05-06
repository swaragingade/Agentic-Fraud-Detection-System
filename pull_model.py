
import requests
import json
import sys

def pull_model(model_name):
    url = "http://localhost:11434/api/pull"
    payload = {
        "name": model_name,
        "stream": True
    }
    
    print(f"Attempting to pull model: {model_name} via API...")
    
    try:
        with requests.post(url, json=payload, stream=True) as response:
            if response.status_code != 200:
                print(f"Error: Status code {response.status_code}")
                print(response.text)
                return False
                
            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    status = data.get('status', '')
                    completed = data.get('completed', 0)
                    total = data.get('total', 0)
                    
                    if total > 0:
                        percent = (completed / total) * 100
                        sys.stdout.write(f"\r{status} - {percent:.1f}%")
                        sys.stdout.flush()
                    else:
                        sys.stdout.write(f"\r{status}")
                        sys.stdout.flush()
                        
            print("\nModel pull complete!")
            return True
            
    except Exception as e:
        print(f"\nFailed to pull model: {str(e)}")
        return False

if __name__ == "__main__":
    success = pull_model("qwen3:4b")
    if not success:
        print("\nRetrying with 'qwen2.5:3b' just in case qwen3 doesn't exist...")
        pull_model("qwen2.5:3b")
