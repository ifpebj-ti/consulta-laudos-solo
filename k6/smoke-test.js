/**
 * C4 — Smoke test k6 para o ciclo básico da API.
 *
 * Uso local:
 *   k6 run k6/smoke-test.js -e BASE_URL=http://localhost:8000/api
 *
 * Uso na CI (variável BASE_URL injetada pelo job):
 *   k6 run k6/smoke-test.js -e BASE_URL=$BASE_URL
 *
 * Thresholds:
 *   - 95% das requisições abaixo de 500 ms
 *   - Taxa de erros HTTP abaixo de 5%
 */

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const taxaErros = new Rate('erros_http');
const latencia = new Trend('latencia_ms', true);

export const options = {
  vus: 5,
  duration: '30s',
  thresholds: {
    http_req_duration: ['p(95)<500'],
    erros_http: ['rate<0.05'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000/api';

// Dados de fixture (nunca dados reais de produção)
const PROTOCOLO_FIXTURE = '20101.2306';
const CPF_FIXTURE = '52998224725';

export default function () {
  // 1. Health check
  const r1 = http.get(`${BASE_URL}/health`);
  latencia.add(r1.timings.duration);
  taxaErros.add(r1.status >= 400);
  check(r1, {
    'health: status 200': (r) => r.status === 200,
    'health: campo status presente': (r) => JSON.parse(r.body).status === 'ok',
  });

  sleep(0.2);

  // 2. Login de cliente com dados de fixture (apenas valida a cadência e o 200)
  const r2 = http.post(
    `${BASE_URL}/auth/cliente`,
    JSON.stringify({ protocolo: PROTOCOLO_FIXTURE, cpf: CPF_FIXTURE }),
    { headers: { 'Content-Type': 'application/json' } }
  );
  latencia.add(r2.timings.duration);
  taxaErros.add(r2.status >= 500); // 401 é esperado se fixture não existir
  check(r2, {
    'auth/cliente: não é 5xx': (r) => r.status < 500,
  });

  sleep(0.3);

  // 3. Requisição sem autenticação deve retornar 401/403, nunca 5xx
  const r3 = http.get(`${BASE_URL}/laudos`);
  latencia.add(r3.timings.duration);
  taxaErros.add(r3.status >= 500);
  check(r3, {
    'GET /laudos sem auth: não é 5xx': (r) => r.status < 500,
    'GET /laudos sem auth: 401 ou 403': (r) => [401, 403].includes(r.status),
  });

  sleep(0.5);
}
