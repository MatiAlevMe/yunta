import { HttpYuntaApiClient, type YuntaApiClient } from './client';
import { MockYuntaApiClient } from './mockAdapter';

export function createYuntaApiClient(
  contractorAccess: string = '',
  workerAccess: string = '',
): YuntaApiClient {
  const mode = import.meta.env.VITE_API_MODE;
  if (mode === 'http') {
    return new HttpYuntaApiClient(contractorAccess, workerAccess);
  }
  return new MockYuntaApiClient();
}

export type { YuntaApiClient } from './client';
