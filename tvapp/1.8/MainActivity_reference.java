package net.marvelcorp.magic;

// COMPILE-CHECK RECONSTRUCTION of TV app 1.7 (decompiled from tv.apk) with the 1.8 changes applied - every 1.8 change is marked
// "1.8". The real source on the PC has the store/sideload flavor logic that the decompiler cannot see (it was folded into
// constants), so apply the marked changes there; do not copy this file over it.

import android.app.Activity;
import android.app.ActivityManager;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ActivityInfo;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.KeyEvent;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class MainActivity extends Activity {
    static final String APK_URL = "https://smarvel1963-ops.github.io/marvelmagic/tv.apk";
    static final String HOME_URL = "https://smarvel1963-ops.github.io/marvelmagic/?tv=1";
    static final String HOST = "smarvel1963-ops.github.io";
    static final String VERSION_URL = "https://smarvel1963-ops.github.io/marvelmagic/tv_version.json";
    static final Map<String, String[]> APPS = new HashMap<>();
    static final Map<String, String[]> LABELS = new HashMap<>();
    static final long ASK_EVERY = 2 * 3600 * 1000L;   // 1.8: was 20 hours - ask again within the evening if still off
    WebView web;
    boolean updateAsked = false;
    boolean waitingForPermission = false;
    boolean backHomeAsking = false;   // 1.8: the "Come back" dialog is up
    long lastCheck = 0;
    int lastTrim = 0;

    static {
        APPS.put("Netflix", new String[]{"com.netflix.ninja", "com.netflix.mediaclient"});
        APPS.put("Prime Video", new String[]{"com.amazon.firebat", "com.amazon.avod", "com.amazon.amazonvideo.livingroom", "com.amazon.avod.thirdpartyclient"});
        LABELS.put("Netflix", new String[]{"netflix"});
        LABELS.put("Prime Video", new String[]{"prime video", "amazon prime video", "amazon video"});
        // (the rest of APPS / LABELS unchanged from 1.7)
    }

    Intent findByLabel(String svc) {
        String[] keys = LABELS.get(svc == null ? "" : svc);
        if (keys == null && svc != null && svc.trim().length() > 2) keys = new String[]{svc.toLowerCase().trim()};
        if (keys == null) return null;
        PackageManager pm = getPackageManager();
        for (String cat : new String[]{"android.intent.category.LEANBACK_LAUNCHER", Intent.CATEGORY_LAUNCHER}) {
            List<ResolveInfo> l = pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(cat), 0);
            for (String k : keys) for (ResolveInfo ri : l) {
                String label = String.valueOf(ri.loadLabel(pm)).toLowerCase().trim();
                if ((label.equals(k) || label.startsWith(k + " ")) && !ri.activityInfo.packageName.equals(getPackageName()))
                    return new Intent(Intent.ACTION_MAIN).addCategory(cat).setClassName(ri.activityInfo.packageName, ri.activityInfo.name).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            }
        }
        return null;
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(1152);
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setUserAgentString(s.getUserAgentString() + " MarvelMagicTV/1.0");
        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, true);
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                String h = u.getHost() == null ? "" : u.getHost();
                if (h.equals(HOST) || h.endsWith("firebaseapp.com") || h.endsWith("googleapis.com") || h.endsWith("gstatic.com")) return false;
                launch(u.toString(), "");
                return true;
            }
        });
        web.addJavascriptInterface(new Bridge(), "MMNative");
        web.setFocusable(true);
        web.setFocusableInTouchMode(true);
        setContentView(web);
        web.loadUrl(HOME_URL);
        web.requestFocus(130);
        checkUpdate();
        web.postDelayed(this::askBackHome, 4000L);
    }

    boolean backHomeOn() {
        String on = Settings.Secure.getString(getContentResolver(), Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES);
        return on != null && on.toLowerCase().contains((getPackageName() + "/").toLowerCase());
    }

    // 1.8: asked at start AND each time Marvel Magic comes back while the switch is off (Android turns it off when the app is
    // force-stopped), at most every 2 hours; Settings > Set up this TV in Marvel Magic shows it and has a Turn on button any time.
    void askBackHome() {
        if (isFinishing() || updateAsked || backHomeAsking || backHomeOn()) return;
        SharedPreferences p = BackHomeService.prefs(this);
        if (System.currentTimeMillis() - p.getLong("askedBackHome", 0L) < ASK_EVERY) return;
        p.edit().putLong("askedBackHome", System.currentTimeMillis()).apply();
        backHomeAsking = true;
        new AlertDialog.Builder(this).setTitle("Come back to Marvel Magic")
                .setMessage("So backing out of Netflix, Prime Video or any show - or pressing Home - always brings you back here instead of the Fire TV home screen (press Home again here to leave), turn on Marvel Magic once:\n\nOn the next screen pick Marvel Magic, turn it ON, then press Back.")
                .setPositiveButton("Set it up", (d, w) -> openBackHomeSettings())
                .setNegativeButton("Not now", null)
                .setOnDismissListener(d -> backHomeAsking = false)
                .show();
    }

    // 1.8: also used by MMNative.setupBackHome(); armed, so Home from the Settings screen comes back here
    void openBackHomeSettings() {
        try {
            startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS));
            BackHomeService.arm(this);
        } catch (ActivityNotFoundException e) {
            toast("Open Settings > Accessibility > Marvel Magic");
        }
    }

    void checkUpdate() {
        checkUpdate(false);
    }

    void checkUpdate(final boolean byHand) {
        if (updateAsked && !byHand) return;
        lastCheck = System.currentTimeMillis();
        if (byHand) updateAsked = false;
        new Thread(() -> {
            try {
                String j = read(VERSION_URL + "?t=" + System.currentTimeMillis());
                Matcher m = Pattern.compile("\"code\"\\s*:\\s*(\\d+)").matcher(j);
                Matcher n = Pattern.compile("\"name\"\\s*:\\s*\"([^\"]*)\"").matcher(j);
                if (!m.find()) return;
                int code = Integer.parseInt(m.group(1));
                final String name = n.find() ? n.group(1) : "";
                if (code <= BuildConfig.VERSION_CODE) {
                    if (byHand) runOnUiThread(() -> toast("Marvel Magic is up to date (" + BuildConfig.VERSION_NAME + ")."));
                    return;
                }
                runOnUiThread(() -> offerUpdate(name));
            } catch (Exception e) {
                if (byHand) runOnUiThread(() -> toast("Could not check for an update. Try again later."));
            }
        }).start();
    }

    void offerUpdate(String name) {
        if (updateAsked || isFinishing()) return;
        updateAsked = true;
        new AlertDialog.Builder(this).setTitle("Marvel Magic update")
                .setMessage("A new version of Marvel Magic" + (name.isEmpty() ? "" : " (" + name + ")") + " is ready. Your setup stays the same.")
                .setPositiveButton("Update now", (d, w) -> downloadUpdate())
                .setNegativeButton("Later", null).show();
    }

    void downloadUpdate() {
        toast("Getting the update...");
        new Thread(() -> {
            File f = new File(getFilesDir(), "update.apk");
            try {
                HttpURLConnection c = (HttpURLConnection) new URL(APK_URL + "?t=" + System.currentTimeMillis()).openConnection();
                c.setConnectTimeout(15000);
                c.setReadTimeout(30000);
                try (InputStream in = c.getInputStream(); FileOutputStream out = new FileOutputStream(f)) {
                    byte[] buf = new byte[16384];
                    int r;
                    while ((r = in.read(buf)) > 0) out.write(buf, 0, r);
                }
                runOnUiThread(this::installUpdate);
            } catch (Exception e) {
                runOnUiThread(() -> toast("Could not get the update. Try again later."));
            }
        }).start();
    }

    void installUpdate() {
        if (Build.VERSION.SDK_INT >= 26 && !getPackageManager().canRequestPackageInstalls()) {
            waitingForPermission = true;
            toast("Turn ON for Marvel Magic, then press Back");
            try {
                startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + getPackageName())));
            } catch (ActivityNotFoundException e) {
                startActivity(new Intent(Settings.ACTION_SECURITY_SETTINGS));
            }
            return;
        }
        Intent i = new Intent(Intent.ACTION_VIEW).setDataAndType(Uri.parse("content://" + ApkProvider.AUTH + "/update.apk"), "application/vnd.android.package-archive")
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            startActivity(i);
        } catch (ActivityNotFoundException e) {
            toast("Could not open the installer.");
        }
    }

    static String read(String u) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(u).openConnection();
        c.setConnectTimeout(10000);
        c.setReadTimeout(10000);
        try (InputStream in = c.getInputStream()) {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] b = new byte[4096];
            int r;
            while ((r = in.read(b)) > 0) o.write(b, 0, r);
            return o.toString("UTF-8");
        }
    }

    class Bridge {
        @JavascriptInterface
        public void open(final String url, final String svc) {
            runOnUiThread(() -> launch(url, svc));
        }

        @JavascriptInterface
        public String platform() {
            return isFireTv() ? "firetv" : "androidtv";
        }

        @JavascriptInterface
        public boolean has(String svc) {
            return installedPackage(svc) != null || findByLabel(svc) != null;
        }

        @JavascriptInterface
        public String version() {
            return BuildConfig.VERSION_NAME;
        }

        @JavascriptInterface
        public boolean store() {
            return !BuildConfig.SELF_UPDATE;   // (compile-check stand-in: keep the real 1.7 line)
        }

        @JavascriptInterface
        public void checkUpdate() {
            runOnUiThread(() -> MainActivity.this.checkUpdate(true));
        }

        // 1.8: Settings > Set up this TV shows whether "Back to Marvel Magic" is on, and its Turn on button opens the switch
        @JavascriptInterface
        public boolean backHome() {
            return backHomeOn();
        }

        @JavascriptInterface
        public void setupBackHome() {
            runOnUiThread(MainActivity.this::openBackHomeSettings);
        }

        @JavascriptInterface
        public String memory() {
            try {
                ActivityManager am = (ActivityManager) getSystemService(ACTIVITY_SERVICE);
                ActivityManager.MemoryInfo mi = new ActivityManager.MemoryInfo();
                am.getMemoryInfo(mi);
                return "{\"avail\":" + (mi.availMem >> 20) + ",\"total\":" + (mi.totalMem >> 20) + ",\"threshold\":" + (mi.threshold >> 20)
                        + ",\"low\":" + mi.lowMemory + ",\"lowRam\":" + am.isLowRamDevice() + ",\"trim\":" + lastTrim + "}";
            } catch (Exception e) {
                return "{}";
            }
        }
    }

    @Override
    public void onTrimMemory(int level) {
        super.onTrimMemory(level);
        if (level < 10 || level == 20) return;
        lastTrim = level;
        if (web != null) web.evaluateJavascript("window.mmLowMemory && mmLowMemory(" + level + ")", null);
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (web != null) {
            web.onPause();
            web.pauseTimers();
        }
    }

    boolean isFireTv() {
        return getPackageManager().hasSystemFeature("amazon.hardware.fire_tv");
    }

    String installedPackage(String svc) {
        String[] pk = APPS.get(svc == null ? "" : svc);
        if (pk == null) return null;
        PackageManager pm = getPackageManager();
        for (String p : pk) {
            try {
                pm.getPackageInfo(p, 0);
                return p;
            } catch (PackageManager.NameNotFoundException e) {
                // next
            }
        }
        return null;
    }

    // 1.8: every way out of Marvel Magic arms "Come back" - the streaming app, its store page, a store search, a web page.
    // Armed only once the other screen really opened (startActivity did not throw), so Home inside Marvel Magic still leaves.
    boolean go(Intent i) {
        try {
            startActivity(i);
            BackHomeService.arm(this);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    void launch(String url, String svc) {
        PackageManager pm = getPackageManager();
        String pkg = installedPackage(svc);
        Intent byName = findByLabel(svc);
        if (pkg == null && byName != null && byName.getComponent() != null) pkg = byName.getComponent().getPackageName();
        if (pkg != null) {
            List<Intent> tries = new ArrayList<>();
            boolean deep = url != null && url.startsWith("http") && Uri.parse(url).getPath() != null && Uri.parse(url).getPath().length() > 1;
            if (deep) tries.add(new Intent(Intent.ACTION_VIEW, Uri.parse(url)).setPackage(pkg));
            Intent lb = pm.getLeanbackLaunchIntentForPackage(pkg);
            if (lb != null) tries.add(lb);
            Intent li = pm.getLaunchIntentForPackage(pkg);
            if (li != null) tries.add(li);
            if (byName != null) tries.add(byName);
            try {
                PackageInfo pi = pm.getPackageInfo(pkg, PackageManager.GET_ACTIVITIES);
                if (pi.activities != null) for (ActivityInfo a : pi.activities)
                    if (a.exported && a.permission == null && a.name.matches("(?i).*(home|launch|main|splash|start|deeplink|routing).*"))
                        tries.add(new Intent(Intent.ACTION_MAIN).setClassName(pkg, a.name));
            } catch (Exception e) {
                // keep the others
            }
            for (Intent t : tries) if (go(t.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))) return;
            showFound(svc, "It is on this TV (" + pkg + ") but would not open.");
            return;
        }
        if (svc != null && !svc.isEmpty() && !foundLike(svc).isEmpty()) {
            showFound(svc, "Not found under its usual name.");
            return;
        }
        String[] pk = APPS.get(svc == null ? "" : svc);
        if (pk != null && pk.length > 0) {
            String store = (isFireTv() ? "amzn://apps/android?p=" : "market://details?id=") + pk[0];
            if (go(new Intent(Intent.ACTION_VIEW, Uri.parse(store)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))) {   // 1.8: go() arms
                toast("Get " + svc + ", sign in, then come back to Marvel Magic");
                return;
            }
        }
        if (svc != null && svc.trim().length() > 2) {
            String q = Uri.encode(svc.replaceAll("^Sling (Orange|Blue)$", "Sling TV").replace("Hulu + Live TV", "Hulu"));
            String find = isFireTv() ? "amzn://apps/android?s=" + q : "market://search?q=" + q + "&c=apps";
            if (go(new Intent(Intent.ACTION_VIEW, Uri.parse(find)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))) {   // 1.8: go() arms
                toast("Get " + svc + ", sign in, then come back to Marvel Magic");
                return;
            }
        }
        if (!go(new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)))   // 1.8: go() arms
            toast("Open " + ((svc == null || svc.isEmpty()) ? "that app" : svc) + " from the TV's home screen");
    }

    String foundLike(String svc) {
        String w = svc.toLowerCase().replace("+", "").replace("video", "").trim().split(" ")[0];
        if (w.length() < 3) return "";
        StringBuilder b = new StringBuilder();
        PackageManager pm = getPackageManager();
        for (ApplicationInfo a : pm.getInstalledApplications(0)) {
            String label = String.valueOf(pm.getApplicationLabel(a));
            String hay = (label + " " + a.packageName).toLowerCase();
            if (hay.contains(w) || (svc.startsWith("Prime") && (hay.contains("avod") || hay.contains("firebat") || hay.contains("amazon video"))))
                b.append(label).append("  (").append(a.packageName).append(")\n");
        }
        return b.toString();
    }

    void showFound(String svc, String why) {
        String list = foundLike(svc);
        new AlertDialog.Builder(this).setTitle("Couldn't open " + svc)
                .setMessage(why + "\n\nOpen " + svc + " from the Fire TV home screen for now.\n\nFound on this TV:\n" + (list.isEmpty() ? "nothing matching" : list))
                .setPositiveButton("OK", null).show();
    }

    void toast(String t) {
        Toast.makeText(this, t, Toast.LENGTH_LONG).show();
    }

    @Override
    protected void onResume() {
        super.onResume();
        BackHomeService.disarm(this);
        if (waitingForPermission) {
            waitingForPermission = false;
            if (Build.VERSION.SDK_INT < 26 || getPackageManager().canRequestPackageInstalls()) installUpdate();
        }
        if (web != null) {
            web.resumeTimers();
            web.onResume();
            web.evaluateJavascript("window.mmResume && mmResume()", null);
            web.evaluateJavascript("window.cameBack && cameBack()", null);
            web.postDelayed(this::askBackHome, 1500L);   // 1.8: still off (or switched off by a force stop)? ask again
        }
        if (System.currentTimeMillis() - lastCheck > 10800000) {
            updateAsked = false;
            checkUpdate();
        }
    }

    @Override
    public boolean onKeyDown(int code, KeyEvent e) {
        if (code == KeyEvent.KEYCODE_BACK) {
            web.evaluateJavascript("(window.mmBack ? mmBack() : false)", v -> {
                if (!"true".equals(v)) finish();
            });
            return true;
        }
        return super.onKeyDown(code, e);
    }
}
