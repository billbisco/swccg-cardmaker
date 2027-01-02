#!/bin/bash
# On a test machine of GitHub: what webapp/Dockerfile.base installs, in the same browser image. Argument: the checkout.
set -e
mkdir -p /usr/local/share/fonts/noto-jp; cp "$1"/assets/fonts/NotoSansJP/* /usr/local/share/fonts/noto-jp/
apt-get update -qq; apt-get install -y -qq --no-install-recommends fonts-dejavu-core git > /dev/null
pip install -q --no-cache-dir --break-system-packages pillow==12.3.0 numpy==2.5.3 playwright==1.56.0 fonttools==4.67.0 brotli
fc-cache -f > /dev/null
git config --global --add safe.directory '*'
