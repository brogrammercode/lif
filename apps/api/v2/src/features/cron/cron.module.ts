import { SupportModule } from '../support/support.module.js';
import { Module } from '@nestjs/common';
import { WalletModule } from '../wallet/wallet.module.js';
import { CronController } from './cron.controller.js';
import { CronJobs } from './cron.jobs.js';
import { EngagementModule } from '../engagement/engagement.module.js';

@Module({
  imports: [WalletModule, SupportModule, EngagementModule],
  controllers: [CronController],
  providers: [CronJobs],
})
export class CronModule {}
