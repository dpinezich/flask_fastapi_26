"""Baseline for task 1: as much load as possible on GET /notes.

No think time (constant(0)): each user sends the next request as soon as the
response arrives. FastHttpUser is Locust's faster HTTP client, so the load
generator does not become the bottleneck before the API does.

Start in the course folder (Notes API running on port 5600):
    locust -f 7-benchmarking-and-scaling-scenarios/03-exercises/locustfile_baseline.py \
      --host=http://127.0.0.1:5600 \
      --users 20 --spawn-rate 20 --run-time 20s --headless --only-summary
"""
from locust import FastHttpUser, constant, task


class BaselineUser(FastHttpUser):
    wait_time = constant(0)

    @task
    def list_notes(self):
        self.client.get("/notes")
