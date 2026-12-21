package net.marvelcorp.magic;

import android.accessibilityservice.AccessibilityService;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ResolveInfo;
import android.view.KeyEvent;
import android.view.accessibility.AccessibilityEvent;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

// BACK TO MARVEL MAGIC (1.7 Scott 11/25: "Home = back to Marvel Magic, Home again = out").
// 1.8 (Scott 12/21: "when you back out of a stream, that always goes back to Marvel Magic no matter what"):
//  - ARMED from the moment Marvel Magic opens anything outside itself (a streaming app, its store page, a web page, the
//    Accessibility screen) UNTIL Marvel Magic is on screen again. No time limit: 1.7 gave up after 6 hours, so Back after a long
//    movie, a game day or a binge landed on the Fire TV home screen.
//  - While armed, the TV's home screen showing up for ANY reason (Back out of the app, the show ending, the app closing itself or
//    crashing, the TV waking up) brings Marvel Magic straight back. Home pressed inside the app comes back too.
//  - Not armed while Marvel Magic itself is on screen (MainActivity.onResume disarms), so Home there still leaves.
//  - Works only while it is switched on in Settings > Accessibility; MainActivity asks until it is (Android switches it off when
//    an app is force-stopped) and Settings > Set up this TV in Marvel Magic shows whether it is on (MMNative.backHome()).
public class BackHomeService extends AccessibilityService {
    static final Set<String> HOMES = new HashSet<>(Arrays.asList("com.amazon.tv.launcher", "com.amazon.firehomestarter", "com.amazon.tv.leanbacklauncher",
            "com.google.android.tvlauncher", "com.google.android.apps.tv.launcherx", "com.google.android.leanbacklauncher", "com.android.tv.launcher"));
    // windows that sit on top of whatever is playing (volume, notifications, system dialogs) - they never count as "the app in front"
    static final Set<String> OVERLAYS = new HashSet<>(Arrays.asList("com.android.systemui", "android", "com.amazon.tv.notificationcenter"));
    String front = "";
    boolean homeTaken = false;

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("mm", Context.MODE_PRIVATE);
    }

    static void arm(Context c) {
        prefs(c).edit().putBoolean("armed", true).putLong("armedAt", System.currentTimeMillis()).apply();
    }

    static void disarm(Context c) {
        prefs(c).edit().putBoolean("armed", false).apply();
    }

    static boolean armed(Context c) {
        return prefs(c).getBoolean("armed", false);
    }

    @Override
    protected void onServiceConnected() {
        Intent h = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME);
        ResolveInfo ri = getPackageManager().resolveActivity(h, 0);
        if (ri != null && ri.activityInfo != null && !"android".equals(ri.activityInfo.packageName)) HOMES.add(ri.activityInfo.packageName);
    }

    void comeBack() {
        disarm(this);   // once per trip out: never a loop
        startActivity(new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT));
    }

    @Override
    protected boolean onKeyEvent(KeyEvent k) {
        if (k.getKeyCode() != KeyEvent.KEYCODE_HOME) return false;
        if (k.getAction() == KeyEvent.ACTION_DOWN) {
            homeTaken = armed(this) && !front.isEmpty() && !front.equals(getPackageName()) && !HOMES.contains(front);
            return homeTaken;
        }
        if (k.getAction() != KeyEvent.ACTION_UP || !homeTaken) return false;
        homeTaken = false;
        comeBack();
        return true;
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent e) {
        if (e == null || e.getEventType() != AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED || e.getPackageName() == null) return;
        String pkg = e.getPackageName().toString();
        if (OVERLAYS.contains(pkg)) return;
        front = pkg;
        // (disarming is left to MainActivity.onResume: events come up to 200 ms late, so a late one from Marvel Magic's own window
        // could otherwise cancel the arming just after a show was opened)
        if (HOMES.contains(pkg) && armed(this)) comeBack();
    }

    @Override
    public void onInterrupt() {
    }
}
