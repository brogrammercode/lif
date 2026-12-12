import { PrismaClient, Prisma } from '@prisma/client';
import { DATABASE_TRANSACTION_OPTIONS } from '../src/core/constants.js';
import { prepare_entity_data } from './entity_id.js';
import { config } from '../src/core/config.js';
import { database_connection_url } from '../src/infra/database/connection_url.js';
const prisma_base = new PrismaClient({
  datasourceUrl: database_connection_url(config.DB_STRING),
  transactionOptions: DATABASE_TRANSACTION_OPTIONS,
});
async function allocateEntityId() {
  const [row] = await prisma_base.$queryRaw<
    { id: string }[]
  >`SELECT next_entity_id() AS id`;
  return row!.id;
}
export const prisma = prisma_base.$extends(
  Prisma.defineExtension((client) =>
    client.$extends({
      query: {
        $allModels: {
          async $allOperations({ model, operation, args, query }) {
            // Prisma types this hook to operations common to every model.
            // Runtime calls also include writes on models without geometry.
            const fields = args as Record<string, unknown>;
            switch (String(operation)) {
              case 'create':
              case 'createMany':
              case 'createManyAndReturn':
              case 'update':
              case 'updateMany':
              case 'updateManyAndReturn':
                await prepare_entity_data(
                  model,
                  fields.data,
                  operation.startsWith('create'),
                  allocateEntityId,
                );
                break;
              case 'upsert':
                await prepare_entity_data(
                  model,
                  fields.create,
                  true,
                  allocateEntityId,
                );
                await prepare_entity_data(
                  model,
                  fields.update,
                  false,
                  allocateEntityId,
                );
                break;
            }
            return query(args);
          },
        },
      },
    }),
  ),
);
export type AppPrismaClient = typeof prisma;
export type TransactionClient = Omit<
  AppPrismaClient,
  '$extends' | '$transaction' | '$connect' | '$disconnect' | '$on' | '$use'
>;
export const disconnect_database = async (): Promise<void> => {
  await prisma.$disconnect();
};
