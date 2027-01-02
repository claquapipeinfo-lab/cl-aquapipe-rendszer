package hu.claquapipe.sos;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.webkit.GeolocationPermissions;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

public class MainActivity extends Activity {
    private WebView webView;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(new String[]{
                    Manifest.permission.ACCESS_FINE_LOCATION,
                    Manifest.permission.ACCESS_COARSE_LOCATION,
                    Manifest.permission.CAMERA
                }, 101);
            }
        }
        webView = new WebView(this);
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setGeolocationEnabled(true);
        ws.setAllowFileAccess(true);
        webView.setWebViewClient(new WebViewClient());
        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
                callback.invoke(origin, true, false);
            }
        });
        setContentView(webView);
        
        webView.addJavascriptInterface(new Object() {
            @android.webkit.JavascriptInterface
            public void saveBase64File(String base64Data, String fileName, String mimeType) {
                try {
                    String pureBase64 = base64Data.contains(",") ? base64Data.substring(base64Data.indexOf(",") + 1) : base64Data;
                    byte[] bytes = android.util.Base64.decode(pureBase64, android.util.Base64.DEFAULT);
                    java.io.File dlDir = android.os.Environment.getExternalStoragePublicDirectory(android.os.Environment.DIRECTORY_DOWNLOADS);
                    if (!dlDir.exists()) dlDir.mkdirs();
                    String safeName = (fileName == null || fileName.isEmpty()) ? "CL_AquaPipe_SOS_Dokumentum.pdf" : fileName;
                    java.io.File outFile = new java.io.File(dlDir, safeName);
                    java.io.FileOutputStream fos = new java.io.FileOutputStream(outFile);
                    fos.write(bytes);
                    fos.close();
                    runOnUiThread(() -> android.widget.Toast.makeText(MainActivity.this, "Letöltve a Letöltések mappába: " + safeName, android.widget.Toast.LENGTH_LONG).show());
                } catch (Exception e) {
                    runOnUiThread(() -> android.widget.Toast.makeText(MainActivity.this, "Letöltési hiba: " + e.getMessage(), android.widget.Toast.LENGTH_LONG).show());
                }
            }
        }, "AndroidDownloadBridge");
        webView.setDownloadListener(new android.webkit.DownloadListener() {
            @Override
            public void onDownloadStart(String url, String userAgent, String contentDisposition, String mimeType, long contentLength) {
                String fName = android.webkit.URLUtil.guessFileName(url, contentDisposition, mimeType);
                if (url.startsWith("blob:")) {
                    String js = "javascript:(function(){var xhr=new XMLHttpRequest();xhr.open('GET','" + url + "',true);xhr.responseType='blob';xhr.onload=function(){if(this.status===200){var r=new FileReader();r.readAsDataURL(this.response);r.onloadend=function(){AndroidDownloadBridge.saveBase64File(r.result,'" + fName + "','" + mimeType + "');};}};xhr.send();})();";
                    webView.evaluateJavascript(js, null);
                } else if (url.startsWith("data:")) {
                    webView.evaluateJavascript("javascript:AndroidDownloadBridge.saveBase64File('" + url + "','" + fName + "','" + mimeType + "');", null);
                }
            }
        });
        webView.loadUrl("https://cl-aquapipe-rendszer-tkkv2jtuxharesf9erejjj.streamlit.app/");
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) webView.goBack();
        else super.onBackPressed();
    }
}
