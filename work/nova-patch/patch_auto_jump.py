from pathlib import Path
import re

ROOT = Path("work/nova-dec/smali/com/archos/mediacenter/video")
BASE = "Lcom/archos/mediacenter/video/"
ROUTING = BASE + "utils/PlaybackRouting;"
PLAY = BASE + "utils/PlayUtils;"
STARTER = BASE + "utils/ExternalPlayerWithResultStarter;"
VIDEO = BASE + "browser/adapters/object/Video;"
ACTIVITY = "Landroid/app/Activity;"
CONTEXT = "Landroid/content/Context;"
MENU = "Landroid/view/Menu;"
DETAILS = BASE + "info/VideoInfoActivityFragment;"
PARAMS = f"{CONTEXT}{VIDEO}IZI{STARTER}J"
PLAYER_MENU_ID = "0x6e6f7601"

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

def play_utils(text):
    text = replace(text, ".field externalTarget:Ljava/lang/String;",
                   ".field externalTarget:Ljava/lang/String;\n\n.field requestedTarget:Ljava/lang/String;")
    header = f".method public static startVideo({PARAMS})V"
    call = f"startVideoWithTarget({PARAMS}Ljava/lang/String;)V"
    method_start = text.index(header)
    text = text[:method_start] + f"""{header}
    .locals 9

    move-object v0, p0
    move-object v1, p1
    move v2, p2
    move v3, p3
    move v4, p4
    move-object v5, p5
    move-wide/from16 v6, p6
    const/4 v8, 0x0
    invoke-static/range {{v0 .. v8}}, {PLAY}->{call}
    return-void
.end method

""" + text[method_start:].replace(header, ".method public static " + call, 1)
    new_method = ".method public static " + call
    constructor = f"    invoke-direct {{v0}}, {PLAY}-><init>()V"
    text = method(text, new_method, lambda body: replace(body, constructor, constructor + f"""

    move-object/from16 v1, p8
    iput-object v1, v0, {PLAY}->requestedTarget:Ljava/lang/String;
"""))

    def preserve_position(body):
        marker = "    :cond_7\n    iget-object v1, p0,"
        return replace(body, marker, f"""    :cond_7
    iget-object v1, p0, {PLAY}->requestedTarget:Ljava/lang/String;
    if-eqz v1, :use_database_position
    iget v1, p0, {PLAY}->mResumePosition:I
    if-ltz v1, :use_database_position
    move v6, v1
    :use_database_position
    iget-object v1, p0,""")
    return method(text, ".method public onVideoDb(", preserve_position)

edit("utils/PlayUtils", play_utils)

def main_menu(body):
    marker = f"    invoke-super {{p0, p1}}, {ACTIVITY}->onCreateOptionsMenu({MENU})Z"
    return replace(body, marker, f"    invoke-static {{p0, p1}}, {ROUTING}->addLibraryPlayerAction({ACTIVITY}{MENU})V\n\n" + marker)
edit("browser/MainActivity", lambda text: method(text, ".method public onCreateOptionsMenu(", main_menu))

def details_menu(body):
    marker = "    invoke-interface {v1}, Landroid/view/Menu;->clear()V"
    return replace(body, marker, marker + f"""

    invoke-virtual {{p0}}, Landroidx/fragment/app/q;->getActivity()Landroidx/fragment/app/v;
    move-result-object v2
    invoke-static {{v2, v1}}, {ROUTING}->addPlayerAction({CONTEXT}{MENU})V
""")

def details_click(body):
    return replace(body, "    .locals 5\n", f"""    .locals 5

    invoke-interface {{p1}}, Landroid/view/MenuItem;->getItemId()I
    move-result v0
    const v1, {PLAYER_MENU_ID}
    if-ne v0, v1, :use_original_menu
    invoke-virtual {{p0}}, Landroidx/fragment/app/q;->getActivity()Landroidx/fragment/app/v;
    move-result-object v0
    iget-object v1, p0, {DETAILS}->mCurrentVideo:{VIDEO}
    invoke-static {{v0, v1, p0}}, {ROUTING}->showForVideo({ACTIVITY}{VIDEO}{STARTER})V
    const/4 v0, 0x1
    return v0
    :use_original_menu
""")
edit("info/VideoInfoActivityFragment", lambda text: method(
    method(text, ".method private setCurrentVideo(", details_menu),
    ".method public onMenuItemClick(", details_click))

def now_playing_menu(body):
    marker = "    if-nez v0, :cond_13\n\n    .line 14"
    return replace(body, marker, f"""    if-nez v0, :cond_13

    invoke-static {{p0, p1}}, {ROUTING}->addNowPlayingAction({ACTIVITY}{MENU})V

    .line 14""")
edit("player/PlayerActivity", lambda text: method(text, ".method public onCreateOptionsMenu(", now_playing_menu))
