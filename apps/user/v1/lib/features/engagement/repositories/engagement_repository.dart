import 'package:user/core/network/dio_client.dart';
import 'package:user/features/engagement/models/engagement.dart';

typedef OfferLocation = ({double latitude, double longitude});
typedef HomeEngagement = ({StreakStats stats, List<PromotionalOffer> offers});

class EngagementRepository {
  final DioClient _client;
  EngagementRepository({DioClient? client}) : _client = client ?? DioClient();

  Map<String, dynamic> _data(dynamic envelope) =>
      Map<String, dynamic>.from((envelope as Map)['data'] as Map);

  Future<HomeEngagement> home(OfferLocation? location) async {
    final data = _data(
      await _client.getData(
        '/engagement/home',
        queryParameters: {
          if (location != null) ...{
            'latitude': location.latitude.toStringAsFixed(5),
            'longitude': location.longitude.toStringAsFixed(5),
          },
        },
      ),
    );
    return (
      stats: StreakStats.fromJson(data),
      offers: (data['offers'] as List)
          .map(
            (row) => PromotionalOffer.fromJson(
              Map<String, dynamic>.from(row as Map),
            ),
          )
          .toList(),
    );
  }

  Future<Leaderboard> standings(StreakPeriod period, int page) async =>
      Leaderboard.fromJson(
        _data(
          await _client.getData(
            '/engagement/leaderboard',
            queryParameters: {'period': period.name, 'page': page},
          ),
        ),
      );
}
