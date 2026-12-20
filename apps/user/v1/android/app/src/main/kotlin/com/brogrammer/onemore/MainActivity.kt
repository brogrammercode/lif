package com.brogrammer.onemore

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.ContentResolver
import android.media.AudioAttributes
import android.net.Uri
import android.os.Build
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val sounds = linkedMapOf(
        "ride_cancelled" to Pair("Ride cancellations", R.raw.ride_cancelled),
        "arrival_granted" to Pair("Driver arrival", R.raw.arrival_granted),
        "driver_found_request" to Pair("Ride requests and driver matches", R.raw.driver_found_request),
        "payment_done" to Pair("Ride payments", R.raw.payment_done),
        "ride_start_granted" to Pair("Ride assignment and start", R.raw.ride_start_granted),
    )
    private val manager get() = getSystemService(NotificationManager::class.java)

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        createNotificationChannels()
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "onemore/notifications")
            .setMethodCallHandler { call, result ->
                if (call.method != "present") {
                    result.notImplemented()
                    return@setMethodCallHandler
                }
                val id = call.argument<String>("id")
                val title = call.argument<String>("title")
                val body = call.argument<String>("body")
                if (id != null && title != null && body != null) {
                    present(id, title, body, call.argument<String>("sound"))
                }
                result.success(null)
            }
    }

    private fun audioUri(id: Int) =
        Uri.parse("${ContentResolver.SCHEME_ANDROID_RESOURCE}://$packageName/raw/${resources.getResourceEntryName(id)}")

    private fun createNotificationChannels() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val attributes = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_NOTIFICATION)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()
        val channels = sounds.map { (name, definition) ->
            NotificationChannel("${name}_v1", definition.first, NotificationManager.IMPORTANCE_HIGH)
                .apply { setSound(audioUri(definition.second), attributes) }
        }
        manager.createNotificationChannels(channels + NotificationChannel(
            "account_updates_v1", "Account updates", NotificationManager.IMPORTANCE_DEFAULT,
        ))
    }

    @Suppress("DEPRECATION")
    private fun present(id: String, title: String, body: String, sound: String?) {
        if (!manager.areNotificationsEnabled()) return
        val customSound = sounds[sound]
        val channel = if (customSound == null) "account_updates_v1" else "${sound}_v1"
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, channel)
        } else {
            Notification.Builder(this).apply {
                if (customSound != null) setSound(audioUri(customSound.second))
                else setDefaults(Notification.DEFAULT_SOUND)
            }
        }
        val launch = packageManager.getLaunchIntentForPackage(packageName)
        if (launch != null) {
            builder.setContentIntent(PendingIntent.getActivity(
                this, 0, launch, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
            ))
        }
        val notification = builder.setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(title)
            .setContentText(body)
            .setAutoCancel(true)
            .setOnlyAlertOnce(true)
            .setCategory(Notification.CATEGORY_STATUS)
            .build()
        try {
            manager.notify(id, 0, notification)
        } catch (_: SecurityException) {
            // Notification permission may have been revoked while the app is open.
        }
    }
}
