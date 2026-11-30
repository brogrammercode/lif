import 'package:flutter/material.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/core/state/data_source_scope.dart';
import 'package:user/features/settings/controllers/settings_controller.dart';
import 'package:user/features/user_app/user_app.repo.dart';
import 'package:user/features/support/controllers/support_faq_controller.dart';

class FaqPage extends StatefulWidget {
  final List<FaqEntry> entries;
  final UserAppRepository? repository;
  const FaqPage({super.key, required this.entries, this.repository});

  @override
  State<FaqPage> createState() => _FaqPageState();
}

class _FaqPageState extends State<FaqPage> {
  late final _controller = SupportFaqController(
    widget.repository ??
        UserAppRepository(client: DataSourceScope.read(context)?.client),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_controller.locale != null) return;
    _controller.load(
      Localizations.localeOf(context).languageCode == 'hi' ? 'hi' : 'en',
    );
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => SolidPage(
    title: 'FAQ',
    child: ListenableBuilder(
      listenable: _controller,
      builder: (context, _) {
        final locale = _controller.locale ?? 'en';
        final published = _controller.published;
        final titles = published
            .map((entry) => entry.question.trim().toLowerCase())
            .toSet();
        return Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 14, 20, 0),
              child: SolidDropdownFormField<String>(
                initialValue: locale,
                label: 'Language',
                items: const [
                  DropdownMenuItem(value: 'en', child: Text('English')),
                  DropdownMenuItem(value: 'hi', child: Text('Hindi')),
                  DropdownMenuItem(value: 'hinglish', child: Text('Hinglish')),
                ],
                onChanged: (value) {
                  if (value != null && value != locale) _controller.load(value);
                },
              ),
            ),
            Expanded(
              child: _FaqAccordion(
                key: ValueKey(locale),
                entries: [
                  ...published,
                  for (final entry in widget.entries)
                    if (!titles.contains(entry.question.trim().toLowerCase()))
                      entry,
                ],
                loadMore: _controller.hasMore
                    ? () => _controller.load(locale, append: true)
                    : null,
                loading: _controller.loading,
              ),
            ),
          ],
        );
      },
    ),
  );
}

class _FaqAccordion extends StatefulWidget {
  final List<FaqEntry> entries;
  final VoidCallback? loadMore;
  final bool loading;
  const _FaqAccordion({
    super.key,
    required this.entries,
    this.loadMore,
    required this.loading,
  });

  @override
  State<_FaqAccordion> createState() => _FaqAccordionState();
}

class _FaqAccordionState extends State<_FaqAccordion> {
  int? _openIndex = 0;

  @override
  Widget build(BuildContext context) => ListView.separated(
    padding: const EdgeInsets.fromLTRB(20, 14, 20, 24),
    itemCount: widget.entries.length + (widget.loadMore == null ? 0 : 1),
    separatorBuilder: (_, _) => const SizedBox(height: 10),
    itemBuilder: (context, index) {
      if (index == widget.entries.length) {
        return SolidButton(
          text: 'Load more FAQs',
          busy: widget.loading,
          onPressed: widget.loadMore,
        );
      }
      final entry = widget.entries[index];
      return _FaqAccordionRow(
        key: ValueKey(entry.question),
        entry: entry,
        expanded: _openIndex == index,
        onTap: () =>
            setState(() => _openIndex = _openIndex == index ? null : index),
      );
    },
  );
}

class _FaqAccordionRow extends StatelessWidget {
  final FaqEntry entry;
  final bool expanded;
  final VoidCallback onTap;
  const _FaqAccordionRow({
    super.key,
    required this.entry,
    required this.expanded,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) => Material(
    color: const Color(0xFFF6F6F6),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
    clipBehavior: Clip.antiAlias,
    child: InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 15, 16, 15),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Text(
                    entry.question,
                    style: const TextStyle(
                      fontSize: 15,
                      height: 1.35,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Padding(
                  padding: const EdgeInsets.only(top: 1),
                  child: Icon(
                    expanded ? Icons.close_rounded : Icons.add_rounded,
                    size: 17,
                    color: RideTokens.ink,
                  ),
                ),
              ],
            ),
            AnimatedSize(
              duration: MediaQuery.disableAnimationsOf(context)
                  ? Duration.zero
                  : const Duration(milliseconds: 180),
              curve: Curves.easeOut,
              alignment: Alignment.topCenter,
              child: expanded
                  ? Padding(
                      padding: const EdgeInsets.only(top: 9, right: 22),
                      child: Text(
                        entry.answer,
                        style: const TextStyle(
                          fontSize: 13,
                          height: 1.4,
                          fontWeight: FontWeight.w400,
                        ),
                      ),
                    )
                  : const SizedBox(width: double.infinity, height: 0),
            ),
          ],
        ),
      ),
    ),
  );
}
