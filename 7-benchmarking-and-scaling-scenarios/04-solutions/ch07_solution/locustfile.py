"""Sample solution: realistic Notes load test with a seed."""
from locust import HttpUser, between, task


class NotesUser(HttpUser):
    wait_time = between(0.5, 2.0)

    def on_start(self):
        r = self.client.post(
            "/notes", json={"title": "seed", "body": "seeded in on_start"}
        )
        if r.status_code == 201:
            self.seed_id = r.json().get("id")
        else:
            self.seed_id = None

    @task(5)
    def list_notes(self):
        self.client.get("/notes")

    @task(1)
    def create_note(self):
        self.client.post("/notes", json={"title": "x", "body": "y"})
