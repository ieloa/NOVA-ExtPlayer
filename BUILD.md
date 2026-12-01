# 构建修改版

需要 Windows、JDK 21、Python 3、Android SDK 平台/API 36、Build Tools 36.0.0 和 Apktool 2.10.0。

1. 将上游 6.6.9 universal APK 保存为 work/nova-stock.apk。
2. 运行 java -jar apktool.jar d -r -o work/nova-dec work/nova-stock.apk。
3. 按顺序运行 work/nova-patch/patch_smali.py、patch_auto_jump.py 和 patch_progress.py。
4. 运行 java -jar apktool.jar b -o work/nova-intermediate.apk work/nova-dec。
5. 从仓库根目录运行 work/nova-patch/compile_helper.py 和 work/nova-patch/package_apk.py。按本机安装位置调整脚本中的 JDK 路径。
6. 用 zipalign 对齐 work/nova-unsigned.apk，再用 apksigner 和自己的密钥签名。