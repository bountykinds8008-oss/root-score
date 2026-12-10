package jp.root.oddsnosa;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

public class MainActivity extends Activity {
    private static final String START = "https://www.boatrace.jp/owpc/pc/race/index";
    // 画面の中身はここから毎回最新版を読み込む（アプリを入れ直さなくても改良が反映される）
    private static final String REMOTE = "https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/odds-app/web/odds.js";
    private WebView web;
    private volatile String script = null;
    private volatile boolean pageReady = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().setStatusBarColor(Color.parseColor("#0B0F14"));
        getWindow().setNavigationBarColor(Color.parseColor("#0B0F14"));

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0B0F14"));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.addJavascriptInterface(new Bridge(), "Android");
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageFinished(WebView view, String url) {
                if (url != null && url.startsWith("https://www.boatrace.jp/")) {
                    pageReady = true;
                    inject();
                }
            }
        });
        setContentView(web);

        new Thread(() -> {
            String js = fetchRemote();
            if (js == null) js = readFile();
            if (js == null) js = readAsset("odds.js");
            script = js;
            runOnUiThread(this::inject);
        }).start();

        web.loadUrl(START);
    }

    private void inject() {
        if (pageReady && script != null && web != null) web.evaluateJavascript(script, null);
    }

    private String fetchRemote() {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(REMOTE + "?t=" + (System.currentTimeMillis() / 60000)).openConnection();
            c.setConnectTimeout(5000);
            c.setReadTimeout(6000);
            c.setUseCaches(false);
            if (c.getResponseCode() != 200) return null;
            String js = readAll(c.getInputStream());
            if (js.length() < 1000 || !js.contains("__ogr")) return null;
            try (FileOutputStream out = new FileOutputStream(new File(getFilesDir(), "odds.js"))) {
                out.write(js.getBytes("UTF-8"));
            }
            return js;
        } catch (Exception e) {
            return null;
        }
    }

    private String readFile() {
        try (InputStream in = new java.io.FileInputStream(new File(getFilesDir(), "odds.js"))) {
            return readAll(in);
        } catch (Exception e) {
            return null;
        }
    }

    private String readAsset(String name) {
        try (InputStream in = getAssets().open(name)) {
            return readAll(in);
        } catch (Exception e) {
            return "";
        }
    }

    private static String readAll(InputStream in) throws java.io.IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int n;
        while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
        return out.toString("UTF-8");
    }

    class Bridge {
        @JavascriptInterface
        public void share(String text) {
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_SEND);
                i.setType("text/plain");
                i.putExtra(Intent.EXTRA_TEXT, text);
                startActivity(Intent.createChooser(i, "送る"));
            });
        }
    }

    @Override
    protected void onDestroy() {
        if (web != null) web.destroy();
        super.onDestroy();
    }
}
