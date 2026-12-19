import { describe, expect, it } from 'vitest';
import { resolveBase } from './api.js';

describe('resolveBase', () => {
  it('uses the address the Windows app gives', () => {
    expect(resolveBase('http://127.0.0.1:51234', '/api')).toBe('http://127.0.0.1:51234');
  });

  it('falls back to VITE_API_BASE, then to /api', () => {
    expect(resolveBase(undefined, 'http://localhost:8000')).toBe('http://localhost:8000');
    expect(resolveBase(undefined, undefined)).toBe('/api');
    expect(resolveBase('', '')).toBe('/api');
  });

  it('drops a trailing slash', () => {
    expect(resolveBase('http://127.0.0.1:51234/', undefined)).toBe('http://127.0.0.1:51234');
  });
});
