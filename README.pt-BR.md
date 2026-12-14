# blender-runpod-serverless (pt-BR)

Renderiza cenas `.blend` em MP4 na GPU pelo **RunPod Serverless** e envia o vídeo para o **Cloudflare R2**.

- Blender **5.3.0** oficial fixo (render igual ao do PC)
- **EEVEE na GPU NVIDIA sem tela** via EGL; **Cycles + OptiX** como alternativa por requisição
- `.blend` chega em **base64** ou **URL**; as configurações vêm do `input.config`
- Status: **experimental** — falta validar o EEVEE via EGL num worker real

Formato da requisição, tabela de configurações, variáveis do R2, deploy e CI: veja o [README em inglês](README.md).

Dicas rápidas:
- Para arquivos grandes use `blend_url` (URL pré-assinada do R2): o RunPod limita o tamanho do payload e o base64 aumenta ~33%.
- Embuta áudio e imagens antes (`bpy.ops.file.pack_all()`).
- Se `gpu_renderer` vier com `llvmpipe`/`Mesa`, o EEVEE rodou na CPU.
