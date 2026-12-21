# Fire TV app 1.8: Back from any show always comes back to Marvel Magic

Scott 12/21: "when you back out of a stream, that always goes back to Marvel Magic no matter what."

The web side is ready (Settings › Set up this TV shows the switch and a Turn on button once the TV has 1.8; with 1.7 it shows the steps). **This part has to be built on the PC**: the TV app's
source and its signing key (the PC's Android debug key, made 11/14) are only there, and an APK signed with any other key can't update
the TVs in place. Hand this folder to Claude on the PC: "apply tvapp/1.8/README.md to the TV app".

## What was wrong in 1.7 (read from the published tv.apk)

| Gap | Result on the TV |
|---|---|
| `arm()` set `armedUntil` = now + **6 hours** | Back after a long movie, a game day or a binge went to the Fire TV home |
| Store page, store search and web pages opened with plain `startActivity`, never armed | Back from "Get the app" or a web page went to the Fire TV home |
| The switch (Settings > Accessibility > Marvel Magic) asked about **once per 20 hours**, "Not now" | Many TVs never had it on, a new TV starts with it off |
| Android **turns the switch off when an app is force-stopped** - and our own update steps say "Force stop" | Silently off after an update, nothing said so |

## Changes (all marked `1.8` in the files here)

1. **`BackHomeService.java`** - replace the whole file with `BackHomeService.java` from this folder (it has no flavor logic).
   - Armed is a plain `armed` flag, no time limit: armed from opening anything outside Marvel Magic until Marvel Magic is on screen
     again (`MainActivity.onResume` still disarms; the service disarms when it brings us back, so never a loop).
   - The TV's home screen showing up for any reason while armed brings Marvel Magic back (Back, show ended, app closed or crashed,
     TV woke up); Home inside an app comes back; Home again inside Marvel Magic leaves (unchanged).
   - Volume/notification/system windows (`com.android.systemui`, `android`, `com.amazon.tv.notificationcenter`) never count as the
     app in front.
2. **`MainActivity.java`** - apply these to the real file (`MainActivity_reference.java` is the decompiled 1.7 with them applied,
   compile-checked against Android 14; **don't copy it over the real file**, the store/sideload flavor logic is not in it):
   - add `boolean go(Intent i)`: `startActivity(i)`, then `BackHomeService.arm(this)`, return true; false on any exception.
   - `launch()`: every `startActivity` that leaves the app goes through `go()` - the app tries, the store page (`amzn://apps/android?p=`
     / `market://details?id=`), the store search, and the last-resort `ACTION_VIEW` of the url.
   - `askBackHome()`: every 2 hours instead of 20 (`ASK_EVERY`), skip while its own dialog is up (`backHomeAsking`), and also call it
     from `onResume()` (`web.postDelayed(this::askBackHome, 1500L)`) so a TV whose switch was turned off is asked again. New text:
     "So backing out of Netflix, Prime Video or any show - or pressing Home - always brings you back here instead of the Fire TV home
     screen (press Home again here to leave), turn on Marvel Magic once: ..."
   - `openBackHomeSettings()`: opens `Settings.ACTION_ACCESSIBILITY_SETTINGS` and arms (the "Set it up" button uses it).
   - Bridge (`MMNative`): `@JavascriptInterface boolean backHome()` -> `backHomeOn()`; `@JavascriptInterface void setupBackHome()` ->
     `runOnUiThread(this::openBackHomeSettings)`. The web page (js/guide.js `backHomeLine`) uses these when they exist.
3. `build.gradle`: `versionCode 12`, `versionName "1.8"` (both flavors).

## Publish (side-loaded app)

1. Build the side-load flavor with the same key as 1.7 (the PC's debug key), copy it to `marvelmagic\tv.apk`.
2. `tv_version.json` -> `{"code": 12, "name": "1.8"}` - **only together with the new tv.apk**, or TVs offer an update that installs
   1.7 again.
3. Push. TVs offer "Update now" within 3 hours of opening (or Settings > TV App > Check for update).
4. After the update the switch stays on. Settings › Set up this TV › "Back to Marvel Magic" shows it; the TV asks if it is off.

The Amazon Appstore flavor gets the same change in its next store submission.

## Check on a Fire TV

- Open a show from Marvel Magic, press Back until the app closes: Marvel Magic, not the Fire TV home.
- Same after leaving it playing over 6 hours (or: open a show, wait, Back).
- Press Watch on a service that isn't installed -> store page -> Back: Marvel Magic.
- Home inside Netflix -> Marvel Magic; Home again -> Fire TV home, and it stays there.
- Settings > Applications > Marvel Magic > Force stop, open Marvel Magic: it asks to turn the switch on again.
