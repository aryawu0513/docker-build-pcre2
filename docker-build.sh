#!/bin/bash

set -eu

IMAGE=build-pcre2
podman build . -t $IMAGE --build-arg uid=$UID
