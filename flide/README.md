# Flide

[Flide](https://github.com/OmniJev/Flide) serves Jev-style decision models.
A request supplies a shared input and one or more typed questions, such as a
choice, a yes/no question (`noul`), or a score. See the [Flide documentation](https://docs.flide.org/)
for supported checkpoints, media inputs, and model-specific options.

## Deploy in GPUStack

Use GPUStack 2.3.1 or later for the Decision category and `/v1/systemone` routing.

- Select **Flide** as the backend and **Decision** as the model category
  (`"categories": ["decision"]` in the deployment API).
- Use a supported Hugging Face model such as `OmniJev/OneJev1.6-0.8B`, with
  `onejev` as the deployment name. Select one compatible GPU to start. For
  checkpoints that support tensor parallelism, set `--tp` to match the GPUs
  allocated to each replica.
- Select an image version that matches the worker:

  | Backend version | Worker |
  | --- | --- |
  | `0.2.5-cuda` (default) | NVIDIA with driver 580 or newer, Linux amd64 or arm64 |
  | `0.2.5-cu126` | NVIDIA with a CUDA 12.6-compatible driver, Linux amd64 |
  | `0.2.5-rocm` | AMD Instinct with ROCm 7.2 support, Linux amd64 |

The corresponding `0.2.3-cuda`, `0.2.3-cu126`, and `0.2.3-rocm` versions
remain available for existing deployments.

GPUStack passes the checkpoint path, assigned port, and served model name to
`flide serve`. The worker checks `GET /health` for readiness. Flide also
exposes `GET /v1/models` directly on the worker.

## Make a decision request

Set `GPUSTACK_URL` to the GPUStack server URL and `GPUSTACK_API_KEY` to your
GPUStack API key. Use the model route name in the request.

```bash
curl -fsS "$GPUSTACK_URL/v1/systemone" \
  -H "Authorization: Bearer $GPUSTACK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "onejev",
    "state": "The customer was charged twice for one order.",
    "questions": {
      "team": {
        "type": "choice",
        "instructions": "Which team should handle the ticket?",
        "criteria": {"billing": "Payment and invoice issues", "technical": "Product issues"}
      }
    }
  }'
```

The response includes the selected team and probabilities for both choices.
