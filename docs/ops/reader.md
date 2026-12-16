# Public reader operations

The gateway has a separate image, identity and IAM policy. Only this service
accepts anonymous requests. Deploy directly on Cloud Run, without another proxy.
Use the canonical hostname for HOST and the private Cloud Run HTTPS origin
without a trailing slash for BACKEND. PROJECT selects a dedicated project.
Keep concurrency and maximum instances at one, minimum zero, request billing,
512 MiB, 1 CPU and a 110 second timeout. Use a private image registry and
build only the gateway directory. Disable public access during commissioning.

The runtime needs Run Invoker on the private service and only
datastore.entities.get and datastore.entities.update on a dedicated Firestore
Native database (default). These permissions apply across the database.
Keep unrelated data out. Before first deployment create gate/state once using
an administrator, with a single string field data containing JSON serialized
from `dict(start=0, until=0, users={}, salt=secrets.token_hex(32))`.
Never reinitialize live counters. Missing state, failed metadata calls and
write conflicts after retries fail closed. No credentials go into the image.
Keep application logs disabled and exclude request logs for the public
service from the default logging sink. Platform and client metadata may remain.

The final forwarded address at direct ingress (IPv4 or IPv6 /64) represents
a network, not a person. Shared egress shares limits. HMAC keys and counters
are stored together, so treat this as pseudonymous data. Expired records are
pruned on subsequent window changes. No query, text, client ID or raw IP is
stored in the counter. No timers are needed. Each request checks Unix time
against recorded deadlines, with a Firestore updateTime precondition for
every reservation before a private request. Failed searches consume quota.
A blocked retry does not change the deadline. A global pause covers discovery
as well as research. Transport errors and queue saturation can precede the
application and may lack a retry time.

Use an authenticated smoke test before opening the gateway. Run
`python -m pytest -q` in an activated environment with the project and pytest
installed. Test both channels separately. Never load test the deployed service.
To close public access with the correct project selected, run
`gcloud run services remove-iam-policy-binding reader --region us-central1 --member=allUsers --role=roles/run.invoker`
and verify anonymous POST returns 401 or 403. Leave the private IAM check enabled.

Check [Cloud Run](https://cloud.google.com/run/pricing),
[Firestore](https://cloud.google.com/firestore/pricing),
[builds](https://cloud.google.com/build/pricing) and
[image storage](https://cloud.google.com/artifact-registry/pricing).
Request billing and free allocations are not a spending cap. Repeated rejected
traffic still consumes compute and may cause database reads. The private
service stages its full index at cold start. Monitor duration, egress,
storage operations and shared billing account usage.
