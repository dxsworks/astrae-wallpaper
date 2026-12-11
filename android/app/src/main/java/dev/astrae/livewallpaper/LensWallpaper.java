package dev.astrae.livewallpaper;

import android.app.KeyguardManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.BitmapShader;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Shader;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.hardware.display.DisplayManager;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.service.wallpaper.WallpaperService;
import android.util.Log;
import android.view.Display;
import android.view.Surface;
import android.view.SurfaceHolder;

import org.json.JSONArray;
import org.json.JSONObject;

import org.json.JSONException;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.List;

/**
 * A composition (manifest.json + PNGs) as a live wallpaper. It comes from the composition file the app loaded
 * (the site's Android export, unpacked into files/composition/), else from the APK itself (assets/<target>/, the local
 * tool's build: `python make_new.py compose <target>`):
 *   lock screen  the lock pictures, switched by left/right tilt behind a sweeping band of fine lines, exactly the
 *                geometry of make_tendies.py lens()/bounds(); the fixed text on top, never striped.
 *   home screen  manifest "home" picture, else the lock picture seen at rest; no tilt, no text.
 * Which of the two is showing comes from KeyguardManager.
 */
public class LensWallpaper extends WallpaperService {
    // make_tendies.py
    static final float RANGE = 0.27f;   // tilt (0..1) by which the outermost lock picture is reached
    static final float SWEEP = 0.5f;    // share of one position's tilt stretch that the switch to the next picture takes
    static final float BAND = 0.16f;    // width of the sweeping band of fine lines, as a share of the canvas width
    // Android only. iOS hands the wallpaper a tilt of -1..+1 without saying which angle 1 is; a quarter turn is assumed.
    static final float FULL_TILT_DEG = 90f;
    static final long FADE_MS = 350;    // lock picture -> home picture once the keyguard is gone
    static final String TAG = "LensWallpaper";

    @Override
    public Engine onCreateEngine() {
        return new LensEngine();
    }

    // ---- where the composition is

    /** Reads one file of a composition. */
    interface Src {
        InputStream open(String name) throws IOException;
    }

    static File dir(Context c) {
        return new File(c.getFilesDir(), "composition");
    }

    /** When the loaded composition last changed (0 = none), so a running wallpaper notices a new one. */
    static long stamp(Context c) {
        return new File(dir(c), "manifest.json").lastModified();
    }

    static JSONObject readJson(InputStream in) throws IOException, JSONException {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        for (int r; (r = in.read(buf)) > 0; ) b.write(buf, 0, r);
        return new JSONObject(b.toString("UTF-8"));
    }

    static JSONObject readJson(File f) throws IOException, JSONException {
        try (InputStream in = new FileInputStream(f)) {
            return readJson(in);
        }
    }

    /** The compositions to try, best first: the loaded file, then the APK's own for a wide or a tall screen. */
    static List<Src> sources(Context c, boolean wide) {
        List<Src> out = new ArrayList<>();
        File d = dir(c);
        out.add(name -> new FileInputStream(new File(d, name)));
        for (String t : wide ? new String[]{"ipad", "iphone"} : new String[]{"iphone", "ipad"})
            out.add(name -> c.getAssets().open(t + "/" + name));
        return out;
    }

    /** The manifest the wallpaper will use on a tall screen, for the app's screen. */
    static JSONObject manifest(Context c) throws IOException, JSONException {
        for (Src s : sources(c, false)) {
            try (InputStream in = s.open("manifest.json")) {
                return readJson(in);
            } catch (IOException e) {
                // next one
            }
        }
        throw new IOException("no composition");
    }

    /** Everything decoded for one surface size. */
    static class Scene {
        long stamp;
        int w, h;
        Bitmap[] frames;        // lock pictures, left tilt .. right tilt
        BitmapShader[] shaders; // the same pictures, for drawing through the comb
        float[] bs;             // tilt at the middle of each switch
        float s;                // tilt span of one switch
        Bitmap comb, text, home;
    }

