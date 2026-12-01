from pathlib import Path
import re

root = Path("work/nova-dec/smali/com/archos/mediacenter/video")
members = "Lcom/archos/mediacenter/video/utils/"
route = members + "PlaybackRouting;"
play = members + "PlayUtils;"
starter = members + "ExternalPlayerWithResultStarter;"
video = "Lcom/archos/mediacenter/video/browser/adapters/object/Video;"
context = "Landroid/content/Context;"
activity = "Landroid/app/Activity;"
intent = "Landroid/content/Intent;"
signature = f"({context}{video}Ljava/lang/String;IZI{starter}J)V"

def edit(name, transform):
    path = root / (name + ".smali")
    path.write_text(transform(path.read_text(encoding="utf-8")), encoding="utf-8")

def change(text, old, new, expected=1):
    assert text.count(old) == expected, (old, text.count(old))
    return text.replace(old, new)

def method(text, start, transform):
    idx = text.index(start)
    end = text.index(".end method", idx) + len(".end method")
    return text[:idx] + transform(text[idx:end]) + text[end:]

def patch_play(text):
    text = change(text, ".field private mVideoDbInfo", ".field mVideoDbInfo")
    text = change(text, "# direct methods", ".field externalTarget:Ljava/lang/String;\n\n\n# direct methods")
    text = re.sub(r"(?s)\.method private static allow3rdPartyPlayer\(.*?\.end method\n\n", "", text, count=1)
    text = change(text, f".method private startPlayer{signature}", f""".method private startPlayer{signature}
    .locals 0

    invoke-static/range {{p0 .. p9}}, {route}->chooseAndStart({play}{signature[1:]}
    return-void
.end method

.method startSelectedPlayer{signature}""")
    text = change(text, f"invoke-static {{p1}}, {play}->allow3rdPartyPlayer({context})Z",
                  f"invoke-static {{p0}}, {route}->hasTarget({play})Z")

    def dispatch(body):
        body = body.replace(f"invoke-static {{v2}}, {play}->allow3rdPartyPlayer({context})Z",
                            f"invoke-static {{v1}}, {route}->hasTarget({play})Z", 1)
        idx = body.index("    if-eqz v4, :cond_14")
        return body[:idx] + f"""    invoke-static {{v2, v5, v8, v4, v1}}, {route}->dispatch({context}{intent}{video}{starter}{play})V

    return-void
.end method"""
    text = method(text, ".method private onResumeReady(", dispatch)

    def generic(body):
        key = "    .locals 8\n"
        body = change(body, key, key + f"""
    invoke-static {{p0, p1}}, {route}->playVideoFile(Lcom/archos/filecorelibrary/MetaFile2;{context})Z
    move-result v0
    if-eqz v0, :open_original_file
    return-void
    :open_original_file
""")
        return re.sub(r"invoke-virtual (\{[^}]+\}), Landroid/content/Context;->startActivity\(Landroid/content/Intent;\)V",
                      rf"invoke-static \1, {route}->openGenericFile({context}{intent})V", body)
    return method(text, ".method public static openAnyFile(", generic)

edit("utils/PlayUtils", patch_play)

def phone(body):
    body = change(body, f"instance-of p1, p1, {video}", f"instance-of p2, p1, {video}")
    idx = body.index(f"instance-of p2, p1, {video}")
    body = body[:idx] + body[idx:].replace("if-eqz p1, :cond_0", "if-eqz p2, :cond_0", 1)
    old = "    invoke-virtual {p0, p3}, Lcom/archos/mediacenter/video/browser/BrowserByVideoObjects;->displayInfo(I)V"
    return change(body, old, f"""    invoke-virtual {{p0}}, Landroidx/fragment/app/q;->getActivity()Landroidx/fragment/app/v;
    move-result-object p2
    invoke-static {{p2}}, {route}->useOriginalDetails({context})Z
    move-result p2
    if-nez p2, :show_original_details

    check-cast p1, {video}
    const/4 p2, 0x1
    invoke-virtual {{p0, p1, p2}}, Lcom/archos/mediacenter/video/browser/BrowserByVideoObjects;->startVideo({video}I)V
    return-void

    :show_original_details
""" + old)

edit("browser/BrowserByVideoObjects", lambda s: method(s, ".method public onItemClick(", phone))

def tv(body):
    old = "    .line 1\n    new-instance v0, Landroid/content/Intent;"
    return change(body, old, f"""    invoke-static {{p0, p1, p6, p7}}, {route}->playFromDetailsTap({activity}{video}J)Z
    move-result v0
    if-eqz v0, :show_original_details
    return-void
    :show_original_details

""" + old)
edit("leanback/VideoViewClickedListener", lambda s: method(s, ".method public static showVideoDetails(Landroid/app/Activity;" + video + "Lyx0;ZZZJLn4;)V", tv))

def tv_files(body):
    old = "    .line 1\n    new-instance v0, Landroid/content/Intent;"
    return change(body, old, f"""    invoke-virtual {{p0}}, Landroidx/fragment/app/q;->getActivity()Landroidx/fragment/app/v;
    move-result-object v0
    const-wide/16 v1, -0x1
    invoke-static {{v0, p1, v1, v2}}, {route}->playFromDetailsTap({activity}{video}J)Z
    move-result v0
    if-eqz v0, :show_original_details
    return-void
    :show_original_details

""" + old)
edit("leanback/filebrowsing/ListingFragment", lambda s: method(s, ".method private openDetailsActivity(", tv_files))

def deep_link(body):
    begin = body.index("    iget-object p1, p0, Lcom/archos/mediacenter/video/browser/MainActivity;->mPreferences:", body.index('const-string v1, "allow_3rd_party_player"') - 300)
    end = body.index("    const-class p1, Lcom/archos/mediacenter/video/player/PlayerActivity;", begin)
    return body[:begin] + "    const/4 v2, 0x0\n\n" + body[end:]
edit("browser/MainActivity", deep_link)
