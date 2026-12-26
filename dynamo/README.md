# NVIDIA AI Dynamo

[NVIDIA AI Dynamo](https://github.com/ai-dynamo/dynamo) is a datacenter-scale LLM inference framework with disaggregated prefill/decode serving support.

This community backend specification covers **non-disaggregated single-node deployment** via GPUStack's `CustomServer`.

## Default Behavior

- Starts both `dynamo.vllm` and `dynamo.frontend` inside the same container using `--discovery-backend file` (no external `etcd` service required).
- Isolates `DYN_FILE_KV` per launch with `mktemp -d` and removes the temporary directory on exit.
- Exposes the OpenAI-compatible HTTP API on `{{worker_ip}}:{{port}}` and uses `/health` for readiness probing.
- Does not enable `--trust-remote-code` by default; pass it explicitly via `backend_parameters` if required by a model.
- Forwards user `backend_parameters` to `dynamo.vllm`.

## Requirements

- NVIDIA CUDA GPU (`custom_framework: cuda`).
- Image: `nvcr.io/nvidia/ai-dynamo/vllm-runtime:1.3.0` (compatible with newer `vllm-runtime` tags such as `1.6.1`).

## Limitations

- Single-node, non-disaggregated serving only. Multi-node Dynamo + NIXL prefill/decode disaggregation is tracked separately in `gpustack/gpustack`.
- Verified end-to-end against `ai-dynamo/vllm-runtime:1.6.1` with `Qwen/Qwen3-0.6B`; `1.3.0` has not been live-tested in this environment.
