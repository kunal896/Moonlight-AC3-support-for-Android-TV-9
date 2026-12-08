package com.limelight.binding.audio;

import android.app.Activity;
import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioDeviceInfo;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;
import android.util.Log;
import android.widget.Toast;

import com.limelight.nvstream.av.audio.AudioRenderer;
import com.limelight.nvstream.jni.MoonBridge;

/** Six-channel decoded Moonlight PCM -> native AC-3 encoder -> encoded Android track. */
public final class OpticalAudioRenderer implements AudioRenderer {
    private static final String TAG = "MoonlightAC3";
    private static final int RATE = 48000;
    private static final int BIT_RATE = 448000;
    private static final int SAMPLES_PER_AC3_FRAME = 1536;
    private final Activity game;
    private final boolean iec;
    private AudioTrack track;
    private PassthroughEncoder encoder;
    private short[] words = new short[0];
    private boolean loggedFirstWrite;
    private boolean failed;
    private volatile boolean stopping;

    public OpticalAudioRenderer(Activity game, boolean iec) {
        this.game = game;
        this.iec = iec;
    }

    @Override
    public int setup(MoonBridge.AudioConfiguration config, int rate, int packetSamples) {
        if (config.channelCount != 6 || rate != RATE) {
            reportFailure("Host supplied " + config.channelCount + " channels at " + rate + " Hz", false);
            return -1;
        }
        try {
            encoder = new PassthroughEncoder(PassthroughEncoder.Codec.AC3, RATE, 6, BIT_RATE, iec);
            track = openTrack();
            Log.i(TAG, "AC3 5.1, 448 kb/s, 48000 Hz, " + transport() + ", Opus samples/packet=" + packetSamples);
            return 0;
        } catch (RuntimeException | LinkageError e) {
            cleanup();
            reportFailure("Cannot open " + transport() + ": " + e.getMessage(), false);
            return -2;
        }
    }

    private String transport() {
        return iec ? "IEC 61937" : "raw AC-3";
    }

    private AudioTrack openTrack() {
        int format = iec ? AudioFormat.ENCODING_IEC61937 : AudioFormat.ENCODING_AC3;
        int[] masks = iec ? new int[] {AudioFormat.CHANNEL_OUT_STEREO} :
                new int[] {AudioFormat.CHANNEL_OUT_5POINT1, AudioFormat.CHANNEL_OUT_STEREO};
        int bytesPerFrame = iec ? SAMPLES_PER_AC3_FRAME * 4 : BIT_RATE * SAMPLES_PER_AC3_FRAME / (8 * RATE);
        AudioManager manager = (AudioManager) game.getSystemService(Context.AUDIO_SERVICE);
        RuntimeException last = null;
        for (int mask : masks) {
            AudioTrack candidate = null;
            try {
                int minimum = AudioTrack.getMinBufferSize(RATE, mask, format);
                int frames = Math.max(2, (minimum + bytesPerFrame - 1) / bytesPerFrame);
                candidate = new AudioTrack.Builder()
                        .setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                                .setContentType(AudioAttributes.CONTENT_TYPE_MOVIE).build())
                        .setAudioFormat(new AudioFormat.Builder().setEncoding(format).setChannelMask(mask)
                                .setSampleRate(RATE).build())
                        .setTransferMode(AudioTrack.MODE_STREAM).setBufferSizeInBytes(frames * bytesPerFrame).build();
                for (AudioDeviceInfo device : manager.getDevices(AudioManager.GET_DEVICES_OUTPUTS)) {
                    if (device.getType() == AudioDeviceInfo.TYPE_LINE_DIGITAL) {
                        Log.i(TAG, "Requested digital-line route: " + candidate.setPreferredDevice(device));
                        break;
                    }
                }
                candidate.play();
                Log.i(TAG, "Opened encoding=" + format + " mask=" + mask + " requestedBytes=" + frames * bytesPerFrame);
                return candidate;
            } catch (RuntimeException e) {
                if (candidate != null) candidate.release();
                Log.w(TAG, "Track rejected mask " + mask, e);
                last = e;
            }
        }
        throw new IllegalStateException("Android rejected the output track", last);
    }

    @Override
    public void playDecodedAudio(short[] pcm) {
        if (stopping || failed || MoonBridge.getPendingAudioDuration() > 64) return;
        try {
            int length = encoder.encode(pcm);
            if (length < 0) throw new IllegalStateException("Encoder error " + length);
            if (length == 0) return;
            byte[] data = encoder.getOutput();
            int units = length;
            if (iec) {
                units = length / 2;
                if (words.length < units) words = new short[units];
                for (int i = 0; i < units; i++) {
                    words[i] = (short) ((data[2 * i] & 255) | (data[2 * i + 1] << 8));
                }
            }
            for (int offset = 0; offset < units && !stopping;) {
                int written = iec ? track.write(words, offset, units - offset, AudioTrack.WRITE_BLOCKING) :
                        track.write(data, offset, units - offset, AudioTrack.WRITE_BLOCKING);
                if (stopping) return;
                if (written <= 0) throw new IllegalStateException("AudioTrack write returned " + written);
                offset += written;
            }
            if (!loggedFirstWrite && !stopping) {
                AudioDeviceInfo device = track.getRoutedDevice();
                Log.i(TAG, "First complete AC3 write via " + transport() + ", route type=" +
                        (device == null ? "unreported" : device.getType()));
                loggedFirstWrite = true;
            }
        } catch (RuntimeException e) {
            if (!stopping) reportFailure(transport() + " stopped: " + e.getMessage(), true);
        }
    }

    private void reportFailure(String message, boolean endStream) {
        failed = true;
        Log.e(TAG, message);
        game.runOnUiThread(() -> {
            Toast.makeText(game, message + ". Try the other AC3 mode in Audio settings.", Toast.LENGTH_LONG).show();
            if (endStream) game.finish();
        });
    }

    @Override public void start() { }

    @Override public void stop() {
        stopping = true;
        if (track != null) track.pause();
    }

    @Override public void cleanup() {
        if (track != null) {
            track.release();
            track = null;
        }
        if (encoder != null) {
            encoder.release();
            encoder = null;
        }
    }
}
