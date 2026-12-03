// k6 load test with ramp-up / plateau / ramp-down stages.
// Start: k6 run script.js  (Notes API from chapter 6 on port 5600)

import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 20 },   // Ramp-up
    { duration: '1m',  target: 50 },   // Ramp-up
    { duration: '2m',  target: 50 },   // Plateau
    { duration: '20s', target: 0 },    // Ramp-down
  ],
  thresholds: {
    http_req_duration: ['p(95)<300', 'p(99)<800'],
    http_req_failed: ['rate<0.01'],
  },
};

const BASE = __ENV.BASE || 'http://127.0.0.1:5600';

export default function () {
  const list = http.get(`${BASE}/notes`);
  check(list, { 'list 200': (r) => r.status === 200 });

  const payload = JSON.stringify({ title: 'load', body: 'body' });
  const create = http.post(`${BASE}/notes`, payload, {
    headers: { 'Content-Type': 'application/json' },
  });
  check(create, { 'create 201': (r) => r.status === 201 });

  sleep(1);
}
