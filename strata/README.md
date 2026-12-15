# Strata

[Strata](https://github.com/Niko1221/Strata) runs quantized language models and
serves OpenAI-compatible chat completions. This [community backend](./spec.yaml)
uses the upstream `ghcr.io/niko1221/strata:0.2.29-cuda13` image. The tested
configuration serves text on one GPU with an 8,192-token context and one
concurrent request.

## Known limitations

| GPUStack v2.3.1 | Impact | Workaround |
| --- | --- | --- |
| Scheduling | The [weight scanner](https://github.com/gpustack/gpustack/blob/v2.3.1/gpustack/scheduler/calculator.py#L1252) skips `.strata` files. GPUStack can place more replicas on a GPU than it can run. | Set both memory claims in bytes for each deployment. See the [measured example](#size-a-replica). |
| Chat Playground | The UI can drop text after SSE keep-alive comments even when the gateway returns a complete response. See [GPUStack #7119](https://github.com/gpustack/gpustack/issues/7119). | Use an SSE client that ignores comment lines or send `"stream": false` to `/v1/chat/completions` until your GPUStack build includes the [UI fix](https://github.com/gpustack/gpustack-ui/pull/1593). |

## Deploy with GPUStack

1. Prepare a Linux x86-64 Docker worker with one [supported NVIDIA RTX GPU](https://github.com/Niko1221/Strata/blob/v0.2.29/docs/DOCKER.md),
   driver 580 or newer and NVIDIA Container Toolkit.
2. Put one model pack and its tokenizer in a directory visible to the worker
   and inference container at the same path. For example, download
   `Inkling-2-Mini-SQ-10.strata` and `tokenizer.json` from
   [Inkling 2 Mini](https://huggingface.co/strata-engine/Inkling-2-Mini-Strata)
   into `/models/inkling-2-mini`. The directory can be read-only. Give each
   instance a writable `/data` directory for Strata's runtime state.
3. Enable **Strata** in the community inference backend catalog. Create an LLM
   deployment using **Local Path**, point it at the model directory and select
   **Strata** with version `0.2.29-cuda13`. Start with one replica.
4. Configure [access](#configure-access) and [memory claims](#size-a-replica)
   in the model environment **before starting the deployment**. GPUStack
   supplies the model path and port. Use environment variables for
   [Strata settings](https://github.com/Niko1221/Strata/blob/v0.2.29/tools/docker/entrypoint.sh)
   such as `CONTEXT` and `PARALLEL`.

## Configure access

The image listens on all interfaces and generates or reuses its own API key
by default. A successful `/health` check alone does not confirm that GPUStack
can access `/v1/models` or run inference. Strata can return HTTP 401 if its key
differs from the credentials sent upstream.

For the tested single-worker setup, first restrict the worker's model service
port range to trusted callers. **Never expose an unauthenticated model port to
the public network.** On that isolated deployment, set the following model
environment variables. Replace the example host with the hostname or IP of
the GPUStack UI, without a scheme or port.

```yaml
API_KEY: "none"
STRATA_ALLOWED_HOSTS: "gpu.example.org"
```

This disables Strata's own key check. Clients still authenticate to the
GPUStack gateway. Strata checks browser origins separately, so an unlisted
UI host can cause HTTP 403 even when API clients work.

## Size a replica

For **Inkling 2 Mini SQ-10 on an RTX A4000** with the defaults in this spec,
set the following model environment variables. The two claims reserve
13 GiB of GPU memory and 6 GiB of host memory per replica in the scheduler.

```yaml
GPUSTACK_MODEL_VRAM_CLAIM: "13958643712"
GPUSTACK_MODEL_RAM_CLAIM: "6442450944"
```

With the 9.75 GiB pack, all experts on the GPU, vision and drafting off, and
tuning skipped, the card used 12,643 MiB during short chat tests. GPUStack
v2.3.1's automatic estimate was only 2 GiB of VRAM on this directory.
The claims guide placement and do not enforce runtime limits. Measure peak
usage again when changing the pack, context length, concurrency or CPU offload.

## Verify inference

Once the replica is running, test the deployed route through the GPUStack
gateway. Set `GPUSTACK_URL` to the server base URL, `GPUSTACK_API_KEY` to a
GPUStack client key and `MODEL` to the route name.

```sh
curl -fsS "${GPUSTACK_URL}/v1/chat/completions" \
  -H "Authorization: Bearer ${GPUSTACK_API_KEY}" \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"${MODEL}\",\"messages\":[{\"role\":\"user\",\"content\":\"What is 19 + 23?\"}],\"stream\":false}"
```

The [Strata icon](https://github.com/Niko1221/Strata/blob/v0.2.29/app/desktop/src-tauri/icons/128x128.png)
is distributed under the [upstream MIT license](./logo.LICENSE).
