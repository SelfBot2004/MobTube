package com.liskovsoft.smartyoutubetv2.tv.mobile;

import com.liskovsoft.smartyoutubetv2.common.app.views.PlaybackView;
import com.liskovsoft.smartyoutubetv2.common.app.views.ViewManager;
import com.liskovsoft.smartyoutubetv2.tv.ui.main.MainApplication;
import com.liskovsoft.smartyoutubetv2.tv.ui.playback.PlaybackActivity;

public final class MobileApplication extends MainApplication {
    @Override public void onCreate() {
        super.onCreate();
        ViewManager views = ViewManager.instance(this);
        views.setRoot(MobileActivity.class);
        views.register(PlaybackView.class, PlaybackActivity.class, MobileActivity.class);
    }
}
