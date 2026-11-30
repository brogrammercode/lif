import 'package:flutter/material.dart';
import 'package:user/features/support/pages/support_page.dart';
import 'package:user/features/user_app/user_app.repo.dart';

class ComplaintChatPage extends StatelessWidget {
  final UserAppRepository? repository;
  const ComplaintChatPage({super.key, this.repository});

  @override
  Widget build(BuildContext context) =>
      SupportPage(repository: repository, openRequest: true);
}
