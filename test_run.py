import requests
import json

url = "http://localhost:8000/validate"

for file in ["samples/valid.json", "samples/invalid.json"]:
    with open(file) as f:
        payload = json.load(f)
    response = requests.post(url, json=payload)
    print(file, response.json())
