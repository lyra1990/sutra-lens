# Private Streamable HTTP

The existing `sutra-lens mcp` command still uses stdio. For a local HTTP
smoke test with Python 3.12, install the project and run
`SUTRA_LENS_DB=/path/to/index.sqlite python -m sutra_lens.remote`.
This unauthenticated development listener binds to loopback. Keep it there.

## Deploying a personal copy

Use a dedicated Google Cloud project. Check inherited IAM, service agents,
billing and storage policies before uploading anything. Use only data you
have permission to process there. Keep the database outside the checkout.

1. Build the root Dockerfile for linux/amd64. Inspect the build context
   with `gcloud meta list-files-for-upload` before using Cloud Build.
   Use a private Artifact Registry repository in the service region.
2. Put a closed, standalone SQLite snapshot in a dedicated Standard regional
   bucket with uniform access and public access prevention enforced. Use a
   dedicated runtime service account with only Storage Object Viewer on this
   bucket. Check for other project-level storage readers and editors.
3. Deploy a new Cloud Run service with IAM invocation checks enabled, no
   public access, and only the owner as human invoker. Mount the bucket as
   a read-only Cloud Storage volume at `/data`. Set `SUTRA_LENS_DB` to the
   mounted path, `INDEX_SHA256` to its SHA-256 hex digest, and `MCP_HOSTS`
   to the exact service hostname without scheme or path. For the default
   deterministic URL use `SERVICE-PROJECT_NUMBER.REGION.run.app`.
4. Start with request billing, 1 CPU, 4 GiB memory, concurrency 1, minimum
   0 and maximum 1 instance, 120 s timeout. Each cold start copies and
   verifies the entire index into ephemeral memory. Allow room for Python,
   SQLite and mount buffers. Avoid indexes larger than 3 GiB at this size.
   Keep the bucket and service in the same region.
5. Confirm an unauthenticated POST fails at IAM (401 or 403). Then use
   `gcloud run services proxy SERVICE --region REGION --port 8080` as the
   owner. Connect a trusted local Streamable HTTP client to
   `http://127.0.0.1:8080/mcp`. Stop the proxy when done. Alternatively,
   send a fresh Google identity token as a Bearer header to the service
   HTTPS URL plus `/mcp`. Never save tokens in client configuration or logs.

The endpoint accepts stateless POSTs with JSON responses. Initialize, send
the initialized notification, list tools and call `research` with
`{"action":"stats"}`. Search hits include a ref for the context action.
Limits include 16 KiB request bodies, 512 characters per field, offset
0–10000, 50 hits, radius 20, a 12 s SQLite progress deadline and 256 KiB
of result JSON before MCP encoding. Reduce the search scope on timeout.

The server disables application logging. Cloud Run still collects request
metadata. Keep queries in POST bodies and never put private text in URLs,
headers or client identifiers. Only connect clients permitted to receive
the results. Review their own retention settings.

## Costs

In us-central1, check the current [free tier](https://cloud.google.com/free/docs/free-cloud-features)
and [Cloud Run pricing](https://cloud.google.com/run/pricing) across the
billing account. At 4 GiB, 90,000 billed seconds would consume 360,000
GiB-seconds even before other services. Allow for cold starts, storage
operations, retained object versions, builds, image layers, logs and
internet egress. Review usage after deploying and before credits expire.
Scaling to zero does not cap spending.
