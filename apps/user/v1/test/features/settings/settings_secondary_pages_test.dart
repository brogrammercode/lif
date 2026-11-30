import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:user/components/ui/liquid_glass.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/core/color.dart';
import 'package:user/features/emergency/pages/emergency_contacts_page.dart';
import 'package:user/features/notifications/pages/notifications_page.dart';
import 'package:user/features/payments/pages/payment_methods_page.dart';
import 'package:user/features/settings/controllers/settings_controller.dart';
import 'package:user/features/support/controllers/support_request_controller.dart';
import 'package:user/features/support/models/support_entry_point.dart';
import 'package:user/features/support/pages/faq_page.dart';
import 'package:user/features/support/pages/support_page.dart';
import 'package:user/features/support/pages/support_ticket_page.dart';
import 'package:user/features/support/widgets/context_support_action.dart';
import 'package:user/features/user_app/user_app.repo.dart';

class FakeSecondarySettingsRepository extends UserAppRepository {
  List<Map<String, dynamic>> notificationRows = [
    {
      'id': 'notification-a',
      'type': 'ACCOUNT',
      'title': 'Account review complete',
      'body': 'Your account review has been completed.',
      'read_at': null,
      'created_at': '2026-10-31T08:00:00.000Z',
      'data': <String, dynamic>{},
    },
  ];
  List<Map<String, dynamic>> contactRows = [];
  List<Map<String, dynamic>> paymentRows = [];
  Future<void>? sendDelay;
  List<Map<String, dynamic>> ticketRows = [
    {
      'id': 'support-ticket-12345678',
      'subject': 'Pickup concern',
      'status': 'WAITING_FOR_USER',
      'priority': 'HIGH',
      'created_at': '2026-10-30T08:00:00.000Z',
      'updated_at': '2026-10-31T08:00:00.000Z',
      'messages': [
        {
          'id': 'message-a',
          'author_id': 'user-a',
          'body': 'I need help with a pickup.',
          'created_at': '2026-10-30T08:00:00.000Z',
        },
        {
          'id': 'message-b',
          'author_id': 'admin-a',
          'body': 'Please share the ride reference.',
          'created_at': '2026-10-31T08:00:00.000Z',
        },
      ],
    },
  ];
  int createdContacts = 0;
  int updatedContacts = 0;
  int createdPayments = 0;
  int createdTickets = 0;
  int sentMessages = 0;
  Map<String, dynamic>? createdTicketInput;

  @override
  Future<List<Map<String, dynamic>>> notifications() async => notificationRows;

  @override
  Future<void> readNotification(String id) async {
    notificationRows.firstWhere((row) => row['id'] == id)['read_at'] =
        DateTime.now().toIso8601String();
  }

  @override
  Future<List<Map<String, dynamic>>> emergencyContacts() async => contactRows;

  @override
  Future<void> addEmergencyContact(Map<String, dynamic> input) async {
    createdContacts++;
    contactRows = [
      ...contactRows,
      {
        'id': 'contact-$createdContacts',
        ...input,
        'created_at': '2026-10-31T08:00:00.000Z',
      },
    ];
  }

  @override
  Future<void> updateEmergencyContact(
    String id,
    Map<String, dynamic> input,
  ) async {
    updatedContacts++;
    contactRows = [
      for (final row in contactRows)
        if (row['id'] == id) {'id': id, ...input} else row,
    ];
  }

  @override
  Future<void> deleteEmergencyContact(String id) async {
    contactRows = contactRows.where((row) => row['id'] != id).toList();
  }

  @override
  Future<List<Map<String, dynamic>>> paymentMethods() async => paymentRows;

  @override
  Future<void> addPaymentMethod(Map<String, dynamic> input) async {
    createdPayments++;
    paymentRows = [
      {
        'id': 'payment-$createdPayments',
        ...input,
        'created_at': '2026-10-31T08:00:00.000Z',
      },
    ];
  }

  @override
  Future<void> deletePaymentMethod(String id) async {
    paymentRows = paymentRows.where((row) => row['id'] != id).toList();
  }

  @override
  Future<Map<String, dynamic>> supportContacts() async => {
    'support_phone': '+911234567890',
    'support_email': 'help@example.test',
    'support_hours': '9 AM to 8 PM',
  };

