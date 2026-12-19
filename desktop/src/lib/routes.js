// Screens by address (the part after #), so back, forward and reload work:
//   #/                    workbench
//   #/chemicals           the list          #/chemicals/new       the form
//   #/chemicals/12        one chemical      #/chemicals/12/edit   the form

export function parseRoute(hash) {
  const parts = String(hash ?? '')
    .replace(/^#\/?/, '')
    .split('/')
    .filter(Boolean);
  if (parts[0] !== 'chemicals') return { name: 'workbench' };
  if (parts.length === 1) return { name: 'chemicals' };
  if (parts[1] === 'new') return { name: 'chemical-new' };
  const id = Number(parts[1]);
  if (!Number.isInteger(id) || id < 1) return { name: 'chemicals' };
  return parts[2] === 'edit' ? { name: 'chemical-edit', id } : { name: 'chemical', id };
}

export const href = {
  workbench: '#/',
  chemicals: '#/chemicals',
  newChemical: '#/chemicals/new',
  chemical: (id) => `#/chemicals/${id}`,
  editChemical: (id) => `#/chemicals/${id}/edit`,
};
