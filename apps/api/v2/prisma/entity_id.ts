import { Prisma } from '@prisma/client';

const MODELS = new Map(
  Prisma.dmmf.datamodel.models.map((model) => [model.name, model]),
);
const records = (value: unknown): Record<string, unknown>[] =>
  (Array.isArray(value) ? value : [value]).filter(
    (item): item is Record<string, unknown> =>
      item !== null && typeof item === 'object' && !Array.isArray(item),
  );

export const prepare_entity_data = async (
  modelName: string,
  value: unknown,
  creating: boolean,
  allocate: () => Promise<string>,
): Promise<void> => {
  const model = MODELS.get(modelName);
  if (!model) return;
  for (const data of records(value)) {
    if (
      creating &&
      !data.id &&
      model.fields.some(
        (field) => field.name === 'id' && field.type === 'String',
      )
    ) {
      data.id = await allocate();
    }
    for (const relation of model.fields.filter(
      (field) => field.kind === 'object' && field.relationName,
    )) {
      for (const operation of records(data[relation.name])) {
        await prepare_entity_data(
          relation.type,
          operation.create,
          true,
          allocate,
        );
        for (const batch of records(operation.createMany))
          await prepare_entity_data(relation.type, batch.data, true, allocate);
        for (const entry of records(operation.connectOrCreate))
          await prepare_entity_data(
            relation.type,
            entry.create,
            true,
            allocate,
          );
        for (const entry of records(operation.upsert)) {
          await prepare_entity_data(
            relation.type,
            entry.create,
            true,
            allocate,
          );
          await prepare_entity_data(
            relation.type,
            entry.update,
            false,
            allocate,
          );
        }
        for (const entry of records(operation.update))
          await prepare_entity_data(
            relation.type,
            entry.data ?? entry,
            false,
            allocate,
          );
        for (const entry of records(operation.updateMany))
          await prepare_entity_data(relation.type, entry.data, false, allocate);
      }
    }
  }
};
