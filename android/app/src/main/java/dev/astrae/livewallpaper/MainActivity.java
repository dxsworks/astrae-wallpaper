package dev.astrae.livewallpaper;

import android.app.Activity;
import android.app.WallpaperManager;
import android.content.ActivityNotFoundException;
import android.content.ComponentName;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageInstaller;
import android.app.PendingIntent;
import android.os.Build;
import android.provider.Settings;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.Gravity;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/**
 * The app's one screen: load a composition file (.zip from the site: manifest.json + PNGs) and set the live wallpaper.
 * Opening a .zip with this app (file manager, browser downloads) loads it too.
 */
public class MainActivity extends Activity {
    static final int PICK = 1;
    static final long MAX_BYTES = 200L << 20;     // a composition is at most a few tens of MB; refuse anything far bigger
    static final String SITE = "https://astrae-wallpaper.pages.dev/android/";   // version.json and the APK (tools/build_apk.py)
    static final String INSTALLED = "dev.astrae.livewallpaper.INSTALLED";
    Button update;              // shown when the site has a newer version
    TextView state;
    LinearLayout previews;      // the loaded composition as pictures: the lock screen at rest, and the home screen if it has its own
    float dp;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        dp = getResources().getDisplayMetrics().density;
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER_HORIZONTAL);
        root.setPadding(Math.round(24 * dp), Math.round(48 * dp), Math.round(24 * dp), Math.round(24 * dp));
        root.setBackgroundColor(Color.rgb(15, 19, 32));

        TextView title = text(getString(R.string.app_name), 24);
        state = text("", 16);
        state.setPadding(0, Math.round(16 * dp), 0, Math.round(24 * dp));
        previews = new LinearLayout(this);
        previews.setGravity(Gravity.CENTER);
        previews.setPadding(0, Math.round(20 * dp), 0, Math.round(24 * dp));
        Button pick = new Button(this);
        pick.setText("구성 파일 불러오기");
        pick.setOnClickListener(v -> {
            Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                    .putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"application/zip", "application/x-zip-compressed", "application/octet-stream"});
            startActivityForResult(i, PICK);
        });
        Button set = new Button(this);
        set.setText("배경화면으로 지정");
        set.setOnClickListener(v -> setWallpaper());
        update = new Button(this);
        update.setVisibility(android.view.View.GONE);
        for (android.view.View v : new android.view.View[]{title, state, previews, pick, set, update}) root.addView(v);
        setContentView(root);
        checkUpdate();

        Uri u = getIntent().getData();
        if (Intent.ACTION_VIEW.equals(getIntent().getAction()) && u != null) load(u);
        else showState(null);
    }

    TextView text(String s, int sp) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextColor(Color.WHITE);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        return t;
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (req == PICK && res == RESULT_OK && data != null && data.getData() != null) load(data.getData());
    }

    void showState(String err) {
        previews.removeAllViews();
        state.setVisibility(android.view.View.VISIBLE);
        if (err != null) { state.setText(err); return; }
        try {
            JSONObject m = LensWallpaper.manifest(this, getResources().getDisplayMetrics().widthPixels, getResources().getDisplayMetrics().heightPixels);
            JSONArray size = m.getJSONArray("size");
            boolean home = m.optJSONObject("home") != null;
            int n = home ? 2 : 1, gap = Math.round(12 * dp);
            float sw = size.getInt(0), sh = size.getInt(1);
            float w = (getResources().getDisplayMetrics().widthPixels - 48 * dp - (n - 1) * gap) / n;
            float h = Math.min(w * sh / sw, getResources().getDisplayMetrics().heightPixels * 0.5f);
            w = h * sw / sh;
            for (int i = 0; i < n; i++) {
                ImageView v = new ImageView(this);
                v.setImageBitmap(render(m, i == 1, Math.round(w), Math.round(h)));
                GradientDrawable r = new GradientDrawable();
                r.setCornerRadius(16 * dp);
                r.setColor(Color.BLACK);
                v.setBackground(r);
                v.setClipToOutline(true);
                LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(Math.round(w), Math.round(h));
                if (i > 0) l.leftMargin = gap;
                previews.addView(v, l);
            }
            state.setVisibility(android.view.View.GONE);
        } catch (Exception e) {
            state.setText("아직 불러온 구성이 없어요.");
        }
    }

    /** The lock screen at rest (its centre picture or character, with the text over it) or the home screen, as the wallpaper draws them. */
    Bitmap render(JSONObject m, boolean home, int w, int h) throws Exception {
        File d = LensWallpaper.dir(this);
        Bitmap b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(b);
        c.drawColor(Color.BLACK);
        JSONObject lock = m.getJSONObject("normal");
        if (home) draw(c, new File(d, m.getJSONObject("home").getString("file")), w, h);
        else if (lock.optJSONObject("character") != null)
            new LensWallpaper.Ch(name -> new FileInputStream(new File(d, name)), lock.getJSONObject("character"), w, h).draw(c, 0);
        else {
            JSONArray fr = lock.getJSONArray("frames");
            String f = fr.getJSONObject(0).getString("file");
            for (int i = 0; i < fr.length(); i++) if (fr.getJSONObject(i).optInt("pos", 9) == 0) f = fr.getJSONObject(i).getString("file");
            draw(c, new File(d, f), w, h);
        }
        if (!home && !m.isNull("text")) draw(c, new File(d, m.getString("text")), w, h);
        return b;
    }

    /** A picture of the composition's size over the whole canvas, decoded at about the size it is drawn. */
    static void draw(Canvas c, File f, int w, int h) {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        BitmapFactory.decodeFile(f.getPath(), o);
        o.inJustDecodeBounds = false;
        o.inSampleSize = Math.max(1, Integer.highestOneBit(Math.max(1, o.outWidth / w)));
        Bitmap p = BitmapFactory.decodeFile(f.getPath(), o);
        if (p != null) c.drawBitmap(p, null, new android.graphics.Rect(0, 0, w, h), new android.graphics.Paint(android.graphics.Paint.FILTER_BITMAP_FLAG));
    }

    /** Unpack the zip into a fresh folder, check it, then swap it in for the current composition. */
    void load(Uri uri) {
        state.setText("불러오는 중...");
        state.setVisibility(android.view.View.VISIBLE);
        new Thread(() -> {
            String err = null;
            File tmp = new File(getFilesDir(), "incoming"), dir = LensWallpaper.dir(this);
            try {
                wipe(tmp);
                tmp.mkdirs();
                long total = 0;
                byte[] buf = new byte[1 << 16];
                try (InputStream in = getContentResolver().openInputStream(uri); ZipInputStream z = new ZipInputStream(in)) {
                    for (ZipEntry e; (e = z.getNextEntry()) != null; ) {
                        String name = e.getName();
                        if (e.isDirectory() || !name.matches("[\\w.-]+")) continue;      // flat files only, no paths
                        try (OutputStream out = new FileOutputStream(new File(tmp, name))) {
                            for (int r; (r = z.read(buf)) > 0; ) {
                                if ((total += r) > MAX_BYTES) throw new IllegalStateException("파일이 너무 커요");
                                out.write(buf, 0, r);
                            }
                        }
                    }
                }
                JSONObject m = LensWallpaper.readJson(new File(tmp, "manifest.json"));
                JSONObject lock = m.getJSONObject("normal");      // a character alone on the lock screen has no pictures
                if (lock.getJSONArray("frames").length() == 0 && lock.optJSONObject("character") == null) throw new IllegalStateException("잠금화면 그림이 없어요");
                wipe(dir);
                if (!tmp.renameTo(dir)) throw new IllegalStateException("저장하지 못했어요");   // the wallpaper reloads when it is next shown
            } catch (Exception e) {
                err = "불러오지 못했어요: 사이트에서 Android로 만든 구성 파일(.zip)인지 확인해 주세요. (" + e.getMessage() + ")";
                wipe(tmp);
            }
            String fe = err;
            runOnUiThread(() -> showState(fe));
        }).start();
    }

    static void wipe(File f) {
        File[] kids = f.listFiles();
        if (kids != null) for (File k : kids) wipe(k);
        f.delete();
    }

    /** Ask the site for its version; if it is newer than this one, show a button that installs it. */
    void checkUpdate() {
        new Thread(() -> {
            try {
                JSONObject v = new JSONObject(new String(LensWallpaper.readAll(open(SITE + "version.json")), "UTF-8"));
                long mine = getPackageManager().getPackageInfo(getPackageName(), 0).getLongVersionCode();
                if (v.getLong("code") <= mine) return;
                String apk = SITE + v.optString("apk", "astrae-wallpaper.apk");
                runOnUiThread(() -> {
                    update.setText("새 버전 " + v.optString("name") + " 받기");
                    update.setOnClickListener(b -> install(apk));
                    update.setVisibility(android.view.View.VISIBLE);
                });
            } catch (Exception e) {
                // offline or no version file: nothing to offer
            }
        }).start();
    }

    static InputStream open(String url) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url + (url.endsWith(".json") ? "?t=" + System.currentTimeMillis() : "")).openConnection();
        c.setConnectTimeout(10000);
        c.setReadTimeout(30000);
        c.setUseCaches(false);
        if (c.getResponseCode() != 200) throw new IllegalStateException("HTTP " + c.getResponseCode());
        return c.getInputStream();
    }

    /** Download the APK into an install session; Android then asks the user to confirm the update. */
    void install(String apk) {
        if (!getPackageManager().canRequestPackageInstalls()) {        // first time: the user lets this app install updates
            startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + getPackageName())));
            return;
        }
        update.setEnabled(false);
        update.setText("새 버전 받는 중...");
        new Thread(() -> {
            String err = null;
            try {
                PackageInstaller pi = getPackageManager().getPackageInstaller();
                PackageInstaller.SessionParams p = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
                p.setAppPackageName(getPackageName());
                int id = pi.createSession(p);
                try (PackageInstaller.Session s = pi.openSession(id)) {
                    try (InputStream in = open(apk); OutputStream out = s.openWrite("app.apk", 0, -1)) {
                        byte[] buf = new byte[1 << 16];
                        for (int r; (r = in.read(buf)) > 0; ) out.write(buf, 0, r);
                        s.fsync(out);
                    }
                    Intent done = new Intent(INSTALLED).setPackage(getPackageName());
                    s.commit(PendingIntent.getBroadcast(this, id, done, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_MUTABLE).getIntentSender());
                }
            } catch (Exception e) {
                err = e.getMessage();
            }
            String fe = err;
            runOnUiThread(() -> {
                update.setEnabled(true);
                update.setText(fe == null ? "설치 화면을 여는 중..." : "새 버전을 받지 못했어요. 다시 눌러 주세요");
            });
        }).start();
    }

    /** The install session's answer: Android's confirmation screen to show, or that it failed. */
    final BroadcastReceiver installed = new BroadcastReceiver() {
        @Override
        public void onReceive(Context c, Intent i) {
            int st = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
            if (st == PackageInstaller.STATUS_PENDING_USER_ACTION) {
                Intent confirm = i.getParcelableExtra(Intent.EXTRA_INTENT);
                if (confirm != null) startActivity(confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            } else if (st != PackageInstaller.STATUS_SUCCESS) {
                update.setText("설치하지 못했어요. 다시 눌러 주세요");
            }
        }
    };

    @Override
    protected void onStart() {
        super.onStart();
        IntentFilter f = new IntentFilter(INSTALLED);
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(installed, f, Context.RECEIVER_NOT_EXPORTED);
        else registerReceiver(installed, f);
    }

    @Override
    protected void onStop() {
        super.onStop();
        unregisterReceiver(installed);
    }

    void setWallpaper() {
        try {
            startActivity(new Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER)
                    .putExtra(WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT, new ComponentName(this, LensWallpaper.class)));
        } catch (ActivityNotFoundException e) {
            startActivity(new Intent(WallpaperManager.ACTION_LIVE_WALLPAPER_CHOOSER));
        }
    }
}
