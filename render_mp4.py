# Chamado pelo handler: blender -b cena.blend -P render_mp4.py -- saida.mp4 '<json config>'
import sys, json, time, bpy

args = sys.argv[sys.argv.index("--") + 1:]
out, cfg = args[0], json.loads(args[1] if len(args) > 1 else "{}")
scene = bpy.context.scene
r = scene.render

# --- Motor (EEVEE padrão; CYCLES = plano B) ---
engine = cfg.get("engine")
if engine:
    r.engine = {"EEVEE": "BLENDER_EEVEE", "CYCLES": "CYCLES"}.get(engine.upper(), engine)
if r.engine == "CYCLES":
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = cfg.get("cycles_device", "OPTIX")
    p.get_devices()
    for d in p.devices:
        d.use = d.type != "CPU"
    scene.cycles.device = "GPU"
    scene.cycles.use_denoising = cfg.get("denoise", True)
    if "samples" in cfg:
        scene.cycles.samples = int(cfg["samples"])
elif "samples" in cfg:
    scene.eevee.taa_render_samples = int(cfg["samples"])

# --- Imagem / tempo (só muda o que vier no input) ---
for k_in, k_r in [("resolution_x", "resolution_x"), ("resolution_y", "resolution_y"),
                  ("resolution_percentage", "resolution_percentage"), ("fps", "fps")]:
    if k_in in cfg:
        setattr(r, k_r, int(cfg[k_in]))
if "fps_base" in cfg:
    r.fps_base = float(cfg["fps_base"])
if "frame_start" in cfg:
    scene.frame_start = int(cfg["frame_start"])
if "frame_end" in cfg:
    scene.frame_end = int(cfg["frame_end"])

# --- Vídeo ---
r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"
ff = r.ffmpeg
ff.format = cfg.get("container", "MPEG4")
ff.codec = cfg.get("codec", "H264")
ff.constant_rate_factor = cfg.get("crf", "HIGH")
ff.ffmpeg_preset = cfg.get("preset", "GOOD")
ff.audio_codec = cfg.get("audio_codec", "AAC")
ff.audio_bitrate = int(cfg.get("audio_bitrate", 192))
ff.audio_channels = cfg.get("audio_channels", "MONO")
r.use_file_extension = False
r.filepath = out

print(f"RENDER engine={r.engine} {r.resolution_x}x{r.resolution_y}@{r.resolution_percentage}% "
      f"fps={r.fps}/{r.fps_base} frames={scene.frame_start}-{scene.frame_end}", flush=True)
t0 = time.time()
bpy.ops.render.render(animation=True)
print(f"TEMPO_RENDER {time.time() - t0:.1f}", flush=True)
try:
    import gpu
    print("GPU_RENDERER", gpu.platform.renderer_get(), flush=True)
except Exception as e:
    print("GPU_RENDERER erro:", e, flush=True)
