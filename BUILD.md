# Moonlight AC3 for Mi Box

This personal Android TV build starts from Moonlight Android v12.2, commit b48494cb96bff23d8886c4775cc4f39a1075495d. It integrates the Java JNI wrapper and native encoder from Ariane v1.1.0, commit 1d3a8e74ecdcdeb4d075876d28b11a1c0fb84b8d. The APK package is com.limelight.miboxac3. The minimum Android version is 9 (API 28). It contains armeabi-v7a and arm64-v8a code.

## Build the APK

Install a JDK 17, Python 3 and the Android SDK with Platform 37.0 and Build Tools 37.0.0. Set ANDROID_HOME and JAVA_HOME. Extract this archive in a new directory and run the following commands at its root.

```sh
python3 prepare-native.py
./gradlew assembleDebug
```

On Windows use `py -3 prepare-native.py` and `gradlew.bat assembleDebug`. The debug APK is under app/build/outputs/apk/debug and installs under com.limelight.miboxac3.debug. The wrapper supplies Gradle 9.7.1. The Android Gradle Plugin is 9.4.0. The first build downloads dependencies from Google Maven, Maven Central and JitPack.

For the release build run `./gradlew assembleRelease`. Sign app/build/outputs/apk/release/app-release-unsigned.apk with the Android SDK's apksigner and your own key. The delivered test APK was signed separately. Android requires the same signer for in-place updates of a given package. A release you sign yourself can use a different application ID, or you can uninstall the custom test package and pair again.

## How the custom build works

The audio configuration preference adds two AC-3 options and selects raw AC-3 on a fresh install. Both negotiate the stock Sunshine six-channel configuration. The existing JNI decoder writes interleaved FL, FR, FC, LFE, surround left and surround right PCM to the selected renderer. Conventional stereo, 5.1 PCM and 7.1 PCM still select the original AndroidAudioRenderer.

OpticalAudioRenderer reuses PassthroughEncoder in small chunks on the audio callback. AC-3 uses 1,536 samples per channel at 48 kHz and 448 kbit/s. Each frame is 1,792 bytes. In raw mode Android receives complete syncframes and the firmware handles transport. In IEC mode the encoder emits 6,144-byte bursts. Java writes those as little-endian 16-bit words to a stereo-mask IEC track. Both paths handle partial writes. The requested track buffer is at least two complete units or the device minimum rounded up. The device controls actual presentation latency. The renderer skips stale decoded packets when the upstream queue exceeds 64 ms and reports failed encoded output. An AC-3 setting cannot silently switch to PCM inside the application. Android's audio HAL can still select or transform the actual output.

## Native dependencies and licenses

The build imports the unchanged streaming core from the official v12.2 non-root release and the unchanged FFmpeg-based encoder from the two official Ariane v1.1.0 ARM releases. prepare-native.py pins the three APK SHA-256 hashes, verifies the complete downloads, and extracts only the named libraries. It runs on demand. No NDK is needed for this import-based build.

The corresponding Moonlight source and native build files are at https://github.com/moonlight-stream/moonlight-android/tree/v12.2 . For a complete native checkout use `git clone --branch v12.2 --recursive https://github.com/moonlight-stream/moonlight-android.git`. The official NDK version is recorded in its app/build.gradle. The vendored native dependencies and submodules follow that tag.

The source of the encoder, its JNI bridge and FFmpeg build recipe are included under native-reference/ptenc. The tagged implementation is at https://github.com/kefrens/ariane-android/tree/v1.1.0/app/src/main/jni/ptenc . The recipe uses FFmpeg n7.1 and NDK 27.0.12077973. See https://github.com/FFmpeg/FFmpeg/tree/n7.1 . Upstream notices are under LICENSE.txt and native-reference. The release APK in this delivery uses the pinned release binaries. Rebuilding their source with a different compiler may change the bytes.

## Verification

The validation directory contains the host test, Android C harness, output checks and measured results. check.py uses NumPy and FFmpeg with flite, drawtext and libx264. It expects libptenc.so alongside it, built from the supplied ptenc.c and a host FFmpeg n7.1 configured with the AC-3 encoder. Create a sibling testing-kit directory before running it. It generates the two listening fixtures as well as the local test bitstream.

For the packaged ARM test, the harness was compiled with the NDK to link libmoonlight-ptenc.so. Both copies of that library were extracted directly from the signed APK. QEMU user-mode ran the ARM64 encoder with Android 9 system libraries, and the 32-bit encoder with Android 7 system libraries. The Google API 28 AOSP ARM64 system image supplied only 64-bit libraries. This is native encoder coverage. UI startup, pairing, the live Sunshine connection, AudioTrack timing and optical routing require device testing.

validation/arm/roundtrip.c reads signed 16-bit, 48 kHz, six-channel PCM on stdin in 240-sample chunks. Argument 0 emits raw AC-3 and 1 emits IEC bursts. Convert Windows-speaker-check.wav with `ffmpeg -i Windows-speaker-check.wav -f s16le test.pcm`, then feed that PCM to the harness. Name the outputs arm-0.audio, arm-1.audio, aarch64-0.audio and aarch64-1.audio alongside arm/check-output.py. That script independently decodes with FFmpeg and checks the channel in each three-second slot, the payload lengths, padding, frame count and byte-for-byte identity of the unwrapped AC-3. The finite 18-second fixture ends with silence. Its last partial AC-3 frame is discarded, as it would be when a live stream ends.