  @override
  Future<List<Map<String, dynamic>>> supportTickets({int page = 1}) async =>
      ticketRows.skip((page - 1) * 50).take(50).toList();

  @override
  Future<Map<String, dynamic>> supportTicket(String id) async =>
      ticketRows.firstWhere((ticket) => ticket['id'] == id);

  @override
  Future<Map<String, dynamic>> profile() async => {'id': 'user-a'};

  @override
  Future<Map<String, dynamic>> createSupportTicket(
    Map<String, dynamic> input, {
    String? requestKey,
  }) async {
    createdTickets++;
    createdTicketInput = input;
    ticketRows = [
      {
        'id': 'new-ticket-$createdTickets',
        'subject': input['subject'],
        'status': 'OPEN',
        'priority': input['priority'],
        'created_at': '2026-10-31T08:00:00.000Z',
        'updated_at': '2026-10-31T08:00:00.000Z',
        'messages': [
          {
            'id': 'new-message-$createdTickets',
            'author_id': 'user-a',
            'body': input['body'],
            'created_at': '2026-10-31T08:00:00.000Z',
          },
        ],
      },
      ...ticketRows,
    ];
    return ticketRows.first;
  }

  @override
  Future<List<Map<String, dynamic>>> publishedSupportFaqs(
    String locale, {
    int page = 1,
  }) async => [
    {
      'question': 'How do I update my display name?',
      'answer': 'Open Edit Profile.',
    },
  ];

  int handoffs = 0;

  @override
  Future<void> updateSupportState(
    String id,
    String action, {
    String? body,
    String? messageId,
  }) async {
    final ticket = ticketRows.firstWhere((row) => row['id'] == id);
    if (action == 'READ') return;
    final messages = List<Map<String, dynamic>>.from(
      ticket['messages'] as List,
    );
    if (body != null) {
      messages.add({
        'id': 'final-message',
        'sender_kind': 'USER',
        'body': body,
      });
    }
    ticket['close_requested_by'] = action == 'REQUEST_CLOSE' ? 'USER' : null;
    if (action == 'CONFIRM_CLOSE') ticket['status'] = 'CLOSED';
    messages.add({
      'id': 'closing-$action',
      'sender_kind': 'SYSTEM',
      'body': action == 'REQUEST_CLOSE'
          ? 'Closure requested.'
          : 'This ticket was closed.',
    });
    ticket['messages'] = messages;
  }

  @override
  Future<void> rateSupportAnswer(
    String ticketId,
    String messageId,
    bool helpful,
  ) async {
    final ticket = ticketRows.firstWhere((row) => row['id'] == ticketId);
    final messages = ticket['messages'] as List<Map<String, dynamic>>;
    final index = messages.indexWhere((message) => message['id'] == messageId);
    messages[index] = {...messages[index], 'helpful': helpful};
  }

  @override
  Future<void> requestSupportAgent(String id, {String? messageId}) async {
    handoffs++;
    ticketRows.firstWhere((ticket) => ticket['id'] == id)['routing'] =
        'AGENT_QUEUE';
  }

  @override
  Future<Map<String, dynamic>> sendSupportMessage(
    String id,
    String body, {
    String? requestKey,
  }) async {
    sentMessages++;
    await sendDelay;
    final ticket = ticketRows.firstWhere((ticket) => ticket['id'] == id);
    final messages = List<Map<String, dynamic>>.from(
      (ticket['messages'] as List).map(
        (message) => Map<String, dynamic>.from(message as Map),
      ),
    );
    messages.add({
      'id': 'sent-$sentMessages',
      'author_id': 'user-a',
      'body': body,
      'created_at': '2026-10-31T09:00:00.000Z',
    });
    ticket['messages'] = messages;
    ticket['status'] = 'OPEN';
    ticket['assistant_pending'] = ticket['routing'] == 'ASSISTANT';
    return messages.last;
  }
}

Widget screen(Widget child, {double textScale = 1}) => ScreenUtilInit(
  designSize: const Size(390, 844),
  builder: (_, _) => MaterialApp(
    theme: ThemeData(
      useMaterial3: true,
      fontFamily: 'Outfit',
      colorScheme: ColorScheme.fromSeed(seedColor: AppColors.primaryGreen),
    ),
    builder: (context, page) => MediaQuery(
      data: MediaQuery.of(context).copyWith(
        disableAnimations: true,
        textScaler: TextScaler.linear(textScale),
      ),
      child: page!,
    ),
    home: child,
  ),
);

