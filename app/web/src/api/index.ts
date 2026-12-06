import { HttpYuntaApiClient, type YuntaApiClient } from './client';
import { MockYuntaApiClient } from './mockAdapter';

export function createYuntaApiClient(): YuntaApiClient {
  const mode = import.meta.env.VITE_API_MODE;
  if (mode === 'http') {
    return new HttpYuntaApiClient();
  }
  return new MockYuntaApiClient();
}

export type { YuntaApiClient } from './client';
