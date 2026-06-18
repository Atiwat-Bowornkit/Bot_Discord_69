#!/usr/bin/env bash
# exit on error
set -o errexit

# Install Python dependencies
pip install -r requirements.txt

# Download ffmpeg static binary if not already present
if [ ! -f "./ffmpeg" ]; then
    echo "Downloading ffmpeg static binary..."
    curl -L https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz -o ffmpeg.tar.xz
    tar -xf ffmpeg.tar.xz
    # Move binaries to root directory
    mv ffmpeg-*-amd64-static/ffmpeg .
    mv ffmpeg-*-amd64-static/ffprobe .
    # Clean up
    rm -rf ffmpeg-*-amd64-static ffmpeg.tar.xz
    chmod +x ffmpeg ffprobe
    echo "ffmpeg downloaded successfully!"
else
    echo "ffmpeg binary already exists, skipping download."
fi
