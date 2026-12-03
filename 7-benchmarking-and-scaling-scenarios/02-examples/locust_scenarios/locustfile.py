"""Realistic user flow for the Notes API.

Start (in the course folder, Notes API from chapter 6 running on port 5600):
    cd 7-benchmarking-and-scaling-scenarios/02-examples/locust_scenarios
    locust -f locustfile.py --host=http://127.0.0.1:5600
"""
from locust import HttpUser, between, task


class NotesUser(HttpUser):
    wait_time = between(0.5, 2.0)

    def on_start(self):
        r = self.client.post("/notes", json={"title": "warm-up", "body": "seed"})
        self.seed_id = r.json().get("id") if r.status_code == 201 else None

    @task(5)
    def list_notes(self):
        self.client.get("/notes")

    @task(3)
    def get_one(self):
        if not self.seed_id:
            return
        # name= groups all IDs into one statistics row.
        with self.client.get(
            f"/notes/{self.seed_id}", name="/notes/{id}", catch_response=True
        ) as r:
            if r.status_code == 404:
                # In-memory state is per worker: with --workers N only the worker
                # that received the POST knows this note. Not a server error.
                r.success()

    @task(1)
    def create_note(self):
        self.client.post("/notes", json={"title": "load", "body": "x" * 200})
