package com.archos.mediacenter.video.utils;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.net.Uri;
import android.util.Log;
import android.view.Menu;
import android.view.MenuItem;
import android.widget.LinearLayout;
import android.widget.Switch;
import android.widget.Toast;

import com.archos.filecorelibrary.MetaFile2;
import com.archos.filecorelibrary.MimeUtils;
import com.archos.mediacenter.video.browser.adapters.object.NonIndexedVideo;
import com.archos.mediacenter.video.browser.adapters.object.Video;
import com.archos.mediacenter.video.info.VideoInfoActivity;
import com.archos.mediacenter.video.leanback.LeanbackActivity;
import com.archos.mediacenter.video.leanback.details.VideoDetailsActivity;
import com.archos.mediacenter.video.player.ExternalPlayerService;
import com.archos.mediacenter.video.player.PlayerActivity;
import com.archos.mediacenter.video.player.PlayerService;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

public final class PlaybackRouting {
    static final String PRO = "com.pili.vrplayer";
    private static final String STANDARD = "com.pili.vrplayer.std";
    private static final String PRO_ACTIVITY = "com.pili.vrplayer.OpenActivity";
    private static final String INTERNAL = "nova";
    private static final String ASK = "";
    private static final String PRO_LABEL = "AoLei 播放器 Pro";
    private static final String AUTO_LAUNCH = "auto_launch";
    public static final int PLAYER_MENU_ID = 0x6e6f7601;

    private PlaybackRouting() {}

    static String text(String chinese, String english) {
        return "zh".equals(Locale.getDefault().getLanguage()) ? chinese : english;
    }

    private static SharedPreferences preferences(Context context) {
        return context.getSharedPreferences("nova_playback_routing", Context.MODE_PRIVATE);
    }

    private static String selected(Context context) {
        return preferences(context).getString("package", ASK);
    }

    private static void save(Context context, String target) {
        preferences(context).edit().putBoolean(AUTO_LAUNCH, autoLaunch(context))
                .putString("package", target).apply();
    }

    private static boolean autoLaunch(Context context) {
        SharedPreferences preferences = preferences(context);
        return preferences.getBoolean(AUTO_LAUNCH, preferences.contains("package"));
    }

    private static String playerMenuTitle() {
        return text("选择播放器", "Choose player");
    }

    public static void addPlayerAction(Context context, Menu menu) {
        if (context == null || menu.findItem(PLAYER_MENU_ID) != null) return;
        MenuItem item = menu.add(Menu.NONE, PLAYER_MENU_ID, Menu.CATEGORY_CONTAINER, playerMenuTitle());
        item.setIcon(0x7f08010a); // drawable/ic_display_settings_24 from NOVA 6.6.9
        item.setShowAsAction(MenuItem.SHOW_AS_ACTION_ALWAYS);
    }

    public static void addLibraryPlayerAction(Activity activity, Menu menu) {
        addPlayerAction(activity, menu);
        menu.findItem(PLAYER_MENU_ID).setOnMenuItemClickListener(item -> {
            showSettings(activity, () -> {});
            return true;
        });
    }

    public static void addNowPlayingAction(Activity activity, Menu menu) {
        addPlayerAction(activity, menu);
        menu.findItem(PLAYER_MENU_ID).setOnMenuItemClickListener(item -> {
            showForNowPlaying(activity);
            return true;
        });
    }

    private interface StartPlayer { void run(String target); }

    private static final class Choice {
        final String target;
        final String label;

        Choice(String target, String label) {
            this.target = target;
            this.label = label;
        }
    }

    private static boolean allowed(Context context, String target) {
        return !STANDARD.equals(target) && !context.getPackageName().equals(target);
    }

    private static List<Choice> choices(Context context, boolean settings) {
        PackageManager manager = context.getPackageManager();
        Map<String, Choice> external = new LinkedHashMap<>();
        if (proActivity(manager) != null) {
            external.put(PRO, new Choice(PRO, PRO_LABEL));
        }
        for (String sample : new String[] {"content://media/external/video/media/1", "http://127.0.0.1/sample.mp4"}) {
            Intent probe = new Intent(Intent.ACTION_VIEW).setDataAndType(Uri.parse(sample), "video/mp4");
            for (ResolveInfo item : manager.queryIntentActivities(probe, PackageManager.MATCH_DEFAULT_ONLY)) {
                String target = item.activityInfo.packageName;
                if (allowed(context, target) && !PRO.equals(target)) {
                    CharSequence label = item.activityInfo.applicationInfo.loadLabel(manager);
                    external.putIfAbsent(target, new Choice(target, label.toString()));
                }
            }
        }
        List<Choice> result = new ArrayList<>();
        if (settings) result.add(new Choice(ASK, text("每次询问", "Ask every time")));
        result.addAll(external.values());
        result.add(new Choice(INTERNAL, text("NOVA 内置播放器", "NOVA built-in player")));
        return result;
    }

