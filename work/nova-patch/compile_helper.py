from pathlib import Path
import os
import subprocess
import sys

root = Path("work/nova-patch").resolve()
sdk = Path(os.environ["LOCALAPPDATA"]) / "Android" / "Sdk"
tools = sdk / "build-tools" / "36.0.0"
android = sdk / "platforms" / "android-36" / "android.jar"
utils = "com.archos.mediacenter.video.utils"
objects = "com.archos.mediacenter.video.browser.adapters.object"
player = "com.archos.mediacenter.video.player"
db = "com.archos.mediacenter.utils.videodb"
stubs = {
    utils + ".PlayUtils": f"""import android.content.Context; import {objects}.Video; import {db}.VideoDbInfo;
        import android.net.Uri; import {db}.IndexHelper;
        public class PlayUtils {{
            String externalTarget;
            String requestedTarget;
            VideoDbInfo mVideoDbInfo;
            void startSelectedPlayer(Context c, Video v, String m, int r, boolean l, int p, ExternalPlayerWithResultStarter s, long id) {{}}
            public static void startVideo(Context c, Video v, int r, boolean l, int p, ExternalPlayerWithResultStarter s, long id) {{}}
            public static void startVideoWithTarget(Context c, Video v, int r, boolean l, int p, ExternalPlayerWithResultStarter s, long id, String target) {{}}
            static void requestAoLeiVideoInfo(Context context, Uri uri, IndexHelper.Listener listener) {{}}
        }}""",
    utils + ".ExternalPlayerWithResultStarter": """import android.content.Intent;
        public interface ExternalPlayerWithResultStarter { void startActivityWithResultListener(Intent intent); }""",
    utils + ".ExternalPlayerResultListener": f"""import android.content.Context; import android.net.Uri; import {db}.VideoDbInfo;
        public class ExternalPlayerResultListener {{
            String mWatchSession;
            Runnable progressFinished;
            boolean progressWriteQueued;
            public static ExternalPlayerResultListener getInstance() {{ return null; }}
            public void init(Context c, Uri u, Uri p, VideoDbInfo i) {{}}
            public void onActivityResult(int requestCode, int resultCode, android.content.Intent data) {{}}
        }}""",
    db + ".VideoDbInfo": "public class VideoDbInfo {}",
    db + ".IndexHelper": """import com.archos.mediascraper.ScrapeDetailResult;
        public class IndexHelper {
            public interface Listener {
                void onVideoDb(VideoDbInfo local, VideoDbInfo remote);
                void onScraped(ScrapeDetailResult ignored);
            }
        }""",
    "com.archos.mediascraper.ScrapeDetailResult": "public class ScrapeDetailResult {}",
    "com.archos.filecorelibrary.FileUtils": """public class FileUtils {
        public static String removeFileSlashSlash(String path) { return path; }
    }""",
    "com.archos.mediacenter.video.info.VideoInfoActivity": f"""import android.content.Context; import android.net.Uri; import {objects}.Video;
        public class VideoInfoActivity extends android.app.Activity {{
            public static void startInstance(Context context, Video video, Uri path, Long id) {{}}
        }}""",
    "com.archos.mediacenter.video.leanback.LeanbackActivity": "public class LeanbackActivity extends android.app.Activity {}",
    "com.archos.mediacenter.video.leanback.details.VideoDetailsActivity": "public class VideoDetailsActivity extends android.app.Activity {}",
    player + ".PlayerActivity": "public class PlayerActivity extends android.app.Activity {}",
    player + ".PlayerService": """public class PlayerService {
        public static PlayerService sPlayerService;
        public static void pausePlayer() {}
        public PlaybackSnapshot getPlaybackSnapshot() { return null; }
        public static final class PlaybackSnapshot { public int getPositionMs() { return -1; } }
    }""",
    player + ".ExternalPlayerService": """import android.content.Context;
        public class ExternalPlayerService {
            public static void startService(Context context) {}
            public static void stopService(Context context) {}
        }""",
    objects + ".Video": """import android.net.Uri;
        public class Video implements java.io.Serializable {
            public Uri getUri() { return null; }
            public Uri getStreamingUri() { return null; }
            public String getMimeType() { return null; }
            public String getFilenameNonCryptic() { return null; }
            public int getResumeMs() { return -1; }
            public int getRemoteResumeMs() { return -1; }
        }""",
    objects + ".NonIndexedVideo": """import android.net.Uri;
        public class NonIndexedVideo extends Video {
            public NonIndexedVideo(Uri streaming, Uri file, String title, Uri thumbnail) {}
        }""",
    "com.archos.filecorelibrary.MetaFile2": """import android.net.Uri;
        public abstract class MetaFile2 {
            public String getExtension() { return null; }
            public String getMimeType() { return null; }
            public abstract String getName();
            public abstract Uri getUri();
        }""",
    "com.archos.filecorelibrary.MimeUtils": """public class MimeUtils {
        public static String guessMimeTypeFromExtension(String extension) { return null; }
    }""",
    "androidx.preference.Preference": """import android.content.Context; import android.util.AttributeSet;
        public class Preference {
            public Preference(Context context, AttributeSet attributes) {}
            public Context getContext() { return null; }
            public void setPersistent(boolean persistent) {}
            public void setTitle(CharSequence title) {}
            public void setSummary(CharSequence summary) {}
            public void onClick() {}
        }""",
}

def run(command):
    subprocess.run(command, check=True)

stub_sources = []
for name, code in stubs.items():
    source = root / "stubs" / (name.replace(".", "/") + ".java")
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text("package " + name.rsplit(".", 1)[0] + ";\n" + code, encoding="utf-8")
    stub_sources.append(source)

stub_output = root / "stub-classes"
output = root / "classes"
dex = root / "dex"
for directory in (stub_output, output, dex):
    directory.mkdir(exist_ok=True)
javac = Path("C:/Program Files/Java/jdk-21/bin/javac.exe")
run([javac, "--release", "8", "-encoding", "UTF-8", "-cp", android,
     "-d", stub_output, *stub_sources])
run([javac, "--release", "8", "-encoding", "UTF-8", "-cp", str(android) + ";" + str(stub_output),
     "-d", output, *sorted((root / "src").rglob("*.java"))])
run(["java", "-cp", tools / "lib" / "d8.jar", "com.android.tools.r8.D8",
     "--min-api", "23", "--classpath", stub_output, "--lib", android,
     "--output", dex, *sorted(output.rglob("*.class"))])
