let last = 1795860000000;
export const fixtureEntityId = () => ({
  rows: [{ id: String(++last) }],
  rowCount: 1,
});
