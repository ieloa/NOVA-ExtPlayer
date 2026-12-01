from pathlib import Path

ROOT = Path("work/nova-dec/smali/com/archos/mediacenter/video")
BASE = "Lcom/archos/mediacenter/video/"
PLAY = BASE + "utils/PlayUtils;"
RESULT = BASE + "utils/ExternalPlayerResultListener;"
RECEIVER = BASE + "utils/AoLeiProgressReceiver;"
DB = "Lcom/archos/mediacenter/utils/videodb/"
CONTEXT = "Landroid/content/Context;"
URI = "Landroid/net/Uri;"
DB_HELPER = DB + "IndexHelper;"
DB_LISTENER = DB + "IndexHelper$Listener;"
DB_INFO = DB + "VideoDbInfo;"

def replace(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)

def edit(name, change):
    path = ROOT / (name + ".smali")
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")

def method(text, start, change):
    index = text.index(start)
    end = text.index(".end method", index) + len(".end method")
    return text[:index] + change(text[index:end]) + text[end:]

def remove_hook(body, first, end_label):
    start = body.index(first)
    end = body.index(end_label, start) + len(end_label)
    return body[:start] + body[end:]

edit("browser/BrowserByVideoObjects", lambda text: method(text, ".method public onItemClick(",
    lambda body: remove_hook(body, "    invoke-virtual {p0}, Landroidx/fragment/app/q;", "    :show_original_details\n")))
edit("leanback/VideoViewClickedListener", lambda text: method(text,
    ".method public static showVideoDetails(Landroid/app/Activity;Lcom/archos/mediacenter/video/browser/adapters/object/Video;Lyx0;ZZZJLn4;)V",
    lambda body: remove_hook(body, "    invoke-static {p0, p1, p6, p7},", "    :show_original_details\n")))
edit("leanback/filebrowsing/ListingFragment", lambda text: method(text, ".method private openDetailsActivity(",
    lambda body: remove_hook(body, "    invoke-virtual {p0}, Landroidx/fragment/app/q;", "    :show_original_details\n")))

def fix_start_position(body):
    old = f"""    iget-object v1, p0, {PLAY}->requestedTarget:Ljava/lang/String;
    if-eqz v1, :use_database_position
    iget v1, p0, {PLAY}->mResumePosition:I
    if-ltz v1, :use_database_position
    move v6, v1
    :use_database_position"""
    return replace(body, old, f"""    iget v1, p0, {PLAY}->mResume:I
    if-nez v1, :resume_requested
    const/4 v6, 0x0
    goto :use_database_position

    :resume_requested
    if-ltz v6, :use_explicit_position
    iget-object v1, p0, {PLAY}->requestedTarget:Ljava/lang/String;
    if-eqz v1, :use_database_position

    :use_explicit_position
    iget v1, p0, {PLAY}->mResumePosition:I
    if-ltz v1, :use_database_position
    move v6, v1
    :use_database_position""")

def change_play(text):
    text = method(text, ".method public onVideoDb(", fix_start_position)
    return text + f"""
.method static requestAoLeiVideoInfo({CONTEXT}{URI}{DB_LISTENER})V
    .locals 8

    new-instance v0, {DB_HELPER}
    const/4 v1, 0x0
    const/4 v2, 0x0
    invoke-direct {{v0, p0, v1, v2}}, {DB_HELPER}-><init>({CONTEXT}Lrj0;I)V

    move-object v1, p1
    const-wide/16 v2, -0x1
    const/4 v4, 0x0
    move-object v5, p2
    const/4 v6, 0x0
    const/4 v7, 0x1
    invoke-virtual/range {{v0 .. v7}}, {DB_HELPER}->requestVideoDb({URI}JLjava/lang/String;{DB_LISTENER}ZZ)V
    return-void
.end method
"""
edit("utils/PlayUtils", change_play)

def change_result(text):
    text = replace(text, ".field private mWatchSession:Ljava/lang/String;", """.field mWatchSession:Ljava/lang/String;

.field progressFinished:Ljava/lang/Runnable;

.field progressWriteQueued:Z""")
    text = replace(text, f"    invoke-static {{v3}}, {BASE}player/ExternalPlayerService;->stopService({CONTEXT})V",
                   f"    invoke-static {{v0, v3}}, {RECEIVER}->stopAfterStandardResult({RESULT}{CONTEXT})V")
    old = f"""    iget-object v0, v0, {RESULT}->mVideoDbInfo:{DB_INFO}

    .line 531
    .line 532
    invoke-virtual {{v1, v0, v8}}, {DB_HELPER}->writeVideoInfo({DB_INFO}Z)V"""
    return replace(text, old, f"""    iget-object v4, v0, {RESULT}->progressFinished:Ljava/lang/Runnable;
    if-eqz v4, :write_standard_result
    const/4 v5, 0x1
    iput-boolean v5, v0, {RESULT}->progressWriteQueued:Z
    iget-object v0, v0, {RESULT}->mVideoDbInfo:{DB_INFO}
    invoke-virtual {{v1, v0, v8, v4}}, {DB_HELPER}->writeVideoInfo({DB_INFO}ZLjava/lang/Runnable;)V
    return-void

    :write_standard_result
""" + old)
edit("utils/ExternalPlayerResultListener", change_result)
