package com.archos.mediacenter.video.utils;

import android.content.Context;
import android.util.AttributeSet;
import androidx.preference.Preference;

public final class PlaybackPreference extends Preference {
    public PlaybackPreference(Context context, AttributeSet attributes) {
        super(context, attributes);
        setPersistent(false);
        setTitle(PlaybackRouting.text("默认播放器", "Default video player"));
        refresh();
    }

    private void refresh() {
        setSummary(PlaybackRouting.summary(getContext()));
    }

    @Override
    public void onClick() {
        PlaybackRouting.showSettings(getContext(), this::refresh);
    }
}
