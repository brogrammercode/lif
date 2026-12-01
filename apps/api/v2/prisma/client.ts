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
          async create({ model, args, query }) {
            await prepare_entity_data(model, args.data, true, allocateEntityId);
            return query(args);
          },
          async createMany({ model, args, query }) {
            await prepare_entity_data(model, args.data, true, allocateEntityId);
            return query(args);
          },
          async upsert({ model, args, query }) {
            await prepare_entity_data(
              model,
              args.create,
              true,
              allocateEntityId,
            );
            await prepare_entity_data(
              model,
              args.update,
              false,
              allocateEntityId,
            );
            return query(args);
          },
          async createManyAndReturn({ model, args, query }) {
            await prepare_entity_data(model, args.data, true, allocateEntityId);
            return query(args);
          },
          async update({ model, args, query }) {
            await prepare_entity_data(
              model,
              args.data,
              false,
              allocateEntityId,
            );
            return query(args);
          },
          async updateMany({ model, args, query }) {
            await prepare_entity_data(
              model,
              args.data,
              false,
              allocateEntityId,
            );
            return query(args);
          },
          async updateManyAndReturn({ model, args, query }) {
            await prepare_entity_data(
              model,
              args.data,
              false,
              allocateEntityId,
            );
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