    private static ComponentName proActivity(PackageManager manager) {
        ComponentName component = new ComponentName(PRO, PRO_ACTIVITY);
        try {
            android.content.pm.ActivityInfo info = manager.getActivityInfo(component, 0);
            return info.exported && info.enabled && info.applicationInfo.enabled ? component : null;
        } catch (PackageManager.NameNotFoundException missing) {
            return null;
        }
    }

    static String summary(Context context) {
        String current = selected(context);
        String enabled = autoLaunch(context) ? text("自动跳转已开启", "Auto-launch on")
                : text("自动跳转已关闭", "Auto-launch off");
        for (Choice choice : choices(context, true)) {
            if (choice.target.equals(current)) return enabled + " · " + choice.label;
        }
        return enabled + " · " + text("默认播放器不可用", "Default player unavailable");
    }

    private static String[] labels(List<Choice> choices) {
        String[] labels = new String[choices.size()];
        for (int i = 0; i < labels.length; i++) labels[i] = choices.get(i).label;
        return labels;
    }

    static void showSettings(Context context, Runnable refresh) {
        showPlayerDialog(context, refresh, null);
    }

    public static void showForVideo(Activity activity, Video video, ExternalPlayerWithResultStarter starter) {
        if (activity == null || activity.isFinishing() || activity.isDestroyed()) return;
        StartPlayer play = video == null ? null : target -> {
            long playlist = activity.getIntent().getLongExtra("playlist_id", -1);
            PlayUtils.startVideoWithTarget(activity, video, 1, false, -1, starter, playlist, target);
        };
        showPlayerDialog(activity, () -> {}, play);
    }

    @SuppressWarnings("deprecation")
    private static void showForNowPlaying(Activity activity) {
        Intent current = activity.getIntent();
        showPlayerDialog(activity, () -> {}, target -> {
            if (INTERNAL.equals(target)) return;
            java.io.Serializable extra = current.getSerializableExtra("extra_video");
            Uri currentUri = current.getData();
            Video video = extra instanceof Video ? (Video) extra : null;
            if (currentUri != null && (video == null || !currentUri.equals(video.getUri()))) {
                video = new NonIndexedVideo(current.getParcelableExtra("streaming_uri"), currentUri, null, null);
            }
            if (video == null) return;
            PlayerService service = PlayerService.sPlayerService;
            PlayerService.PlaybackSnapshot snapshot = service == null ? null : service.getPlaybackSnapshot();
            int position = snapshot == null ? -1 : snapshot.getPositionMs();
            PlayerService.pausePlayer();
            PlayUtils.startVideoWithTarget(activity, video, 1, false, position, null,
                    current.getLongExtra("playlist_id", -1), target);
        });
    }

    private static void showPlayerDialog(Context context, Runnable refresh, StartPlayer play) {
        List<Choice> options = choices(context, true);
        String selection = selected(context);
        int current = 0;
        for (int i = 0; i < options.size(); i++) {
            if (options.get(i).target.equals(selection)) current = i;
        }
        int initial = current;
        AlertDialog.Builder builder = new AlertDialog.Builder(context)
                .setTitle(playerMenuTitle())
                .setSingleChoiceItems(labels(options), initial, null)
                .setNegativeButton(text("关闭", "Close"), null);
        if (play != null) {
            builder.setPositiveButton(text("立即跳转", "Open now"),
                    (dialog, which) -> playCurrentChoice(context, play));
        }
        AlertDialog dialog = builder.create();
        Switch toggle = new Switch(dialog.getContext());
        toggle.setText(text("点击播放时自动外播", "Use the selected player when Play is pressed"));
        toggle.setChecked(autoLaunch(context));
        toggle.setOnCheckedChangeListener((button, checked) -> {
            preferences(context).edit().putBoolean(AUTO_LAUNCH, checked).apply();
            refresh.run();
        });
        LinearLayout header = new LinearLayout(dialog.getContext());
        int padding = (int) (24 * context.getResources().getDisplayMetrics().density + 0.5f);
        header.setPadding(padding, padding / 2, padding, padding / 2);
        header.addView(toggle, new LinearLayout.LayoutParams(-1, -2));
        dialog.getListView().addHeaderView(header, null, false);
        dialog.getListView().setOnItemClickListener((list, view, index, id) -> {
            Choice choice = options.get(index - dialog.getListView().getHeaderViewsCount());
            save(context, choice.target);
            refresh.run();
            if (play != null && ASK.equals(choice.target)) return;
            dialog.dismiss();
            if (play != null) play.run(choice.target);
        });
        dialog.show();
        dialog.getListView().setItemChecked(initial + dialog.getListView().getHeaderViewsCount(), true);
    }

