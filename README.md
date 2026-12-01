# NOVA 外播版

基于 NOVA Video Player 6.6.9 的非官方 Android 修改版，适配 Quest 3 上的 AoLei 播放器 Pro。

- 点影片先进入详情页。「从头播放」从 0 秒开始，「恢复播放」从保存位置开始。
- 右上角「选择播放器」可设置自动外播，也可以用「立即跳转」手动打开当前影片。
- AoLei Pro 回传的播放位置会保存到 NOVA。AoLei 标准版不在外播选项中。

## 安装

从 [Releases](../../releases/latest) 下载 APK。同签名的旧外播版可覆盖更新。官方 NOVA 的签名不同，替换前请备份资料，再卸载官方版。

## 来源与验证

基于 [NOVA 6.6.9](https://github.com/nova-video-player/aos-AVP/releases/tag/v6.6.9)。[上游源码版本清单](https://github.com/nova-video-player/aos-AVP/releases/download/v6.6.9/manifest.xml) 列出原版各组件的提交。应用的修改源码与构建脚本见 [work/nova-patch](work/nova-patch)。本仓库保留 NOVA 上游 Apache 2.0 许可证。APK 内第三方组件沿用各自许可证。

已在模拟器验证从头播放、模拟进度回传、重启后恢复播放和手动跳转。此构建已在 Quest 3 上安装并启动。头显内播放和真实进度回传未做完整验证。

反馈请附设备型号、NOVA 构建号、AoLei Pro 版本和复现步骤。