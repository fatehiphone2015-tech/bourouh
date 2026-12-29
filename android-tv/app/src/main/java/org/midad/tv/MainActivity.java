package org.midad.tv;

import android.app.*;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.view.WindowManager;
import android.webkit.*;
import android.widget.EditText;
import java.util.Locale;

public class MainActivity extends Activity {
    private WebView web;
    private TextToSpeech tts;
    private AlertDialog dialog;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        tts = new TextToSpeech(this, s -> { if (s == TextToSpeech.SUCCESS) tts.setLanguage(new Locale("ar")); });
        web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setMediaPlaybackRequiresUserGesture(false);
        web.addJavascriptInterface(new Object() {
            @JavascriptInterface public void speak(String text) { tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "n"); }
        }, "Tv");
        web.setWebViewClient(new WebViewClient() {
            @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame()) askAddress();
            }
        });
        setContentView(web);
        String ip = getPreferences(MODE_PRIVATE).getString("ip", "");
        if (ip.isEmpty()) askAddress(); else open(ip);
    }

    private void open(String ip) { web.loadUrl("http://" + ip + ":8000/hub"); }

    private void askAddress() {
        if (dialog != null && dialog.isShowing()) return;
        EditText box = new EditText(this);
        box.setSingleLine();
        box.setText(getPreferences(MODE_PRIVATE).getString("ip", "192.168.1."));
        dialog = new AlertDialog.Builder(this).setTitle("عنوان حاسوب الإدارة").setView(box)
            .setPositiveButton("اتصال", (d, w) -> {
                String ip = box.getText().toString().trim();
                getPreferences(MODE_PRIVATE).edit().putString("ip", ip).apply();
                open(ip);
            }).show();
    }

    @Override protected void onDestroy() {
        tts.shutdown();
        super.onDestroy();
    }
}
