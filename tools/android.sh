#!/bin/bash
# usage: [PROBE=1] android.sh <godot binary> <android_release.apk from Godot's export templates> <keystore> <alias> <password> [version code]   -> build/full-tank-no-plan.apk, for 64-bit phones
# Needs Java, apksigner and zipalign (Debian/Ubuntu packages of the same names; no Android SDK). Works on a copy of the game, so the web build is not affected.
set -e; cd "$(dirname "$0")/.."; R=$PWD; GD=$1; TPL=$(realpath "$2"); KEY=$(realpath "$3"); V=${6:-1}; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/sdk/platform-tools" "$T/sdk/platforms/android-36" "$T/sdk/cmdline-tools/latest/bin" "$T/c/godot" "$R/build"; for v in 36.1.0; do   # the version Godot 4.8 asks for
  mkdir -p "$T/sdk/build-tools/$v"; for b in apksigner zipalign; do ln -s "$(which $b)" "$T/sdk/build-tools/$v/$b"; done; done; ln -s "$(which true)" "$T/sdk/platform-tools/adb"
J=$(dirname "$(dirname "$(readlink -f "$(which java)")")"); mkdir -p "$T/java/bin"; for b in java javac keytool; do p=$J/bin/$b; [ -e "$p" ] || p=$(which true); ln -s "$p" "$T/java/bin/$b"; done
cp -r game "$T/game"; cp android/*.svg android/splash.png "$T/game/"; cd "$T/game"
python3 - "$T" "$TPL" "$V" <<'P'
import sys,os
t,tpl,v=sys.argv[1:];p='project.godot';s=open(p).read()
s=s.replace('[display]\n','boot_splash/bg_color=Color(0.039, 0.42, 0.239, 1)\nboot_splash/image="res://splash.png"\nboot_splash/stretch_mode=1\nconfig/version="0.%s"\n[display]\nwindow/handheld/orientation=4\n'%v,1).replace('[rendering]\n','[rendering]\ntextures/vram_compression/import_etc2_astc=true\n',1);open(p,'w').write(s)
open('export_presets.cfg','w').write('''[preset.0]
name="Android"
platform="Android"
runnable=true
custom_features="%s"
export_filter="all_resources"
include_filter="*.json,*.bin"
exclude_filter=""
export_path=""
[preset.0.options]
custom_template/release="%s"
gradle_build/use_gradle_build=false
architectures/armeabi-v7a=false
architectures/arm64-v8a=true
architectures/x86=false
architectures/x86_64=false
version/code=%s
version/name="0.%s"
package/unique_name="io.github.psnehanshu.fulltanknoplan"
package/name="Full Tank, No Plan"
package/signed=true
package/app_category=2
launcher_icons/main_192x192="res://icon.svg"
launcher_icons/adaptive_foreground_432x432="res://front.svg"
launcher_icons/adaptive_background_432x432="res://back.svg"
launcher_icons/adaptive_monochrome_432x432="res://mono.svg"
screen/immersive_mode=true
screen/background_color=Color(0.039, 0.42, 0.239, 1)
'''%('probe' if os.environ.get('PROBE') else '',tpl,v,v))
e='[gd_resource type="EditorSettings" format=3]\n\n[resource]\nexport/android/java_sdk_path = "%s/java"\nexport/android/android_sdk_path = "%s/sdk"\n'%(t,t)
for n in('4','4.8'):open(t+'/c/godot/editor_settings-%s.tres'%n,'w').write(e)
P
export XDG_CONFIG_HOME=$T/c GODOT_ANDROID_KEYSTORE_RELEASE_PATH=$KEY GODOT_ANDROID_KEYSTORE_RELEASE_USER=$4 GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD=$5
"$GD" --headless --path . --import >"$T/log" 2>&1 || true; "$GD" --headless --path . --export-release Android "$R/build/full-tank-no-plan.apk" >>"$T/log" 2>&1 || { grep -iE "error|cannot|fail|android|java" "$T/log" | tail -20; exit 1; }
grep -iE "ERROR|warn" "$T/log" | sort | uniq -c | head -8; ls -l "$R/build/full-tank-no-plan.apk"
