import { describe, expect, it } from 'vitest';
import { href, parseRoute } from './routes.js';

describe('parseRoute', () => {
  it('maps addresses to screens', () => {
    expect(parseRoute('')).toEqual({ name: 'workbench' });
    expect(parseRoute('#/')).toEqual({ name: 'workbench' });
    expect(parseRoute('#/chemicals')).toEqual({ name: 'chemicals' });
    expect(parseRoute('#/chemicals/new')).toEqual({ name: 'chemical-new' });
    expect(parseRoute('#/chemicals/12')).toEqual({ name: 'chemical', id: 12 });
    expect(parseRoute('#/chemicals/12/edit')).toEqual({ name: 'chemical-edit', id: 12 });
  });

  it('sends unknown addresses to a safe screen', () => {
    expect(parseRoute('#/nothing')).toEqual({ name: 'workbench' });
    expect(parseRoute('#/chemicals/abc')).toEqual({ name: 'chemicals' });
    expect(parseRoute('#/chemicals/-3')).toEqual({ name: 'chemicals' });
  });

  it('builds the same addresses back', () => {
    expect(parseRoute(href.chemical(7))).toEqual({ name: 'chemical', id: 7 });
    expect(parseRoute(href.editChemical(7))).toEqual({ name: 'chemical-edit', id: 7 });
  });
});