    class LensEngine extends Engine implements SensorEventListener {
        final Handler main = new Handler(Looper.getMainLooper());
        final Paint through = new Paint(), fadePaint = new Paint();
        final RectF dst = new RectF();
        final float[] g = new float[3];
        SensorManager sensors;
        KeyguardManager keyguard;
        Scene scene;
        int loading;            // counts surface sizes, so a slow decode for an old size is dropped
        boolean haveG, sensing, visible, locked = true;
        float tilt, fade;       // fade: 0 = lock screen, 1 = home screen
        long fadeAt;

        final BroadcastReceiver screen = new BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent i) {
                lockState(Intent.ACTION_USER_PRESENT.equals(i.getAction()));
            }
        };

        final Runnable fadeStep = new Runnable() {
            @Override
            public void run() {
                long now = SystemClock.uptimeMillis();
                float d = (now - fadeAt) / (float) FADE_MS, to = locked ? 0 : 1;
                fadeAt = now;
                fade = to > fade ? Math.min(to, fade + d) : Math.max(to, fade - d);
                draw();
                if (fade != to && visible) main.postDelayed(this, 16);
            }
        };

        @Override
        public void onCreate(SurfaceHolder holder) {
            super.onCreate(holder);
            sensors = (SensorManager) getSystemService(SENSOR_SERVICE);
            keyguard = (KeyguardManager) getSystemService(KEYGUARD_SERVICE);
            IntentFilter f = new IntentFilter(Intent.ACTION_USER_PRESENT);
            f.addAction(Intent.ACTION_SCREEN_ON);
            registerReceiver(screen, f);
        }

        @Override
        public void onDestroy() {
            unregisterReceiver(screen);
            main.removeCallbacksAndMessages(null);
            sense(false);
            loading++;
            super.onDestroy();
        }

        @Override
        public void onSurfaceChanged(SurfaceHolder holder, int format, int w, int h) {
            super.onSurfaceChanged(holder, format, w, h);
            sw = w;
            sh = h;
            reload();
        }

        int sw, sh;
        long want = -1;         // stamp of the composition being loaded or shown

        void reload() {
            final int id = ++loading;
            final int w = sw, h = sh;
            want = stamp(LensWallpaper.this);
            new Thread(() -> {
                Scene s;
                try {
                    s = load(w, h);
                } catch (Exception e) {
                    Log.e(TAG, "composition not readable", e);
                    s = null;
                }
                Scene fs = s;
                main.post(() -> {
                    if (id != loading) return;
                    scene = fs;
                    draw();
                });
            }).start();
        }

        @Override
        public void onSurfaceRedrawNeeded(SurfaceHolder holder) {
            draw();
        }

        @Override
        public void onVisibilityChanged(boolean v) {
            visible = v;
            if (v && sw > 0 && stamp(LensWallpaper.this) != want) reload();     // a new composition was loaded in the app
            if (v) lockState(false);
            else sense(false);
        }

        /** Lock screen or home screen? The wallpaper picker's preview shows the lock screen, so the tilt can be tried there. */
        void lockState(boolean animate) {
            locked = isPreview() || keyguard.isKeyguardLocked();
            sense(visible && locked);
            main.removeCallbacks(fadeStep);
            if (animate && visible) {
                fadeAt = SystemClock.uptimeMillis();
                main.post(fadeStep);
            } else {
                fade = locked ? 0 : 1;
                draw();
            }
        }

        void sense(boolean on) {
            if (on == sensing) return;
            sensing = on;
            if (on) {
                haveG = false;
                sensors.registerListener(this, sensors.getDefaultSensor(Sensor.TYPE_ACCELEROMETER), SensorManager.SENSOR_DELAY_GAME);
            } else {
                sensors.unregisterListener(this);
            }
        }

        /** Left/right tilt = how far the screen's horizontal axis leans out of level; right edge down is positive. */
        @Override
        public void onSensorChanged(SensorEvent e) {
            float a = haveG ? 0.2f : 1;             // light smoothing against a shaking hand
            for (int i = 0; i < 3; i++) g[i] += a * (e.values[i] - g[i]);
            haveG = true;
            float n = (float) Math.sqrt(g[0] * g[0] + g[1] * g[1] + g[2] * g[2]);
            if (n < 1) return;
            float x;                                // gravity along the screen's x axis, whichever way the screen is turned
            switch (getSystemService(DisplayManager.class).getDisplay(Display.DEFAULT_DISPLAY).getRotation()) {
                case Surface.ROTATION_90: x = -g[1]; break;
                case Surface.ROTATION_180: x = -g[0]; break;
                case Surface.ROTATION_270: x = g[1]; break;
                default: x = g[0];
            }
            float t = (float) Math.toDegrees(Math.asin(Math.max(-1, Math.min(1, -x / n)))) / FULL_TILT_DEG;
            if (Math.abs(t - tilt) < 0.001f) return;
            tilt = t;
            if (fade < 1) draw();
        }

        @Override
        public void onAccuracyChanged(Sensor sensor, int accuracy) {
        }

        void draw() {
            if (!visible) return;
            SurfaceHolder holder = getSurfaceHolder();
            Canvas c = null;
            try {
                c = holder.lockHardwareCanvas();
                if (c != null) paint(c);
            } catch (RuntimeException e) {
                Log.w(TAG, "surface not ready", e);
            } finally {
                if (c != null) holder.unlockCanvasAndPost(c);
            }
        }

        void paint(Canvas c) {
            c.drawColor(Color.BLACK);
            Scene s = scene;
            if (s == null) {
                Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
                p.setColor(Color.WHITE);
                p.setTextAlign(Paint.Align.CENTER);
                p.setTextSize(16 * getResources().getDisplayMetrics().scaledDensity);
                c.drawText("Astrae Wallpaper 앱을 열어", c.getWidth() / 2f, c.getHeight() / 2f, p);
                c.drawText("구성 파일을 불러와 주세요", c.getWidth() / 2f, c.getHeight() / 2f + p.getTextSize() * 1.6f, p);
                return;
            }
            if (fade < 1) {
                lens(c, s);
                if (s.text != null) c.drawBitmap(s.text, 0, 0, null);
            }
            if (fade > 0) {
                fadePaint.setAlpha(Math.round(fade * 255));
                c.drawBitmap(s.home, 0, 0, fadePaint);
            }
        }

        /**
         * make_tendies.py lens(): the leftmost picture is the base. Every next one stays put on screen and is uncovered
         * from the right as the tilt grows: first through a narrow band masked into fine lines, then plainly.
         */
        void lens(Canvas c, Scene s) {
            float band = s.comb.getWidth(), m = (s.w + band) / s.s;      // m: window speed, px per unit tilt
            int n = s.bs.length, base = 0;
            float[] left = new float[n];                                 // left edge of each picture's band
            for (int j = 0; j < n; j++) {
                left[j] = Math.round(s.w - m * (tilt - (s.bs[j] - s.s / 2)));
                if (left[j] + band <= 0) base = j + 1;                   // this picture already covers the screen
            }
            c.drawBitmap(s.frames[base], 0, 0, null);
            for (int j = base; j < n && left[j] < s.w; j++) {
                through.setShader(s.shaders[j + 1]);
                dst.set(left[j], 0, left[j] + band, s.h);
                c.drawBitmap(s.comb, null, dst, through);                // alpha-only bitmap: colour comes from the shader
                c.save();
                c.clipRect(left[j] + band, 0, s.w, s.h);
                c.drawBitmap(s.frames[j + 1], 0, 0, null);
                c.restore();
            }
        }

        // ---- loading ----

        Scene load(int w, int h) throws Exception {
            Scene s = new Scene();
            s.w = w;
            s.h = h;
            // The loaded composition; else the APK's own, a wide screen taking the iPad one and a tall one the iPhone one.
            for (Src dir : sources(LensWallpaper.this, w > h)) {
                JSONObject man;
                try (InputStream in = dir.open("manifest.json")) {
                    man = readJson(in);
                } catch (IOException e) {
                    continue;
                }
                JSONArray fr = man.getJSONObject("normal").getJSONArray("frames");
                List<String> files = new ArrayList<>();
                List<Integer> pos = new ArrayList<>();
                for (int i = 0; i < fr.length(); i++) {
                    JSONObject f = fr.getJSONObject(i);
                    if (f.has("file")) {                       // a character entry has no picture of its own: left out
                        files.add(f.getString("file"));
                        pos.add(f.getInt("pos"));
                    }
                }
                if (files.isEmpty()) continue;

                int n = files.size(), far = 1, centre = 0;
                s.frames = new Bitmap[n];
                s.shaders = new BitmapShader[n];
                for (int i = 0; i < n; i++) {
                    s.frames[i] = cover(dir, files.get(i), w, h);
                    s.shaders[i] = new BitmapShader(s.frames[i], Shader.TileMode.CLAMP, Shader.TileMode.CLAMP);
                    far = Math.max(far, Math.abs(pos.get(i)));
                    if (Math.abs(pos.get(i)) < Math.abs(pos.get(centre))) centre = i;
                }
                // bounds(pos)
                float wd = 2 * RANGE / (2 * far + 1);
                s.bs = new float[n - 1];
                for (int i = 0; i < n - 1; i++) s.bs[i] = (pos.get(i) + pos.get(i + 1)) / 2f * wd;
                s.s = SWEEP * wd;
                // lens(): band and line width in points there, dp here
                float dp = getResources().getDisplayMetrics().density;
                s.comb = comb(Math.round(BAND * w), Math.round(Math.max(2, Math.round(w / dp / 344)) * dp));

                if (!man.isNull("text")) s.text = cover(dir, man.getString("text"), w, h);
                String home = file(man, "home");   // the swipe-up entry is iOS only: the tool hides it for Android
                s.home = home == null ? s.frames[centre] : cover(dir, home, w, h);
                Log.i(TAG, man.optString("target") + ": " + n + " lock pictures, home = " + (home == null ? files.get(centre) : home) + ", " + w + "x" + h);
                return s;
            }
            throw new IllegalStateException("no composition with lock pictures");
        }

        String file(JSONObject man, String key) {
            JSONObject o = man.optJSONObject(key);
            return o != null && o.has("file") ? o.optString("file") : null;
        }

        /** A picture scaled to fill the screen, centred. */
        Bitmap cover(Src dir, String path, int w, int h) throws Exception {
            if (!path.matches("[\\w.-]+")) throw new IOException("bad file name " + path);
            BitmapFactory.Options o = new BitmapFactory.Options();
            o.inJustDecodeBounds = true;
            try (InputStream in = dir.open(path)) {
                BitmapFactory.decodeStream(in, null, o);
            }
            float k = Math.max((float) w / o.outWidth, (float) h / o.outHeight);
            o.inJustDecodeBounds = false;
            o.inSampleSize = 1;
            while (k * o.inSampleSize * 2 <= 1) o.inSampleSize *= 2;
            Bitmap src;
            try (InputStream in = dir.open(path)) {
                src = BitmapFactory.decodeStream(in, null, o);
            }
            if (src == null) throw new IOException("not a picture: " + path);
            k = Math.max((float) w / src.getWidth(), (float) h / src.getHeight());
            Matrix m = new Matrix();
            m.setScale(k, k);
            m.postTranslate((w - src.getWidth() * k) / 2, (h - src.getHeight() * k) / 2);
            Bitmap out = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
            new Canvas(out).drawBitmap(src, m, new Paint(Paint.FILTER_BITMAP_FLAG));
            src.recycle();
            return out;
        }

        /**
         * make_tendies.py comb(): alpha of the sweeping band, one row. Vertical lines q px apart that grow from nothing
         * on the left to solid on the right over a faint ramp, so old and new picture interlace like under a lens.
         */
        Bitmap comb(int band, int q) {
            byte[] row = new byte[band];
            for (int x = 0; x < band; x++) {
                float c = (x / q + 0.5f) * q / band;            // centre of this line, 0..1 across the band
                row[x] = (byte) (x % q >= q * (1 - c) ? 255 : Math.round(140f * x / band));
            }
            Bitmap b = Bitmap.createBitmap(band, 1, Bitmap.Config.ALPHA_8);
            b.copyPixelsFromBuffer(ByteBuffer.wrap(row));
            return b;
        }
    }
}
