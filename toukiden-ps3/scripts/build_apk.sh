#!/bin/bash
set -e
unset MSYS_NO_PATHCONV
export MSYS2_ARG_CONV_EXCL='*'

P=T:/tk
RECOMP=T:/work/recomp/recomp
EBOOT=T:/work/dec/EBOOT.elf
SHADERC_ROOT=G:/port/build/android/deps
NDK=N:
BT=G:/bin/android-sdk/build-tools/35.0.0
AJ=G:/bin/android-sdk/platforms/android-36/android.jar
CM=G:/bin/android-sdk/cmake/3.31.6/bin/cmake.exe
NINJA=G:/bin/ninja/ninja.exe

export JAVA_HOME="/c/Program Files/Eclipse Adoptium/jdk-21.0.11.10-hotspot"
export PATH="$JAVA_HOME/bin:$PATH"

BD=$P/build-apk
OUT=$P/out
B=build-apk-java
mkdir -p "$OUT"
rm -rf "$B"
mkdir -p "$B/classes" "$B/dex" "$B/res"

# 1. libmain.so
IN="$EBOOT"
shopt -s nullglob
for e in T:/work/recomp/spu_programs/*.elf; do
    IN="$IN;$e"
done
shopt -u nullglob

PYEXE=$(cygpath -m "$(which python)")

"$CM" -S "$P/host" -B "$BD" -G Ninja "-DCMAKE_MAKE_PROGRAM=$NINJA" \
    "-DCMAKE_TOOLCHAIN_FILE=$NDK/build/cmake/android.toolchain.cmake" \
    -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-31 \
    -DCMAKE_BUILD_TYPE=Release \
    "-DCMAKE_PREFIX_PATH=$P/sysroot" \
    "-DCMAKE_FIND_ROOT_PATH=$P/sysroot" \
    -DPS3RECOMP_RSX_VULKAN=ON \
    "-DPS3RECOMP_DIR=$P/ps3recomp" \
    "-DRECOMP_DIR=$RECOMP" \
    "-DPython3_EXECUTABLE=$PYEXE" \
    "-DPORT_SPU_INPUTS=$IN" \
    "-DSHADERC_ROOT=$SHADERC_ROOT" \
    "-DSDL3_DIR=$P/sysroot/lib/cmake/SDL3" \
    -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=BOTH \
    -DPS3RECOMP_SPU_MERGE_CHUNKS=ON \
    -DHV_APK=ON \
    > "$BD-configure.log"

if [ -d "$BD/generated_spu" ]; then
    for f in "$BD"/generated_spu/*/spu_recomp.c "$BD"/generated_spu/*/spu_recomp.h; do
        if [ -f "$f" ]; then
            sed -i 's/(spu_context\* ctx)/(spu_context* __restrict ctx)/g' "$f"
        fi
    done
fi

"$CM" --build "$BD" -- -j ${TK_JOBS:-14} -k 0 > "$BD/build.log" 2>&1 || { grep -E "error" "$BD/build.log" | head -40; exit 1; }

mkdir -p "$B/lib/arm64-v8a"
"$NDK/toolchains/llvm/prebuilt/windows-x86_64/bin/llvm-strip.exe" -o "$B/lib/arm64-v8a/libmain.so" "$BD/libmain.so"
cp "$P/sysroot/lib/libSDL3.so" "$B/lib/arm64-v8a/"

# 2. Java -> dex
BCP="$(cygpath -w "$AJ")"
if [ -f "$BT/core-lambda-stubs.jar" ]; then
    BCP="$BCP;$(cygpath -w "$BT/core-lambda-stubs.jar")"
fi
javac -encoding UTF-8 -nowarn -source 8 -target 8 -bootclasspath "$BCP" -d "$B/classes" \
    $(find apk/java -name '*.java') 2> "$B/javac.log" || { cat "$B/javac.log"; exit 1; }
"$BT/d8.bat" --release --min-api 31 --lib "$AJ" --output "$B/dex" $(find "$B/classes" -name '*.class')

# 3. resources + manifest
"$BT/aapt2.exe" compile --dir apk/res -o "$B/res/res.zip"
mkdir -p "$B/assets"
cp "$EBOOT" "$B/assets/EBOOT.ELF"
"$BT/aapt2.exe" link -I "$AJ" --manifest apk/AndroidManifest.xml -A "$B/assets" -o "$B/base.apk" "$B/res/res.zip"

# 4. dex + libs into the APK, align, sign
python -I - "$B" <<'EOF'
import os, sys, zipfile
b = sys.argv[1]
with zipfile.ZipFile(os.path.join(b, 'base.apk'), 'a', zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(b, 'dex', 'classes.dex'), 'classes.dex')
    for so in ('libmain.so', 'libSDL3.so'):
        z.write(os.path.join(b, 'lib', 'arm64-v8a', so), 'lib/arm64-v8a/' + so)
EOF
"$BT/zipalign.exe" -f -p 4 "$B/base.apk" "$B/aligned.apk"
KS=apk/debug.keystore
[ -f "$KS" ] || keytool -genkeypair -keystore "$KS" -storepass android -keypass android -alias hv \
    -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=hackversus port" > /dev/null
"$BT/apksigner.bat" sign --ks "$KS" --ks-pass pass:android --key-pass pass:android \
    --out "$OUT/toukiden.apk" "$B/aligned.apk"
ls -l "$OUT/toukiden.apk"
