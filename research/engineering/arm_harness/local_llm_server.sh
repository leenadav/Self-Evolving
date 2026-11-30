#!/usr/bin/env bash
# Local OpenAI-compatible model server for the arm harness's "local" provider (PI task, 2026-11-29).
# Only the flags below are allowed by the gateway's argv allowlist (llm_gateway.SERVER_FLAGS); keep them in step.
# Builds a pinned llama.cpp, fetches a pinned GGUF (sha256 checked) and serves it on 127.0.0.1 only.
# Nothing is sent anywhere: the only network use is the one-time source and model download.
#
#   local_llm_server.sh DIR [PORT]      # DIR holds the build, the model, the pid file and the log
#
# The pid file holds the server's own pid (the script execs it), so the gateway's pid_file gives the CPU
# seconds of inference. Use with a provider entry such as:
#   "local": {"kind": "openai", "local": true, "base": "http://127.0.0.1:8080", "pid_file": "DIR/llama-server.pid",
#             "model_file": "DIR/models/MODEL_FILE", "model_file_sha256": "MODEL_SHA256", "max_output_tokens": 1024,
#             "server_exe_sha256": "contents of DIR/llama-server.sha256",
#             "models": {"MODEL_ALIAS": {}}}
set -euo pipefail
DIR=${1:?usage: local_llm_server.sh DIR [PORT]}
PORT=${2:-8080}
LLAMA_TAG=b12798
LLAMA_COMMIT=98cc730cc8f8f798cf83d22c23a072c205b0e510
MODEL_ALIAS=qwen2.5-coder-7b-instruct-q4_k_m
MODEL_FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf
MODEL_URL=https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main/$MODEL_FILE
MODEL_SHA256=509287f78cb4d4cf6b3843734733b914b2c158e43e22a7f4bf5e963800894d3c
THREADS=${THREADS:-$(nproc)}
CTX=${CTX:-8192}

mkdir -p "$DIR/models"
if [ ! -x "$DIR/llama.cpp/build/bin/llama-server" ]; then
  [ -d "$DIR/llama.cpp" ] || git clone -q --depth 1 --branch "$LLAMA_TAG" https://github.com/ggml-org/llama.cpp "$DIR/llama.cpp"
  got=$(git -C "$DIR/llama.cpp" rev-parse HEAD)
  [ "$got" = "$LLAMA_COMMIT" ] || { echo "llama.cpp commit $got != pinned $LLAMA_COMMIT" >&2; exit 1; }
  cmake -S "$DIR/llama.cpp" -B "$DIR/llama.cpp/build" -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF -DGGML_NATIVE=ON \
        -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF > "$DIR/build.log" 2>&1
  cmake --build "$DIR/llama.cpp/build" -j "$THREADS" --target llama-server llama-bench >> "$DIR/build.log" 2>&1
fi
if [ ! -f "$DIR/models/$MODEL_FILE" ]; then
  curl -sfL -o "$DIR/models/$MODEL_FILE.part" "$MODEL_URL"
  mv "$DIR/models/$MODEL_FILE.part" "$DIR/models/$MODEL_FILE"
fi
got=$(sha256sum "$DIR/models/$MODEL_FILE" | cut -d' ' -f1)
[ "$got" = "$MODEL_SHA256" ] || { echo "model sha256 $got != pinned $MODEL_SHA256" >&2; exit 1; }
# The build is native (-DGGML_NATIVE=ON), so its hash is pinned per build, not across machines: record it once
# and declare it as server_exe_sha256; the gateway compares /proc/<pid>/exe against it.
[ -f "$DIR/llama-server.sha256" ] || sha256sum "$DIR/llama.cpp/build/bin/llama-server" | cut -d' ' -f1 > "$DIR/llama-server.sha256"
echo $$ > "$DIR/llama-server.pid"
# --host 127.0.0.1: loopback only. --alias: the model id the gateway records (with the file hash).
exec "$DIR/llama.cpp/build/bin/llama-server" -m "$DIR/models/$MODEL_FILE" --alias "$MODEL_ALIAS" \
     --host 127.0.0.1 --port "$PORT" -t "$THREADS" -c "$CTX" --parallel 1 --no-webui --jinja >> "$DIR/llama-server.log" 2>&1
