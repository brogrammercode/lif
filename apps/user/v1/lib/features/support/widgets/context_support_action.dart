import 'package:user/features/support/widgets/support_mascot.dart';
import 'package:flutter/material.dart';
import 'package:user/components/ui/app_error_snackbar.dart';
import 'package:user/core/state/data_source_scope.dart';
import 'package:user/features/support/models/support_entry_point.dart';
import 'package:user/features/support/pages/support_ticket_page.dart';
import 'package:user/features/support/widgets/support_request_sheet.dart';
import 'package:user/features/user_app/user_app.repo.dart';

Future<void> openSupportRequest(
  BuildContext context, {
  required SupportEntryPoint entryPoint,
  UserAppRepository? repository,
  String? rideId,
}) async {
  final source =
      repository ??
      UserAppRepository(client: DataSourceScope.read(context)?.client);
  final ticket = await showSupportRequestSheet(
    context,
    repository: source,
    entryPoint: entryPoint,
    rideId: rideId,
  );
  if (!context.mounted || ticket == null) return;
  final id = '${ticket['id'] ?? ''}';
  if (id.isEmpty) {
    showAppError(
      context,
      'The request was created but could not be opened. Find it in Help Me.',
    );
    return;
  }
  await Navigator.of(context).push(
    MaterialPageRoute<void>(
      builder: (_) => SupportTicketPage(repository: source, ticketId: id),
    ),
  );
}

class ContextSupportAction extends StatelessWidget {
  final SupportEntryPoint entryPoint;
  final UserAppRepository? repository;
  final String? rideId;
  final bool enabled;

  const ContextSupportAction(
    this.entryPoint, {
    super.key,
    this.repository,
    this.rideId,
    this.enabled = true,
  });

  @override
  Widget build(BuildContext context) => IconButton(
    tooltip: 'Get help',
    onPressed: enabled
        ? () => openSupportRequest(
            context,
            entryPoint: entryPoint,
            repository: repository,
            rideId: rideId,
          )
        : null,
    icon: const SupportMascot(),
  );
}
