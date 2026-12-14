package jp.root.king;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.view.View;
import android.widget.Toast;
import android.graphics.PixelFormat;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.view.Gravity;
import android.view.MotionEvent;
import android.widget.LinearLayout;
import android.widget.TextView;
import org.json.JSONObject;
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
    private static final String REMOTE = "https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/king-app/web/king.js";
    // テレボート（スマホ版）。ログインと最後の「投票」はTakuさんが自分で押す
    // テレボートはChromeで開く（アプリ内の画面からはログインできないため）
    private static final String TB_START = "https://spweb.brtb.jp/";
    private View bubble;
    private final Handler handler = new Handler(Looper.getMainLooper());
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
            if (js == null) js = readAsset("king.js");
            script = js;
            runOnUiThread(this::inject);
        }).start();

        web.loadUrl(START);
    }

    private void inject() {
        if (pageReady && script != null && web != null) web.evaluateJavascript(script, null);
    }

    private boolean canOverlay() {
        return Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(this);
    }

    // テレボートを開く。Chrome → ふつうのブラウザ → 選ぶ画面 の順に試す。どれもダメなら知らせる
    private void openChrome() {
        Uri u = Uri.parse(TB_START);
        Intent i = new Intent(Intent.ACTION_VIEW, u);
        i.addCategory(Intent.CATEGORY_BROWSABLE);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try { i.setPackage("com.android.chrome"); startActivity(i); return; } catch (Throwable ignored) {}
        try { i.setPackage(null); startActivity(i); return; } catch (Throwable ignored) {}
        try { startActivity(Intent.createChooser(new Intent(Intent.ACTION_VIEW, u), "テレボートを開く")); return; } catch (Throwable ignored) {}
        Toast.makeText(this, "テレボートを開けませんでした。Chromeで spweb.brtb.jp を開いてください", Toast.LENGTH_LONG).show();
    }

    // テレボートは必ず先に開く。吹き出しはそのあと（許可がなければ知らせるだけ。設定画面には飛ばない）
    private void openTeleboat(String json) {
        Toast.makeText(this, "テレボートを開きます", Toast.LENGTH_SHORT).show();
        openChrome();
        if (json == null || json.length() <= 2) return;
        try {
            if (canOverlay()) { handler.postDelayed(() -> showBubble(json), 600); return; }
            android.content.SharedPreferences sp = getSharedPreferences("king", MODE_PRIVATE);
            if (!sp.getBoolean("askedOverlay2", false)) {
                sp.edit().putBoolean("askedOverlay2", true).apply();
                Toast.makeText(this, "買い目の吹き出しを出すには、設定で「他のアプリの上に重ねて表示」をオンにしてください", Toast.LENGTH_LONG).show();
            }
        } catch (Throwable ignored) {}
    }

    private void removeBubble() {
        if (bubble != null) {
            try { ((WindowManager) getSystemService(WINDOW_SERVICE)).removeView(bubble); } catch (Exception ignored) {}
            bubble = null;
        }
        handler.removeCallbacksAndMessages(null);
    }

    // テレボートの上に重ねる買い目の吹き出し（押すと消える・上下に動かせる）
    private void showBubble(String json) {
        removeBubble();
        try {
            JSONObject b = new JSONObject(json);
            final String head = b.optString("venue") + " " + b.optInt("rno") + "R　" + b.optString("type");
            final String combo = b.optString("combo").replace("-", " → ");
            final String sub = b.optInt("amount", 100) + "円 ・ " + b.optString("odds") + "倍";
            final long dl = b.optLong("dl", 0);
            LinearLayout box = new LinearLayout(this);
            box.setOrientation(LinearLayout.VERTICAL);
            box.setPadding(dp(14), dp(8), dp(14), dp(8));
            GradientDrawable bg = new GradientDrawable();
            bg.setColor(Color.parseColor("#EE0B0F14"));
            bg.setStroke(dp(2), Color.parseColor("#3DDC97"));
            bg.setCornerRadius(dp(14));
            box.setBackground(bg);
            TextView t1 = tv(head, 14, "#E8EDF2");
            TextView t2 = tv(combo, 30, "#3DDC97");
            t2.setTypeface(Typeface.DEFAULT_BOLD);
            TextView t3 = tv(sub, 13, "#8A97A6");
            TextView t4 = tv("", 15, "#FFB547");
            t4.setTypeface(Typeface.DEFAULT_BOLD);
            TextView t5 = tv("押すと消えます・上下に動かせます", 10, "#8A97A6");
            box.addView(t1);
            org.json.JSONArray lines = b.optJSONArray("lines");
            if (lines != null && lines.length() > 0) {
                // 1レース分の買い目を入力する順に並べる。入れ終わった行を押すと✓が付く
                for (int i = 0; i < lines.length(); i++) {
                    final String text = (i + 1) + ". " + lines.optString(i);
                    final TextView line = tv(text, 19, "#3DDC97");
                    line.setTypeface(Typeface.DEFAULT_BOLD);
                    line.setPadding(0, dp(3), 0, dp(3));
                    line.setOnClickListener(v -> {
                        boolean done = (line.getPaintFlags() & android.graphics.Paint.STRIKE_THRU_TEXT_FLAG) != 0;
                        if (done) {
                            line.setPaintFlags(line.getPaintFlags() & ~android.graphics.Paint.STRIKE_THRU_TEXT_FLAG);
                            line.setTextColor(Color.parseColor("#3DDC97")); line.setText(text);
                        } else {
                            line.setPaintFlags(line.getPaintFlags() | android.graphics.Paint.STRIKE_THRU_TEXT_FLAG);
                            line.setTextColor(Color.parseColor("#5B6673")); line.setText("✓ " + text);
                        }
                    });
                    box.addView(line);
                }
                t5.setText("入れた行を押すと✓・枠を押すと消えます・上下に動かせます");
            } else {
                box.addView(t2); box.addView(t3);
                String extra = b.optString("extra", "");
                if (extra.length() > 0) box.addView(tv(extra, 13, "#FFB547"));
            }
            box.addView(t4); box.addView(t5);
            int type = Build.VERSION.SDK_INT >= 26 ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY : WindowManager.LayoutParams.TYPE_PHONE;
            final WindowManager.LayoutParams lp = new WindowManager.LayoutParams(
                WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.WRAP_CONTENT, type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT);
            lp.gravity = Gravity.TOP | Gravity.END;
            lp.x = dp(8); lp.y = dp(90);
            final WindowManager wm = (WindowManager) getSystemService(WINDOW_SERVICE);
            box.setOnTouchListener(new View.OnTouchListener() {
                float sy; int oy; boolean moved;
                @Override public boolean onTouch(View v, MotionEvent e) {
                    switch (e.getAction()) {
                        case MotionEvent.ACTION_DOWN: sy = e.getRawY(); oy = lp.y; moved = false; return true;
                        case MotionEvent.ACTION_MOVE:
                            int dy = (int) (e.getRawY() - sy);
                            if (Math.abs(dy) > dp(6)) moved = true;
                            lp.y = Math.max(0, oy + dy);
                            try { wm.updateViewLayout(v, lp); } catch (Exception ignored) {}
                            return true;
                        case MotionEvent.ACTION_UP: if (!moved) removeBubble(); return true;
                    }
                    return false;
                }
            });
            wm.addView(box, lp);
            bubble = box;
            handler.post(new Runnable() {
                @Override public void run() {
                    if (bubble == null) return;
                    if (dl > 0) {
                        long left = (dl - System.currentTimeMillis()) / 1000;
                        if (left < -60) { removeBubble(); return; }
                        t4.setText(left > 0 ? String.format("締切まで %d:%02d", left / 60, left % 60) : "締切");
                    }
                    handler.postDelayed(this, 1000);
                }
            });
        } catch (Exception e) {
            Toast.makeText(this, "吹き出しを出せませんでした", Toast.LENGTH_SHORT).show();
        }
    }

    private TextView tv(String text, int sp, String color) {
        TextView t = new TextView(this);
        t.setText(text); t.setTextSize(sp); t.setTextColor(Color.parseColor(color));
        return t;
    }

    private int dp(int v) { return Math.round(v * getResources().getDisplayMetrics().density); }

    private String fetchRemote() {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(REMOTE + "?t=" + (System.currentTimeMillis() / 60000)).openConnection();
            c.setConnectTimeout(5000);
            c.setReadTimeout(6000);
            c.setUseCaches(false);
            if (c.getResponseCode() != 200) return null;
            String js = readAll(c.getInputStream());
            if (js.length() < 1000 || !js.contains("__king")) return null;
            try (FileOutputStream out = new FileOutputStream(new File(getFilesDir(), "king.js"))) {
                out.write(js.getBytes("UTF-8"));
            }
            return js;
        } catch (Exception e) {
            return null;
        }
    }

    private String readFile() {
        try (InputStream in = new java.io.FileInputStream(new File(getFilesDir(), "king.js"))) {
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
        // KING競艇：中に入れるオッズの差・SLITのプログラムの予備（ネットから取れないとき用）
        @JavascriptInterface public String asset(String name) { return readAsset(name); }
        @JavascriptInterface public boolean hasTeleboat() { return true; }
        @JavascriptInterface public void openTeleboat(String json) { runOnUiThread(() -> { try { MainActivity.this.openTeleboat(json); } catch (Throwable e) { openChrome(); } }); }
        @JavascriptInterface public void closeBubble() { runOnUiThread(() -> removeBubble()); }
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
        removeBubble();
        super.onDestroy();
    }
}
