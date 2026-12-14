"""
Handler RunPod Serverless: .blend (base64 ou URL) -> MP4 -> Cloudflare R2.

Input:
{
  "blend_base64": "...",            # OU "blend_url": "https://... (URL pré-assinada)"
  "output_key": "projeto/cena01.mp4",   # opcional; padrão renders/<job_id>.mp4
  "config": {                        # tudo opcional; ausente = mantém o do .blend
    "engine": "EEVEE" | "CYCLES",
    "resolution_x": 1920, "resolution_y": 1080, "resolution_percentage": 100,
    "fps": 30, "fps_base": 1.0, "frame_start": 1, "frame_end": 250,
    "samples": 64,
    "crf": "HIGH", "preset": "GOOD", "container": "MPEG4", "codec": "H264",
    "audio_codec": "AAC", "audio_bitrate": 192, "audio_channels": "MONO"
  }
}
Env (secrets do endpoint): R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY,
                           R2_BUCKET, [R2_PUBLIC_BASE_URL], [PRESIGN_SECONDS=86400]
"""
import base64, json, os, re, subprocess, tempfile, time
import boto3, requests, runpod

BLENDER = "/opt/blender/blender"
SCRIPT = "/opt/render/render_mp4.py"


def r2():
    return boto3.client(
        "s3",
        endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
    )


def handler(job):
    inp = job.get("input") or {}
    cfg = inp.get("config") or {}
    key = inp.get("output_key") or f"renders/{job['id']}.mp4"
    t0 = time.time()

    with tempfile.TemporaryDirectory() as d:
        blend = os.path.join(d, "cena.blend")
        out = os.path.join(d, "saida.mp4")

        # 1. Entrada
        if inp.get("blend_base64"):
            b64 = inp["blend_base64"].split(",", 1)[-1]  # aceita "data:...;base64,"
            with open(blend, "wb") as f:
                f.write(base64.b64decode(b64))
        elif inp.get("blend_url"):
            with requests.get(inp["blend_url"], stream=True, timeout=600) as resp:
                resp.raise_for_status()
                with open(blend, "wb") as f:
                    for chunk in resp.iter_content(1 << 20):
                        f.write(chunk)
        else:
            return {"error": "envie blend_base64 ou blend_url"}

        # 2. Render
        runpod.serverless.progress_update(job, "renderizando")
        proc = subprocess.run(
            [BLENDER, "-b", blend, "-P", SCRIPT, "--", out, json.dumps(cfg)],
            capture_output=True, text=True,
        )
        log = proc.stdout + proc.stderr
        gpu = re.search(r"GPU_RENDERER (.+)", log)
        gpu = gpu.group(1).strip() if gpu else None

        if proc.returncode != 0 or not os.path.exists(out) or os.path.getsize(out) == 0:
            return {"error": "render falhou", "gpu_renderer": gpu, "log_tail": log[-4000:]}

        # 3. Saída no R2
        runpod.serverless.progress_update(job, "enviando para o R2")
        s3 = r2()
        bucket = os.environ["R2_BUCKET"]
        s3.upload_file(out, bucket, key, ExtraArgs={"ContentType": "video/mp4"})
        base = os.environ.get("R2_PUBLIC_BASE_URL")
        url = f"{base.rstrip('/')}/{key}" if base else s3.generate_presigned_url(
            "get_object", Params={"Bucket": bucket, "Key": key},
            ExpiresIn=int(os.environ.get("PRESIGN_SECONDS", "86400")))

        aviso = None
        if gpu and ("llvmpipe" in gpu.lower() or "mesa" in gpu.lower()):
            aviso = "EEVEE rodou em CPU (llvmpipe): EGL da NVIDIA não carregou"

        return {
            "bucket": bucket, "key": key, "url": url,
            "bytes": os.path.getsize(out),
            "segundos": round(time.time() - t0, 1),
            "gpu_renderer": gpu, "aviso": aviso,
        }


runpod.serverless.start({"handler": handler})
