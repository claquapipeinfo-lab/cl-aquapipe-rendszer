import os, subprocess
from PIL import Image

NS_ANDROID = "http://" + "schemas." + "android.com" + "/apk/res/android"
APP_URL = "https://" + "cl-aquapipe-rendszer-tkkv2jtuxharesf9erejjj.streamlit.app" + "/?embed=true&embed_options=show_padding"

os.makedirs("native_sos/app/src/main/java/hu/claquapipe/sos", exist_ok=True)
os.makedirs("native_sos/app/src/main/res/values", exist_ok=True)
os.makedirs("native_sos/app/src/main/res/mipmap-xxxhdpi", exist_ok=True)

sdk_path = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or "/usr/local/lib/android/sdk"
open("native_sos/local.properties", "w", encoding="utf-8").write(f"sdk.dir={sdk_path}\n")

if os.path.exists("Ugyfel_SOS_App/logo.png"):
    img = Image.open("Ugyfel_SOS_App/logo.png").convert("RGBA").resize((192, 192))
    img.save("native_sos/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png", "PNG")
else:
    Image.new("RGBA", (192, 192), (11, 37, 69, 255)).save("native_sos/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png", "PNG")

open("native_sos/settings.gradle", "w", encoding="utf-8").write("""pluginManagement {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories { google(); mavenCentral() }
}
rootProject.name = "CL-AquaPipe SOS"
include ':app'
""")

open("native_sos/build.gradle", "w", encoding="utf-8").write("""plugins {
    id 'com.android.application' version '8.2.2' apply false
}
""")

open("native_sos/app/build.gradle", "w", encoding="utf-8").write("""plugins { id 'com.android.application' }
android {
    namespace 'hu.claquapipe.sos'
    compileSdk 34
    defaultConfig {
        applicationId "hu.claquapipe.sos"
        minSdk 24
        targetSdk 34
        versionCode 1
        versionName "1.0"
    }
    buildTypes {
        release { minifyEnabled false }
    }
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
}
""")

open("native_sos/app/src/main/res/values/styles.xml", "w", encoding="utf-8").write("""<resources>
    <style name="AppTheme" parent="android:Theme.DeviceDefault.NoActionBar">
        <item name="android:windowBackground">#0B2545</item>
        <item name="android:statusBarColor">#0B2545</item>
        <item name="android:navigationBarColor">#0B2545</item>
    </style>
</resources>
""")

manifest_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="{NS_ANDROID}">
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
    <uses-permission android:name="android.permission.CAMERA" />
    <application
        android:label="CL-AquaPipe SOS"
        android:icon="@mipmap/ic_launcher"
        android:theme="@style/AppTheme"
        android:usesCleartextTraffic="true">
        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:configChanges="orientation|screenSize|keyboardHidden">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
"""
open("native_sos/app/src/main/AndroidManifest.xml", "w", encoding="utf-8").write(manifest_xml)

java_kod = """package hu.claquapipe.sos;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

public class MainActivity extends Activity {
    private WebView webView;
    private ValueCallback<Uri[]> filePathCallback;
    private static final int FILE_CHOOSER_CODE = 1001;
    private static final String APP_URL = "__URL__";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        webView = new WebView(this);
        webView.setBackgroundColor(0xFF0B2545);
        WebSettings s = webView.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowContentAccess(true);
        s.setMediaPlaybackRequiresUserGesture(false);

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                String url = request.getUrl().toString();
                if (url.startsWith("tel:") || url.startsWith("mailto:") || url.startsWith("https://wa.me")) {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                    return true;
                }
                view.loadUrl(url);
                return true;
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView wv, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (filePathCallback != null) filePathCallback.onReceiveValue(null);
                filePathCallback = cb;
                Intent intent = params.createIntent();
                startActivityForResult(intent, FILE_CHOOSER_CODE);
                return true;
            }
        });

        setContentView(webView);
        webView.loadUrl(APP_URL);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == FILE_CHOOSER_CODE && filePathCallback != null) {
            Uri[] results = WebChromeClient.FileChooserParams.parseResult(resultCode, data);
            filePathCallback.onReceiveValue(results);
            filePathCallback = null;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
""".replace("__URL__", APP_URL)

open("native_sos/app/src/main/java/hu/claquapipe/sos/MainActivity.java", "w", encoding="utf-8").write(java_kod)
subprocess.run(["gradle", "assembleDebug", "--no-daemon"], cwd="native_sos", check=True)
