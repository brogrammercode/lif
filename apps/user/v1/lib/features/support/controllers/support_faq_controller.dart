import 'package:user/core/state/feature_controller.dart';
import 'package:user/features/settings/controllers/settings_controller.dart';
import 'package:user/features/user_app/user_app.repo.dart';

class SupportFaqController extends FeatureController {
  SupportFaqController(this.repository);
  final UserAppRepository repository;

  String? locale;
  List<FaqEntry> published = const [];
  bool loading = false;
  bool hasMore = false;
  int _page = 0;
  int _generation = 0;

  Future<void> load(String nextLocale, {bool append = false}) async {
    if (append && (!hasMore || loading)) return;
    final page = append ? _page + 1 : 1;
    final generation = ++_generation;
    update(() {
      locale = nextLocale;
      loading = true;
      if (!append) {
        published = const [];
        hasMore = false;
        _page = 0;
      }
    });
    try {
      final rows = await repository.publishedSupportFaqs(
        nextLocale,
        page: page,
      );
      if (_generation != generation || isDisposed) return;
      final entries = [
        for (final row in rows)
          if (row['question'] case final String question)
            if (row['answer'] case final String answer)
              FaqEntry(question: question, answer: answer),
      ];
      update(() {
        published = append ? [...published, ...entries] : entries;
        hasMore = rows.length == 25;
        _page = page;
        loading = false;
      });
    } catch (_) {
      if (_generation == generation) update(() => loading = false);
    }
  }
}