void main() {
  test('support retries keep the key until the submitted payload changes', () {
    final controller = SupportRequestController();
    addTearDown(controller.dispose);
    final first = controller.requestKeyFor({'body': 'Original question'});
    expect(controller.requestKeyFor({'body': 'Original question'}), first);
    final edited = controller.requestKeyFor({'body': 'Edited question'});
    expect(edited, isNot(first));
    expect(controller.requestKeyFor({'body': 'Edited question'}), edited);
  });

  setUpAll(() {
    dotenv.loadFromString(
      envString: 'API_BASE_URL=https://fixture.test/api/v2',
    );
  });

  testWidgets('notifications use glass filters and real unread context', (
    tester,
  ) async {
    final repository = FakeSecondarySettingsRepository();
    await tester.pumpWidget(screen(NotificationsPage(repository: repository)));
    await tester.pumpAndSettle();

    expect(find.text('1 unread update'), findsOneWidget);
    expect(find.text('All (1)'), findsOneWidget);
    expect(find.text('Unread (1)'), findsOneWidget);
    expect(find.text('Account review complete'), findsOneWidget);
    expect(find.byType(LiquidGlassSurface), findsWidgets);
    expect(find.byType(CircularProgressIndicator), findsNothing);
  });

  testWidgets('emergency contact add and update retain validated E164 data', (
    tester,
  ) async {
    final repository = FakeSecondarySettingsRepository();
    await tester.pumpWidget(
      screen(EmergencyContactsPage(repository: repository)),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.byTooltip('Add emergency contact'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField).at(0), 'Maya Singh');
    await tester.enterText(find.byType(TextFormField).at(1), '+91 98765 43210');
    await tester.enterText(find.byType(TextFormField).at(2), 'Sister');
    await tester.tap(find.text('Add contact'));
    await tester.pumpAndSettle();

    expect(repository.createdContacts, 1);
    expect(repository.contactRows.single['phone_e164'], '+919876543210');
    expect(find.text('Maya Singh'), findsOneWidget);

    await tester.tap(find.byTooltip('Contact actions for Maya Singh'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Edit details'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField).at(2), 'Friend');
    await tester.tap(find.text('Save changes'));
    await tester.pumpAndSettle();

    expect(repository.updatedContacts, 1);
    expect(repository.contactRows.single['relationship'], 'Friend');
  });

  testWidgets('support requests expose channels, status and compact detail', (
    tester,
  ) async {
    final repository = FakeSecondarySettingsRepository();
    repository.ticketRows.addAll([
      {'id': 'open-ticket', 'subject': 'Open ticket', 'status': 'OPEN'},
      {
        'id': 'in-progress-ticket',
        'subject': 'In progress ticket',
        'status': 'IN_PROGRESS',
        'close_requested_by': 'AGENT',
      },
      {'id': 'closed-ticket', 'subject': 'Closed ticket', 'status': 'CLOSED'},
      {
        'id': 'resolved-ticket',
        'subject': 'Resolved ticket',
        'status': 'RESOLVED',
      },
    ]);
    await tester.pumpWidget(screen(SupportPage(repository: repository)));
    await tester.pumpAndSettle();

    expect(find.text('Direct support channels'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Pickup concern'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Pickup concern'), findsOneWidget);
    expect(find.text('Open ticket'), findsOneWidget);
    expect(find.text('In progress ticket'), findsOneWidget);
    expect(find.text('Closed ticket'), findsNothing);
    expect(find.text('Resolved ticket'), findsNothing);
    expect(find.byTooltip('Waiting For User · High priority'), findsOneWidget);
    expect(find.byType(CircularProgressIndicator), findsNothing);
  });

  test('support entry points provide eight distinct subjects each', () {
    expect(SupportEntryPoint.values.length, greaterThanOrEqualTo(8));
    for (final entryPoint in SupportEntryPoint.values) {
      expect(
        entryPoint.subjects.toSet(),
        hasLength(8),
        reason: entryPoint.name,
      );
    }
  });

  testWidgets('support loads older open tickets in another batch', (
    tester,
  ) async {
    final repository = FakeSecondarySettingsRepository();
    repository.ticketRows = [
      for (var index = 1; index <= 51; index++)
        {'id': 'ticket-$index', 'subject': 'Issue $index', 'status': 'OPEN'},
    ];
    await tester.pumpWidget(screen(SupportPage(repository: repository)));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('Load more'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Load more'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('Issue 51'),
      150,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Issue 51'), findsOneWidget);
    expect(find.text('Load more'), findsNothing);
  });

  testWidgets('support contextual topic autofills and submits with the ride', (
    tester,
  ) async {
    final repository = FakeSecondarySettingsRepository();
    const entry = SupportEntryPoint.riderTrip;
    await tester.pumpWidget(
      screen(
        Scaffold(
          body: ContextSupportAction(
            entry,
            repository: repository,
            rideId: 'ride-a',
          ),
        ),
      ),
    );
    await tester.tap(find.byTooltip('Get help'));
    await tester.pumpAndSettle();

    final subject = find.byType(TextField).first;
    expect(
      tester.widget<TextField>(subject).controller!.text,
      entry.subjects.first,
    );
    await tester.tap(
      find.descendant(
        of: find.byType(SolidDropdownFormField<String>).first,
        matching: find.text(entry.subjects.first),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('My driver did not arrive'));
    await tester.pumpAndSettle();
    expect(
      tester.widget<TextField>(subject).controller!.text,
      'My driver did not arrive',
    );

    await tester.enterText(
      find.byType(TextField).last,
      'I am at the pickup pin.',
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Send complaint'));
    await tester.pumpAndSettle();
    expect(repository.createdTicketInput?['ride_id'], 'ride-a');
    expect(
      repository.createdTicketInput?['subject'],
      'My driver did not arrive',
    );
    expect(find.text('I am at the pickup pin.'), findsOneWidget);
  });

  testWidgets(
    'support conversation distinguishes participant messages and replies',
    (tester) async {
      final repository = FakeSecondarySettingsRepository();
      await tester.pumpWidget(
        screen(
          SupportTicketPage(
            repository: repository,
            ticketId: 'support-ticket-12345678',
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('You'), findsOneWidget);
      expect(find.text('1More Support'), findsOneWidget);
      await tester.enterText(find.byType(TextField).last, 'Ride ABC123');
      await tester.pump();
      await tester.tap(find.byTooltip('Send reply'));
      await tester.pumpAndSettle();

      expect(repository.sentMessages, 1);
      expect(find.text('Ride ABC123'), findsOneWidget);
    },
  );

  testWidgets(
    'support thinking appears after sending and clears when the reply arrives',
    (tester) async {
      final repository = FakeSecondarySettingsRepository();
      final ticket = repository.ticketRows.first;
      ticket['routing'] = 'ASSISTANT';
      ticket['status'] = 'OPEN';
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await tester.pumpWidget(
        screen(
          SupportTicketPage(
            repository: repository,
            ticketId: ticket['id'] as String,
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Thinking'), findsNothing);

      await tester.enterText(find.byType(TextField), 'Where is my pickup?');
      await tester.pump();
      await tester.tap(find.byTooltip('Send reply'));
      await tester.pumpAndSettle();
      expect(find.text('Where is my pickup?'), findsOneWidget);
      expect(find.text('Thinking'), findsOneWidget);
      expect(find.text('This helped'), findsNothing);

      ticket['assistant_pending'] = false;
      (ticket['messages'] as List<Map<String, dynamic>>).add({
        'id': 'assistant-reply',
        'sender_kind': 'ASSISTANT',
        'body': 'Open your ride details to see the pickup pin.',
      });
      await tester.pump(const Duration(seconds: 5));
      await tester.pumpAndSettle();
      expect(find.text('Thinking'), findsNothing);
      expect(
        find.text('Open your ride details to see the pickup pin.'),
        findsOneWidget,
      );
      expect(find.text('This helped'), findsOneWidget);
      expect(find.text('Talk to an agent'), findsOneWidget);
    },
  );

  testWidgets(
    'support feedback and direct handoff are shown only on the newest answer',
    (tester) async {
      final repository = FakeSecondarySettingsRepository();
      final ticket = repository.ticketRows.first;
      ticket['routing'] = 'ASSISTANT';
      ticket['status'] = 'OPEN';
      final messages = List<Map<String, dynamic>>.from(
        ticket['messages'] as List,
      );
      ticket['messages'] = messages;
      messages[1] = {
        ...messages[1],
        'sender_kind': 'ASSISTANT',
        'can_rate': true,
      };
      messages.add({
        'id': 'newer-answer',
        'sender_kind': 'ASSISTANT',
        'body': 'This is the latest reply.',
      });
      await tester.pumpWidget(
        screen(
          SupportTicketPage(
            repository: repository,
            ticketId: ticket['id'] as String,
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Talk to an agent'), findsOneWidget);
      expect(find.text('This helped'), findsOneWidget);
      await tester.tap(find.text('This helped'));
      await tester.pumpAndSettle();
      expect(ticket['routing'], 'ASSISTANT');
      expect(messages.last['helpful'], true);
      expect(find.text('Talk to an agent'), findsOneWidget);
      expect(repository.handoffs, 0);
      await tester.tap(find.text('Talk to an agent'));
      await tester.pumpAndSettle();
      expect(repository.handoffs, 1);
      expect(find.text('Talk to an agent'), findsNothing);
    },
  );

  testWidgets(
    'support keeps scrollback on new replies and offers a jump to latest',
    (tester) async {
      final repository = FakeSecondarySettingsRepository();
      final ticket = repository.ticketRows.first;
      ticket['routing'] = 'ASSISTANT';
      ticket['status'] = 'OPEN';
      final messages = List.generate(
        30,
        (index) => <String, dynamic>{
          'id': 'history-$index',
          'sender_kind': 'USER',
          'body': 'Earlier message $index',
        },
      );
      ticket['messages'] = messages;
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await tester.pumpWidget(
        screen(
          SupportTicketPage(
            repository: repository,
            ticketId: ticket['id'] as String,
          ),
        ),
      );
      await tester.pumpAndSettle();
      final scroll = tester.widget<ListView>(find.byType(ListView)).controller!;
      expect(scroll.offset, 0);
      scroll.jumpTo(600);
      await tester.pumpAndSettle();
      messages.add({
        'id': 'new-reply',
        'sender_kind': 'ASSISTANT',
        'body': 'A fresh reply',
      });
      await tester.pump(const Duration(seconds: 5));
      await tester.pumpAndSettle();
      expect(scroll.offset, greaterThan(400));
      expect(find.text('New reply'), findsOneWidget);
      await tester.tap(find.text('New reply'));
      await tester.pumpAndSettle();
      expect(scroll.offset, 0);
      expect(find.text('A fresh reply'), findsOneWidget);
    },
  );

  testWidgets('support keeps a new draft while the previous message sends', (
    tester,
  ) async {
    final repository = FakeSecondarySettingsRepository();
    final delay = Completer<void>();
    repository.sendDelay = delay.future;
    final ticket = repository.ticketRows.first;
    ticket['routing'] = 'AGENT_ASSIGNED';
    await tester.pumpWidget(
      screen(
        SupportTicketPage(
          repository: repository,
          ticketId: ticket['id'] as String,
        ),
      ),
    );
    await tester.pumpAndSettle();
    final composer = find.byType(TextField);
    await tester.enterText(composer, 'First outgoing message');
    await tester.pump();
    await tester.tap(find.byTooltip('Send reply'));
    await tester.pump();
    await tester.enterText(composer, 'A second draft');
    delay.complete();
    await tester.pumpAndSettle();
    expect(find.text('First outgoing message'), findsOneWidget);
    expect(
      tester.widget<TextField>(composer).controller!.text,
      'A second draft',
    );
    await tester.tap(find.byTooltip('Send reply'));
    await tester.pumpAndSettle();
    expect(repository.sentMessages, 2);
    expect(find.text('A second draft'), findsOneWidget);
  });

  testWidgets(
    'support closure keeps the final message and removes the composer',
    (tester) async {
      final repository = FakeSecondarySettingsRepository();
      final ticket = repository.ticketRows.first;
      ticket['routing'] = 'AGENT_ASSIGNED';
      await tester.pumpWidget(
        screen(
          SupportTicketPage(
            repository: repository,
            ticketId: ticket['id'] as String,
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byType(TextField),
        'Everything is fixed. Thanks.',
      );
      await tester.tap(find.text('Request closure'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Send request'));
      await tester.pumpAndSettle();
      expect(find.text('Everything is fixed. Thanks.'), findsOneWidget);
      expect(find.text('Closure requested.'), findsOneWidget);
      expect(find.byType(TextField), findsNothing);
      await tester.tap(find.text('Close ticket'));
      await tester.pumpAndSettle();
      await tester.tap(
        find.descendant(
          of: find.byType(AlertDialog),
          matching: find.text('Close ticket'),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('This ticket was closed.'), findsOneWidget);
      expect(find.text('Everything is fixed. Thanks.'), findsOneWidget);
      expect(find.byType(TextField), findsNothing);
    },
  );

  testWidgets('support renders account cards and keeps each agent identity', (
    tester,
  ) async {
    final repository = FakeSecondarySettingsRepository();
    final ticket = repository.ticketRows.first;
    ticket['routing'] = 'AGENT_ASSIGNED';
    ticket['messages'] = <Map<String, dynamic>>[
      {
        'id': 'wallet-reply',
        'sender_kind': 'ASSISTANT',
        'body': 'Your 1More account',
        'answer_payload': {
          'version': 1,
          'cards': [
            {
              'kind': 'wallet',
              'title': 'Wallet balance',
              'destination': 'wallet',
              'fields': [
                {
                  'label': 'Available',
                  'value': '123.45',
                  'format': 'money',
                  'currency': 'INR',
                },
              ],
            },
          ],
        },
      },
      {
        'id': 'first-agent',
        'sender_kind': 'AGENT',
        'agent_name': 'Diya Singh',
        'body': 'I can help.',
      },
      {
        'id': 'next-agent',
        'sender_kind': 'AGENT',
        'agent_name': 'Arun Das',
        'body': 'I am following up.',
      },
    ];
    await tester.pumpWidget(
      screen(
        SupportTicketPage(
          repository: repository,
          ticketId: ticket['id'] as String,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('₹123.45'), findsOneWidget);
    expect(find.text('Diya Singh'), findsOneWidget);
    expect(find.text('Arun Das'), findsWidgets);
    expect(find.text('DS'), findsOneWidget);
    expect(find.text('AD'), findsWidgets);
    expect(find.text('Talk to an agent'), findsNothing);
  });

  testWidgets(
    'support FAQ shows published answers and keeps built-in guidance',
    (tester) async {
      await tester.pumpWidget(
        screen(
          FaqPage(
            repository: FakeSecondarySettingsRepository(),
            entries: const [
              FaqEntry(
                question: 'Where can I ask for help?',
                answer: 'Open Help Me.',
              ),
            ],
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('How do I update my display name?'), findsOneWidget);
      expect(find.text('Open Edit Profile.'), findsOneWidget);
      expect(find.text('Where can I ask for help?'), findsOneWidget);
    },
  );

  testWidgets('payment methods validate and save a UPI ID', (tester) async {
    final repository = FakeSecondarySettingsRepository();
    await tester.pumpWidget(screen(PaymentMethodsPage(repository: repository)));
    await tester.pumpAndSettle();

    expect(find.text('Debit card'), findsOneWidget);
    await tester.tap(find.text('Add UPI ID'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField), 'invalid');
    await tester.pump();
    await tester.tap(find.text('Save UPI ID'));
    await tester.pumpAndSettle();
    expect(repository.createdPayments, 0);
    expect(find.textContaining('Enter a valid UPI ID'), findsOneWidget);

    await tester.enterText(find.byType(TextFormField), 'rider@bank');
    await tester.pump();
    await tester.tap(find.text('Save UPI ID'));
    await tester.pumpAndSettle();

    expect(repository.createdPayments, 1);
    expect(find.text('rider@bank'), findsOneWidget);
    expect(repository.paymentRows.single['type'], 'UPI');
  });

  testWidgets(
    'secondary settings remain reachable at small size with large text',
    (tester) async {
      tester.view.physicalSize = const Size(320, 568);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final repository = FakeSecondarySettingsRepository();

      await tester.pumpWidget(
        screen(EmergencyContactsPage(repository: repository), textScale: 1.8),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      await tester.ensureVisible(find.text('Add emergency contact').last);
      expect(tester.takeException(), isNull);

      await tester.pumpWidget(
        screen(SupportPage(repository: repository), textScale: 1.8),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);

      await tester.pumpWidget(
        screen(PaymentMethodsPage(repository: repository), textScale: 1.8),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);

      await tester.pumpWidget(
        screen(NotificationsPage(repository: repository), textScale: 1.8),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    },
  );
}
