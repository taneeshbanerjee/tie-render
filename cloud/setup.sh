#!/usr/bin/env bash
set -e
sudo apt-get update -qq
sudo apt-get install -y -qq xvfb libgl1-mesa-dri libglx-mesa0 libglu1-mesa libxi6 libxrender1 libxkbcommon0 libsm6 libxxf86vm1 libxfixes3 libegl1 libxkbcommon-x11-0 libx11-6 libxext6 ffmpeg >/dev/null
if [ ! -x blender/blender ]; then
  curl -sSL -o blender.tar.xz https://download.blender.org/release/Blender3.6/blender-3.6.23-linux-x64.tar.xz
  mkdir -p blender && tar -xf blender.tar.xz -C blender --strip-components=1 && rm blender.tar.xz
fi
echo "cores: $(nproc)  ram: $(free -g | awk '/Mem:/{print $2}') GB"
./blender/blender --version | head -1
