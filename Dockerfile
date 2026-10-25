# A06 EChecker 服务镜像（E4 骨架）。
#
# 基础镜像按内容摘要固定：标签是可变的指针，digest 由镜像内容计算，升级只改这一行。
# 下面的 digest 在 2026-10-07 由内网可达的镜像源解析得到：
#
#   docker pull python:3.13-slim
#   docker image inspect python:3.13-slim --format '{{json .RepoDigests}}'
#
# 该镜像源代理 Docker Hub，摘要按内容寻址；本机无法直连 registry-1.docker.io，
# 因此未能与 Docker Hub 的摘要直接比对，服务器上应复核一次（有 buildx 时用
# `docker buildx imagetools inspect python:3.13-slim`，没有时用上面两条命令）。
# 解析过程与证据见 evidence/e4/20261007T035414Z-wsl2-ubuntu22.04-amd64-docker/。
ARG BASE_IMAGE=python:3.13-slim@sha256:bf44cdfcb76cd3b41e879bc058fc37ec5872002ccfde7fcb765e218cde0cd79c
FROM ${BASE_IMAGE}
ARG SERVICE=echecker

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      gcc make libc6-dev strace git ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && dpkg-query -W -f='${Package}=${Version}\n' \
      gcc make libc6-dev strace git \
      > /opt/toolchain.lock

# 依赖按哈希安装：锁文件里每个包都带 sha256，装错版本会直接失败。
COPY requirements-dev.lock /tmp/requirements-dev.lock
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements-dev.lock \
 && rm -f /tmp/requirements-dev.lock

RUN useradd --uid 10001 --create-home app \
 && install -d -o app -g app /app
COPY --chown=app:app services/${SERVICE}/ /app/
# echecker/smoke.py 以仓库根为基准读取 E2 样例（Path(__file__).parents[3]），
# 镜像内的等价路径就是 /contracts/examples/incremental-check。
COPY --chown=app:app contracts/examples/incremental-check/ /contracts/examples/incremental-check/
COPY --chown=app:app experiments/e3/fixtures/md-rd/ /fixtures/md-rd/
COPY scripts/secret_scan.py /scripts/secret_scan.py
COPY scripts/run_container.py /scripts/run_container.py

WORKDIR /app
USER app
ENV PYTHONPATH=/app
ENV E4_SERVICE=${SERVICE}

CMD ["python", "-c", "import os,runpy,sys; service=os.environ['E4_SERVICE']; sys.argv=['buildchecker','info'] if service == 'buildchecker' else ['echecker.smoke']; runpy.run_module('buildchecker.cli' if service == 'buildchecker' else 'echecker.smoke', run_name='__main__')"]
