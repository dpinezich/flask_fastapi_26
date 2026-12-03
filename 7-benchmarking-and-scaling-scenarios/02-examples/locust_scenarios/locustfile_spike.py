"""Spike scenario: short load spike without think time.

Start:
    locust -f locustfile_spike.py --host=http://127.0.0.1:5600 \
      --users 200 --spawn-rate 200 --run-time 30s --headless --csv=spike
"""
from locust import HttpUser, constant, task


class SpikeUser(HttpUser):
    # No think time: every user fires off the next request immediately.
    # This simulates a sudden load spike (e.g. a newsletter link).
    wait_time = constant(0)

    @task(5)
    def list_notes(self):
        self.client.get("/notes")

    @task(1)
    def create_note(self):
        self.client.post("/notes", json={"title": "spike", "body": "x" * 50})
