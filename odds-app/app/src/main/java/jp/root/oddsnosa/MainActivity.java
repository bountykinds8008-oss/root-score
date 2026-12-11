package jp.root.oddsnosa;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.Toast;
import java.util.ArrayList;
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
    // テレボート（スマホ版）。ログインと最後の「投票」はTakuさんが自分で押す
    private static final String TB_START = "https://spweb.brtb.jp/";
    private static final String TB_REMOTE = "https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/odds-app/web/tb.js";
    private WebView tb;
    private boolean tbLoaded = false;
    private volatile String tbScript = null;
    private volatile String bet = "";
    private final ArrayList<String> snaps = new ArrayList<>();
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
        tb = new WebView(this);
        WebSettings t = tb.getSettings();
        t.setJavaScriptEnabled(true);
        t.setDomStorageEnabled(true);
        tb.addJavascriptInterface(new Bridge(), "Android");
        tb.setWebChromeClient(new WebChromeClient());
        tb.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageFinished(WebView view, String url) {
                if (tbScript != null) tb.evaluateJavascript(tbScript, null);
            }
        });
        tb.setVisibility(View.GONE);
        FrameLayout root = new FrameLayout(this);
        root.addView(web);
        root.addView(tb);
        setContentView(root);
        new Thread(() -> {
            String js = fetch(TB_REMOTE, "__tbx");
            if (js == null) js = readAsset("tb.js");
            tbScript = js;
        }).start();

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

    private String fetch(String u, String mark) {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(u + "?t=" + (System.currentTimeMillis() / 60000)).openConnection();
            c.setConnectTimeout(5000);
            c.setReadTimeout(6000);
            c.setUseCaches(false);
            if (c.getResponseCode() != 200) return null;
            String js = readAll(c.getInputStream());
            return js.contains(mark) ? js : null;
        } catch (Exception e) {
            return null;
        }
    }

    private void showTb(boolean on) {
        if (on) {
            if (!tbLoaded) { tbLoaded = true; tb.loadUrl(TB_START); }
            else if (tbScript != null) tb.evaluateJavascript(tbScript, null);
            tb.setVisibility(View.VISIBLE);
        } else {
            tb.setVisibility(View.GONE);
        }
    }

    @Override
    public void onBackPressed() {
        if (tb != null && tb.getVisibility() == View.VISIBLE) {
            if (tb.canGoBack()) tb.goBack(); else showTb(false);
            return;
        }
        super.onBackPressed();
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
        @JavascriptInterface public void showTeleboat() { runOnUiThread(() -> showTb(true)); }
        @JavascriptInterface public void showApp() { runOnUiThread(() -> showTb(false)); }
        @JavascriptInterface public boolean hasTeleboat() { return true; }
        @JavascriptInterface public void setBet(String json) { bet = json == null ? "" : json; }
        @JavascriptInterface public String getBet() { return bet; }
        @JavascriptInterface public void copy(String text) {
            runOnUiThread(() -> {
                ClipboardManager cm = (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
                cm.setPrimaryClip(ClipData.newPlainText("tb", text));
                Toast.makeText(MainActivity.this, "コピーしました。Claudeのチャットに貼り付けてください", Toast.LENGTH_LONG).show();
            });
        }
        @JavascriptInterface public int addSnap(String text) {
            synchronized (snaps) { if (snaps.size() < 60) snaps.add(text); return snaps.size(); }
        }
        @JavascriptInterface public int snapCount() { synchronized (snaps) { return snaps.size(); } }
        @JavascriptInterface public String allSnaps() { synchronized (snaps) { return String.join("\n\n=====\n\n", snaps); } }
        @JavascriptInterface public void clearSnaps() { synchronized (snaps) { snaps.clear(); } }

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
        if (tb != null) tb.destroy();
        super.onDestroy();
    }
}
