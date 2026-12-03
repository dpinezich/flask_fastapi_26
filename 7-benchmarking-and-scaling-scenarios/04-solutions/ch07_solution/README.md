# Chapter 7 — Sample solution

Contains:

- `locustfile.py`: realistic scenario with a seed (task 3)
- `health_checks.py`: `livez`/`readyz` with and without a DB (task 4)
- `answers.md`: table of measurements and answers to the open questions

There are no code artefacts for tasks 1, 2 and 5; they consist of
measurement results and verification shell commands, which are
documented in `answers.md`.

The solution load-tests the Notes API from chapter 6 on port 5600 (start command in
`03-exercises/ch07_exercise.md`, task 1). All commands start in the course folder
(`flask-fastapi-en-<version>/`) with the course venv active:

```bash
locust -f 7-benchmarking-and-scaling-scenarios/04-solutions/ch07_solution/locustfile.py \
  --host=http://127.0.0.1:5600 \
  --users 50 --spawn-rate 10 --run-time 1m --headless
```
