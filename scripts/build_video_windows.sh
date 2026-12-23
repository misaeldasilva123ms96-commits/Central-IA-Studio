#!/usr/bin/env bash
# Run in a fresh Ubuntu 24.04 checkout. Never use a system codec library.
set -euo pipefail
root="$PWD/work/video-build"
mkdir -p "$root"
cd "$root"
mkdir prefix sources runtime runtime/licenses
prefix="$root/prefix"
export PKG_CONFIG_LIBDIR="$prefix/lib/pkgconfig"
export PKG_CONFIG_PATH=
cross=x86_64-w64-mingw32-
jobs=4
fetch() {
    git init -q "$1"
    git -C "$1" fetch --depth 1 "$2" "$3"
    git -C "$1" checkout -q --detach FETCH_HEAD
    test "$(git -C "$1" rev-parse HEAD)" = "$3"
    git -C "$1" archive --prefix="$1/" --format=zip HEAD >"sources/$1-$3.zip"
    printf '%s %s %s\n' "$1" "$2" "$3" >> sources/revisions.txt
}
fetch ffmpeg https://github.com/FFmpeg/FFmpeg.git 945159fc5ba05803b630b64bfe62ace6d50b85ad
fetch zlib https://github.com/madler/zlib.git da607da739fa6047df13e66a2af6b8bec7c2a498
fetch aom https://aomedia.googlesource.com/aom aac27b8f291ed449fac576bcce0ad0ca189be851
fetch vpx https://chromium.googlesource.com/webm/libvpx 7e000a41a7727d5b9477dbbe5727431560d6a16c
for project in ffmpeg zlib aom vpx; do
    mkdir "runtime/licenses/$project"
    find "$project" -maxdepth 1 -type f \( -name 'LICENSE*' -o -name 'COPYING*' -o -name 'PATENTS*' -o -name 'AUTHORS*' \) -exec cp {} "runtime/licenses/$project/" \;
    test -n "$(ls "runtime/licenses/$project")"
done
cp sources/revisions.txt runtime/licenses/
mkdir -p "$prefix/include" "$prefix/lib"
# Keep the MinGW threads runtime local even on machines with Git in PATH.
pthread=$("${cross}gcc" -print-file-name=libwinpthread.a)
test -s "$pthread"
cp "$pthread" "$prefix/lib/libwinpthread.a"
cp "$pthread" "$prefix/lib/libpthread.a"
cp ../../desktop/winpthreads-COPYING.txt runtime/licenses/
cp /usr/share/doc/mingw-w64-x86-64-dev/copyright runtime/licenses/mingw-copyright.txt
dpkg-query -W mingw-w64-x86-64-dev > sources/toolchain.txt
sha256sum "$pthread" >> sources/toolchain.txt
make -C zlib -j"$jobs" -f win32/Makefile.gcc PREFIX="$cross" libz.a
cp zlib/libz.a "$prefix/lib/"
cp zlib/{zlib,zconf}.h "$prefix/include/"
cmake -S aom -B av1 -DCMAKE_SYSTEM_NAME=Windows -DCMAKE_SYSTEM_PROCESSOR=x86_64 \
    -DCMAKE_C_COMPILER="${cross}gcc" -DCMAKE_CXX_COMPILER="${cross}g++" \
    -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_BUILD_TYPE=Release \
    -DENABLE_DOCS=OFF -DENABLE_EXAMPLES=OFF -DENABLE_TESTS=OFF -DENABLE_TOOLS=OFF -DENABLE_TESTDATA=OFF
cmake --build av1 -j "$jobs"
cmake --install av1
(
    cd vpx
    CROSS="$cross" ./configure --target=x86_64-win64-gcc --prefix="$prefix" --disable-examples --disable-tools --disable-docs --disable-unit-tests --disable-vp8
    make -j"$jobs"
    make install
)
(
    cd ffmpeg
    ./configure --target-os=mingw32 --arch=x86_64 --cross-prefix="$cross" --enable-cross-compile \
        --prefix="$prefix" --pkg-config=pkg-config --pkg-config-flags=--static \
        --extra-cflags="-I$prefix/include" --extra-ldflags="-L$prefix/lib -static-libgcc" \
        --disable-autodetect --disable-network --disable-doc --disable-debug --disable-ffplay \
        --disable-static --enable-shared --disable-everything --enable-zlib --enable-libaom --enable-libvpx \
        --enable-protocol=file,pipe --enable-demuxer=image2,png_pipe,mov,matroska,gif \
        --enable-muxer=mp4,webm,gif,null --enable-encoder=libaom_av1,libvpx_vp9,gif,wrapped_avframe \
        --enable-decoder=png,libaom_av1,vp9,gif --enable-parser=png,av1,vp9 \
        --enable-filter=scale,format,split,palettegen,paletteuse,fps,null,trim,setpts
    grep -q '^#define CONFIG_LIBAOM_AV1_ENCODER 1' config_components.h
    grep -q '^#define CONFIG_LIBVPX_VP9_ENCODER 1' config_components.h
    grep -q '^#define CONFIG_GPL 0' config.h
    grep -q '^#define CONFIG_NONFREE 0' config.h
    make -j"$jobs"
    make install
)
cp "$prefix/bin/"{ffmpeg.exe,ffprobe.exe,*.dll} runtime/
"${cross}objdump" -p runtime/*.exe runtime/*.dll > sources/imports.txt
if grep -Ei 'DLL Name: (libwinpthread|libgcc|libstdc)' sources/imports.txt; then
    echo 'Unexpected MinGW runtime required by codecs' >&2
    exit 1
fi
cp ffmpeg/{config.h,config_components.h} sources/
cp ../../scripts/build_video_windows.sh sources/
(cd sources && sha256sum *.zip > SHA256SUMS.txt)
(cd runtime && sha256sum *.exe *.dll > binaries.sha256)
