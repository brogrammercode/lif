import { SupportModule } from '../support/support.module.js';
import { Module } from '@nestjs/common';
import { WalletModule } from '../wallet/wallet.module.js';
import { CronController } from './cron.controller.js';
import { CronJobs } from './cron.jobs.js';

@Module({
  imports: [WalletModule, SupportModule],
  controllers: [CronController],
  providers: [CronJobs],
})
export class CronModule {}
