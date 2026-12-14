# Rodar no seu PC: python exemplo_chamada.py cena.blend
import base64, sys, time, requests
ENDPOINT, API_KEY = "SEU_ENDPOINT_ID", "SUA_RUNPOD_API_KEY"
H = {"Authorization": f"Bearer {API_KEY}"}

b64 = base64.b64encode(open(sys.argv[1], "rb").read()).decode()
job = requests.post(f"https://api.runpod.ai/v2/{ENDPOINT}/run", headers=H, json={"input": {
    "blend_base64": b64,
    "output_key": f"testes/{sys.argv[1].rsplit('/',1)[-1].replace('.blend','.mp4')}",
    "config": {"crf": "HIGH", "preset": "GOOD"},
}}).json()
print("job:", job)
while True:
    s = requests.get(f"https://api.runpod.ai/v2/{ENDPOINT}/status/{job['id']}", headers=H).json()
    if s["status"] in ("COMPLETED", "FAILED", "CANCELLED", "TIMED_OUT"):
        print(s); break
    time.sleep(10)
