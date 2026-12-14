# blender-render-runpod

GPU rendering of Blender `.blend` scenes to MP4 on **RunPod Serverless**, with output uploaded to **Cloudflare R2** (or any S3-compatible storage).

- Official **Blender 5.3.0** Linux build (pinned, so renders match your desktop)
- **EEVEE on NVIDIA GPU, headless** via EGL (no X server)
- **Cycles + OptiX** fallback selectable per request
- Input as **base64** or **URL**; render settings come from the request
- Pay only for render seconds (serverless workers scale to zero)

> Status: **experimental**. EEVEE-on-EGL still needs validation on real RunPod GPU workers.
> 🇧🇷 Versão em português: [README.pt-BR.md](README.pt-BR.md)

## How it works

```
client ──(blend_base64 | blend_url + config)──▶ RunPod endpoint
                                                 └─ handler.py
                                                     ├─ blender -b scene.blend -P render_mp4.py
                                                     └─ upload MP4 ──▶ R2 bucket ──▶ URL in response
```

## Request

```json
{
  "input": {
    "blend_base64": "<base64 .blend>",
    "output_key": "project/scene01.mp4",
    "config": {
      "engine": "EEVEE",
      "resolution_x": 1920, "resolution_y": 1080, "fps": 30,
      "frame_start": 1, "frame_end": 250, "samples": 64,
      "crf": "HIGH", "preset": "GOOD",
      "audio_codec": "AAC", "audio_bitrate": 192, "audio_channels": "MONO"
    }
  }
}
```

Use `blend_url` (e.g. a presigned R2 URL) instead of `blend_base64` for large files: RunPod limits request payload size and base64 adds ~33%. Pack external assets first (`File > External Data > Pack Resources`).

Every `config` key is optional — anything omitted keeps the value saved in the `.blend`.

| key | values | default |
|---|---|---|
| `engine` | `EEVEE`, `CYCLES` | from .blend |
| `resolution_x/y`, `resolution_percentage`, `fps`, `fps_base` | numbers | from .blend |
| `frame_start`, `frame_end` | int | from .blend |
| `samples` | int (EEVEE TAA or Cycles) | from .blend |
| `crf` | `LOSSLESS`, `PERC_LOSSLESS`, `HIGH`, `MEDIUM`, `LOW`, ... | `HIGH` |
| `preset` | `BEST`, `GOOD`, `REALTIME` | `GOOD` |
| `container` / `codec` | `MPEG4` / `H264` | |
| `audio_codec`, `audio_bitrate`, `audio_channels` | `AAC`, 192, `MONO`/`STEREO` | |
| `cycles_device`, `denoise` | `OPTIX`/`CUDA`, bool | `OPTIX`, `true` |

## Response

```json
{
  "bucket": "renders", "key": "project/scene01.mp4",
  "url": "https://...", "bytes": 12345678, "segundos": 84.2,
  "gpu_renderer": "NVIDIA GeForce RTX 4090/PCIe/SSE2", "aviso": null
}
```

If `gpu_renderer` contains `llvmpipe`/`Mesa`, EEVEE ran on CPU and `aviso` explains it. On failure you get `error` and `log_tail`.

## Deploy

1. Build and push the image (or use the CI below):
   ```bash
   docker build -t <user>/blender-render-runpod:latest .
   docker push <user>/blender-render-runpod:latest
   ```
2. Create a RunPod Serverless endpoint with that image on an NVIDIA GPU.
3. Endpoint environment / secrets:

| var | required |
|---|---|
| `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET` | yes |
| `R2_PUBLIC_BASE_URL` | no — if set, returns a public URL instead of a presigned one |
| `PRESIGN_SECONDS` | no — presigned URL lifetime (default 86400) |

4. Test: `python examples/call_endpoint.py scene.blend` (set your endpoint id and API key inside).

## Headless EEVEE (EGL) notes

The image sets `NVIDIA_DRIVER_CAPABILITIES=all` (so the `graphics` capability is mounted), installs the GLVND/EGL libs and registers `/usr/share/glvnd/egl_vendor.d/10_nvidia.json` → `libEGL_nvidia.so.0`. Under WSL2 Docker this falls back to llvmpipe (`EGL_BAD_MATCH`) — expected; test on a real Linux GPU host.

## CI

`.github/workflows/docker.yml` builds and pushes to Docker Hub on `v*` tags. Docker Hub user is `andmarruda`. Add repo secrets `DOCKERHUB_TOKEN` (Docker Hub access token, Read & Write) and `DOCKERHUB_REPOSITORY` (e.g. `blender-render-runpod` or `andmarruda/blender-render-runpod`), then `git tag v0.1.0 && git push --tags`.

## License

MIT