    private static void playCurrentChoice(Context context, StartPlayer play) {
        List<Choice> available = choices(context, false);
        String target = selected(context);
        for (Choice choice : available) {
            if (choice.target.equals(target)) {
                play.run(target);
                return;
            }
        }
        if (available.size() == 1) {
            play.run(available.get(0).target);
            return;
        }
        new AlertDialog.Builder(context).setTitle(playerMenuTitle())
                .setItems(labels(available), (dialog, index) -> play.run(available.get(index).target))
                .setNegativeButton(text("关闭", "Close"), null).show();
    }

    static boolean playVideoFile(MetaFile2 file, Context context) {
        String mime = file.getMimeType();
        if (mime == null || !mime.startsWith("video/")) {
            String extension = file.getExtension();
            mime = extension == null ? null : MimeUtils.guessMimeTypeFromExtension(extension);
        }
        if (mime == null || !mime.startsWith("video/")) return false;
        Uri uri = file.getUri();
        Video video = new NonIndexedVideo(uri, uri, file.getName(), null);
        if (context instanceof LeanbackActivity) {
            context.startActivity(new Intent(context, VideoDetailsActivity.class).putExtra("VIDEO", video));
        } else {
            VideoInfoActivity.startInstance(context, video, uri, -1L);
        }
        return true;
    }

    static boolean hasTarget(PlayUtils playback) {
        return playback.externalTarget != null;
    }

    static void chooseAndStart(PlayUtils playback, Context context, Video video, String mime,
                               int resume, boolean legacy, int position,
                               ExternalPlayerWithResultStarter starter, long playlistId) {
        if (!(context instanceof Activity)) return;
        Activity activity = (Activity) context;
        if (activity.isFinishing() || activity.isDestroyed()) return;
        activity.runOnUiThread(() -> {
            if (activity.isFinishing() || activity.isDestroyed()) return;
            StartPlayer start = (chosen) -> {
                playback.externalTarget = INTERNAL.equals(chosen) ? null : chosen;
                playback.startSelectedPlayer(context, video, mime, resume, legacy, position, starter, playlistId);
            };
            if (playback.requestedTarget != null) {
                start.run(playback.requestedTarget);
                return;
            }
            if (!autoLaunch(context)) {
                start.run(INTERNAL);
                return;
            }
            List<Choice> options = choices(context, false);
            String target = selected(context);
            for (Choice option : options) {
                if (option.target.equals(target)) {
                    start.run(target);
                    return;
                }
            }
            if (options.size() == 1) {
                start.run(INTERNAL);
                return;
            }

            int[] checked = {0};
            new AlertDialog.Builder(activity)
                    .setTitle(text("选择播放器", "Choose a video player"))
                    .setSingleChoiceItems(labels(options), checked[0], (dialog, which) -> checked[0] = which)
                    .setNegativeButton(text("仅这一次", "Just once"),
                            (dialog, which) -> start.run(options.get(checked[0]).target))
                    .setPositiveButton(text("设为默认", "Set as default"), (dialog, which) -> {
                        String chosen = options.get(checked[0]).target;
                        save(context, chosen);
                        start.run(chosen);
                    })
                    .show();
        });
    }

