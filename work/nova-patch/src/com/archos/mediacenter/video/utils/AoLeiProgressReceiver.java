package com.archos.mediacenter.video.utils;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;

import com.archos.filecorelibrary.FileUtils;
import com.archos.mediacenter.utils.videodb.IndexHelper;
import com.archos.mediacenter.utils.videodb.VideoDbInfo;
import com.archos.mediacenter.video.browser.adapters.object.Video;
import com.archos.mediacenter.video.player.ExternalPlayerService;
import com.archos.mediascraper.ScrapeDetailResult;

import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicLong;

public final class AoLeiProgressReceiver extends BroadcastReceiver {
    private static final String ACTION = "com.pili.vrplayer.ACTION_PLAYBACK_RESULT";
    private static final String TOKEN = "bvid";
    private static final String URI = "video_uri";
    private static final String TAG = "NovaAoLeiProgress";
    private static final AtomicLong latestResult = new AtomicLong();

    private static SharedPreferences session(Context context) {
        return context.getSharedPreferences("nova_aolei_session", Context.MODE_PRIVATE);
    }

    static void attach(Context context, Intent out, Video video) {
        // AoLei echoes the caller's bvid in its package-targeted progress broadcast.
        String token = UUID.randomUUID().toString();
        if (session(context).edit().putString(TOKEN, token).putString(URI, video.getUri().toString()).commit()) {
            out.putExtra(TOKEN, token);
            out.putExtra("caller_package", context.getPackageName());
        }
    }

    static void cancel(Context context, Intent launch) {
        String token = launch.getStringExtra(TOKEN);
        if (token != null && token.equals(session(context).getString(TOKEN, null))) {
            session(context).edit().clear().apply();
        }
    }

    static void stopAfterStandardResult(ExternalPlayerResultListener listener, Context context) {
        if (listener.progressFinished == null) ExternalPlayerService.stopService(context);
    }

    @Override
    public void onReceive(Context context, Intent broadcast) {
        if (!ACTION.equals(broadcast.getAction())) return;
        String token = broadcast.getStringExtra(TOKEN);
        SharedPreferences session = session(context);
        if (token == null || !token.equals(session.getString(TOKEN, null))) return;
        String path = session.getString(URI, null);
        long duration = broadcast.getLongExtra("duration", -1);
        long position = broadcast.getLongExtra("position", -1);
        if (path == null || duration <= 0 || duration > Integer.MAX_VALUE || position < 0) return;

        long sequence = latestResult.incrementAndGet();
        Context application = context.getApplicationContext();
        Uri original = Uri.parse(path);
        Uri lookup = Uri.parse(FileUtils.removeFileSlashSlash(path));
        Intent result = new Intent()
                .putExtra("position", (int) Math.min(position, duration))
                .putExtra("duration", (int) duration);

        PendingResult pending = goAsync();
        Handler timeout = new Handler(Looper.getMainLooper());
        AtomicBoolean finished = new AtomicBoolean();
        Runnable complete = () -> {
            if (finished.compareAndSet(false, true)) pending.finish();
        };
        timeout.postDelayed(complete, 8000);
        try {
            PlayUtils.requestAoLeiVideoInfo(application, lookup, new IndexHelper.Listener() {
                @Override
                public void onVideoDb(VideoDbInfo local, VideoDbInfo remote) {
                    if (local == null || sequence != latestResult.get()
                            || !token.equals(session.getString(TOKEN, null))) {
                        complete.run();
                        return;
                    }
                    ExternalPlayerResultListener listener = new ExternalPlayerResultListener();
                    listener.init(application, original, null, local);
                    listener.mWatchSession = token;
                    listener.progressFinished = complete;
                    listener.onActivityResult(0, Activity.RESULT_OK, result);
                    if (!listener.progressWriteQueued) complete.run();
                }

                @Override
                public void onScraped(ScrapeDetailResult ignored) {}
            });
        } catch (RuntimeException failure) {
            Log.w(TAG, "Unable to load NOVA video progress", failure);
            complete.run();
        }
    }
}
