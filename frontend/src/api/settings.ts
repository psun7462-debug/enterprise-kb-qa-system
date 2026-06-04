import request from './request';
import type { RuntimeSettings } from '@/types';

export function getRuntimeSettingsApi() {
  return request.get<unknown, RuntimeSettings>('/settings/runtime');
}

