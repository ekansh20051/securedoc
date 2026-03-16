#!/usr/bin/env bash
set -e

MODEL_NAME="${OLLAMA_MODEL:-llama3.2}"

echo "Ensuring Ollama model '${MODEL_NAME}' is available..."

until curl -sSf "${OLLAMA_HOST:-http://ollama:11434}/api/tags" >/dev/null 2>&1; do
  echo "Waiting for Ollama server..."
  sleep 3
done

echo "Pulling model '${MODEL_NAME}' if not already present..."
ollama pull "${MODEL_NAME}" || true

echo "Model setup complete."

