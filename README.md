# Moonlight AC3 for Android TV

A Moonlight Android 12.2 fork that encodes decoded 5.1 audio to Dolby Digital on the client. It supports raw AC-3 and IEC 61937 over compatible Android audio outputs. It was built for the Android 9 Xiaomi Mi Box and Sony HT-RT40 over optical. Physical routing on that specific firmware remains to be verified.

In Audio Settings, choose **Dolby Digital 5.1 (raw AC-3)** or **Dolby Digital 5.1 (IEC 61937)**. A stock Sunshine host can supply the six-channel Opus stream. Use a 5.1-capable capture endpoint on Windows.

See [BUILD.md](BUILD.md) for the tested APK build and dependency provenance. This archive includes the complete application source, Moonlight's native source tree with pinned submodules vendored, and Ariane's encoder source and FFmpeg source archive. The tested Gradle build uses the digest-pinned upstream native binaries described in BUILD.md.

Based on [Moonlight Android](https://github.com/moonlight-stream/moonlight-android) with the encoder from [Ariane](https://github.com/kefrens/ariane-android). See [LICENSE.txt](LICENSE.txt) and [native-reference](native-reference/) for licenses and notices.
