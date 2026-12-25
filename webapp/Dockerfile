# SWCCG Card Maker render service: the base image plus this checkout. .dockerignore lists what goes in.
#   docker build -f webapp/Dockerfile.base -t swccg-cardmaker-base .     (once, and when that file changes)
#   docker build -f webapp/Dockerfile -t swccg-cardmaker .
ARG BASE=swccg-cardmaker-base
FROM ${BASE}
COPY . ./
