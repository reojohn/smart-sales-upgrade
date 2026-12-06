"""Direct, minimal provider smoke test. Sends no business data; never prints keys."""
import sys
from pathlib import Path
from dotenv import load_dotenv
import requests
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend import assistant
load_dotenv(Path(__file__).with_name(".env"),override=False)
provider,key,model,url=assistant.provider_config()
print("Provider:",provider,"| Model:",model)
if not key:
    print("No API key configured for selected provider.");sys.exit(1)
try:
    with requests.post(url,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},
                       json=assistant.provider_payload(provider,model,[{"role":"user","content":"Reply with exactly: Connection OK"}]),timeout=(5,30),allow_redirects=False) as response:
        print("HTTP status:",response.status_code)
        if not response.ok:
            print("Provider rejected request. Check model access, billing, API key and usage limits.")
            sys.exit(1)
        content=assistant._provider_text(response.json()["choices"][0]["message"]["content"])
        if not content.strip():
            print("No answer returned.");sys.exit(1)
        print("Response received successfully.")
except (requests.RequestException,ValueError,KeyError,IndexError,TypeError) as exc:
    print("Connection test failed:",type(exc).__name__);sys.exit(1)