    private static ComponentName match(Context context, Intent intent, String target) {
        if (!allowed(context, target)) return null;
        PackageManager manager = context.getPackageManager();
        if (PRO.equals(target)) return proActivity(manager);
        Intent probe = new Intent(intent).setPackage(target);
        List<ResolveInfo> matches = manager.queryIntentActivities(probe, PackageManager.MATCH_DEFAULT_ONLY);
        if (matches.isEmpty()) return null;
        ResolveInfo match = matches.get(0);
        return new ComponentName(match.activityInfo.packageName, match.activityInfo.name);
    }

    static void dispatch(Context context, Intent intent, Video video,
                         ExternalPlayerWithResultStarter starter, PlayUtils playback) {
        if (!(context instanceof Activity) || ((Activity) context).isFinishing()
                || ((Activity) context).isDestroyed()) return;
        String target = playback.externalTarget;
        if (target == null) {
            context.startActivity(intent);
            return;
        }
        Uri data = intent.getData();
        String scheme = data == null ? null : data.getScheme();
        boolean remote = "http".equals(scheme) || "https".equals(scheme);
        if (intent.getType() == null) intent.setDataAndType(data, "video/*");
        ComponentName component = match(context, intent, target);
        if (component != null && (remote || "content".equals(scheme))) {
            intent.setComponent(component);
            if ("content".equals(scheme)) {
                intent.setClipData(ClipData.newRawUri("video", data));
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            }
            try {
                if (PRO.equals(target)) {
                    intent.setDataAndType(data, "video/*");
                    String title = video.getFilenameNonCryptic();
                    if (title != null) intent.putExtra(Intent.EXTRA_TITLE, title).putExtra("title", title);
                    intent.putExtra("position", Math.max(0, intent.getIntExtra("position", 0)));
                    AoLeiProgressReceiver.attach(context, intent, video);
                    // Quest's transparent entry activity finishes as soon as the VR
                    // session is visible. Keep NOVA's HTTP proxy available after that.
                    if (remote) ExternalPlayerService.startService(context);
                    context.startActivity(intent);
                } else if (starter != null) {
                    ExternalPlayerResultListener.getInstance().init(context, video.getUri(), data, playback.mVideoDbInfo);
                    ExternalPlayerService.startService(context);
                    starter.startActivityWithResultListener(intent);
                } else {
                    context.startActivity(intent);
                }
                return;
            } catch (ActivityNotFoundException | SecurityException error) {
                if (PRO.equals(target)) AoLeiProgressReceiver.cancel(context, intent);
                ExternalPlayerService.stopService(context);
                Log.w("NovaPlaybackRouting", "Could not launch the selected player", error);
            }
        }
        Toast.makeText(context, text("无法用所选播放器打开，改用 NOVA 播放",
                "Could not open the selected player. Playing with NOVA."), Toast.LENGTH_SHORT).show();
        Intent fallback = new Intent(Intent.ACTION_VIEW)
                .setClass(context, PlayerActivity.class).setDataAndType(video.getUri(), video.getMimeType())
                .putExtra("extra_video", video)
                .putExtra("streaming_uri", video.getStreamingUri())
                .putExtra("resume", intent.getIntExtra("resume", 1))
                .putExtra("legacy", intent.getBooleanExtra("legacy", false))
                .putExtra("playlist_id", intent.getLongExtra("playlist_id", -1));
        context.startActivity(fallback);
    }

    static void openGenericFile(Context context, Intent intent) {
        List<ResolveInfo> matches = context.getPackageManager()
                .queryIntentActivities(intent, PackageManager.MATCH_DEFAULT_ONLY);
        for (ResolveInfo result : matches) {
            if (STANDARD.equals(result.activityInfo.packageName)) {
                List<Intent> safe = new ArrayList<>();
                for (ResolveInfo item : matches) {
                    if (!STANDARD.equals(item.activityInfo.packageName)) {
                        safe.add(new Intent(intent).setComponent(
                                new ComponentName(item.activityInfo.packageName, item.activityInfo.name)));
                    }
                }
                if (safe.isEmpty()) throw new ActivityNotFoundException();
                if (safe.size() == 1) {
                    context.startActivity(safe.get(0));
                } else {
                    Intent chooser = Intent.createChooser(safe.remove(0), null)
                            .putExtra(Intent.EXTRA_INITIAL_INTENTS, safe.toArray(new Intent[0]));
                    if (!(context instanceof Activity)) chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    context.startActivity(chooser);
                }
                return;
            }
        }
        context.startActivity(intent);
    }
}

