FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive \
    NVIDIA_VISIBLE_DEVICES=all \
    NVIDIA_DRIVER_CAPABILITIES=all \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl xz-utils python3 python3-pip \
      libegl1 libgl1 libglvnd0 libglx0 libopengl0 libx11-6 libxi6 libxxf86vm1 \
      libxfixes3 libxrender1 libxkbcommon0 libxkbcommon-x11-0 libsm6 libice6 \
      libgomp1 libwayland-client0 libwayland-egl1 libdbus-1-3 libvulkan1 \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir --break-system-packages runpod boto3 requests

RUN mkdir -p /opt/blender && \
    curl -fL https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz \
    | tar -xJ -C /opt/blender --strip-components=1 && \
    /opt/blender/blender --version

RUN mkdir -p /usr/share/glvnd/egl_vendor.d && \
    printf '{\n  "file_format_version": "1.0.0",\n  "ICD": { "library_path": "libEGL_nvidia.so.0" }\n}\n' \
    > /usr/share/glvnd/egl_vendor.d/10_nvidia.json

COPY handler.py render_mp4.py /opt/render/
CMD ["python3", "-u", "/opt/render/handler.py"]
