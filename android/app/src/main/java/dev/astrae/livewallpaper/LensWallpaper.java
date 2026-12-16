package dev.astrae.livewallpaper;

import android.app.KeyguardManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.PorterDuff;
import android.graphics.PorterDuffXfermode;
import android.graphics.Rect;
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
import java.util.ArrayList;
import java.util.List;

/**
 * A composition (manifest.json + PNGs) as a live wallpaper. It comes from the composition file the app loaded
 * (the site's Android export, unpacked into files/composition/), else from the APK itself (assets/<target>/, the local
 * tool's build: `python make_new.py compose <target>`):
 *   lock screen  the lock pictures, switched by left/right tilt: the next picture crossfades in (the site's
 *                caml.js lens()/bounds()); the fixed text on top.
 *   home screen  manifest "home" picture, else the lock picture seen at rest (moving too, if it moves); no tilt, no text.
 *   moving       a lock picture with "anim" (the site's moving pictures) loops its JPEG frames over its rect while the
 *                lock or home screen shows, one decoded at a time (the frames are already blended into the still below them).
 * Which of the two is showing comes from KeyguardManager.
 */
public class LensWallpaper extends WallpaperService {
    // make_tendies.py
    static final float RANGE = 0.45f;   // tilt (0..1) by which the outermost lock picture is reached (0.21, then 0.27 still switched much sooner than an iPhone)
    static final float SWEEP = 0.5f;    // share of one position's tilt stretch that the sweep to the next picture takes (the site's config.json sweep)
    static final float EDGE = 0.256f;   // soft edge of the sweep, share of the screen width (the site's caml.js SOFT 1.6 x config.json band 0.16)
    // Android only. iOS hands the wallpaper a tilt of -1..+1 without saying which angle 1 is; a quarter turn is assumed.
    static final float FULL_TILT_DEG = 90f;
    static final long SETTLE_MS = 1000;         // after the screen comes on, how long "at rest" follows the phone
    static final float SETTLE_TAU_MS = 200;     // how closely it follows meanwhile
    static final long FADE_MS = 350;    // lock picture -> home picture once the keyguard is gone
    static final long TICK_MS = 1000 / 30;   // how often a moving picture is looked at (the site makes 30 frames a second)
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

    static byte[] readAll(InputStream in) throws IOException {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        for (int r; (r = in.read(buf)) > 0; ) b.write(buf, 0, r);
        return b.toByteArray();
    }

    static JSONObject readJson(InputStream in) throws IOException, JSONException {
        return new JSONObject(new String(readAll(in), "UTF-8"));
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

    /** A file for a device with two screens carries the second composition as "portrait" (files v_...): a tablet's
     *  upright one, a foldable's cover. The one whose shape (its "size") is nearer the screen's: a foldable's cover and
     *  open screen can both be taller than wide. */
    static JSONObject shape(JSONObject man, int w, int h) {
        JSONObject p = man.optJSONObject("portrait");
        return p != null && off(p, w, h) < off(man, w, h) ? p : man;
    }

    static double off(JSONObject m, int w, int h) {
        JSONArray s = m.optJSONArray("size");
        if (s == null || s.length() < 2 || w <= 0 || h <= 0) return Double.MAX_VALUE;
        return Math.abs(Math.log(s.optDouble(0) / s.optDouble(1) * h / w));
    }

    /** The manifest the wallpaper will use on a w x h screen, for the app's screen. */
    static JSONObject manifest(Context c, int w, int h) throws IOException, JSONException {
        for (Src s : sources(c, w > h)) {
            try (InputStream in = s.open("manifest.json")) {
                return shape(readJson(in), w, h);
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
        Bitmap[] frames;        // lock pictures, pos -1 .. +1 (+1 shows on a left tilt, as on an iPhone)
        float[] bs;             // tilt at the middle of each switch
        float s;                // tilt span of one switch
        Bitmap text, home;
        Anim[] anims;           // per lock picture: its loop, or null
        Anim homeAnim;          // the home picture's loop, or null
        Ch ch;                  // a character on the lock screen instead of pictures, or null
    }

    /** A character's tilt scene: the site's sim.js render() for what make_tendies emits (CALayer / CATransformLayer
     *  with bounds, position at the centre, a plain scale, group opacity, backgroundColor, masksToBounds, a picture or a
     *  crop of one, and tilt bindings on translation and opacity). Points with y up; the scene's visible band covers
     *  the screen, centred, as the site's sceneAt() places it. */
    static class Ch {
        static class Node {
            float w, h, x, y, sc = 1, op = 1;
            boolean clip;
            int color;
            boolean hasColor;
            Bitmap img;
            Rect crop;
            float[][] par;      // per binding: axis (0 x, 1 y), what (0 translation.x, 1 translation.y, 2 opacity), lo, hi
            Node[] kids = new Node[0];
        }

        final Node[] layers;
        final float H, s, ox, oy, range;
        final Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG), fill = new Paint();
        final RectF dst = new RectF();
        float t;

        Ch(Src dir, JSONObject j, int w, int h) throws Exception {
            JSONArray band = j.getJSONArray("band");
            float bw = (float) (band.getDouble(2) - band.getDouble(0)), bh = (float) (band.getDouble(3) - band.getDouble(1));
            float W = (float) j.getDouble("W");
            H = (float) j.getDouble("H");
            s = Math.max(w / bw, h / bh);
            ox = (w - W * s) / 2;
            oy = (h - H * s) / 2;
            range = (float) j.getDouble("range");
            JSONObject im = j.getJSONObject("images");
            java.util.Map<String, Bitmap> pics = new java.util.HashMap<>();
            java.util.Map<String, Object[]> imgs = new java.util.HashMap<>();
            for (java.util.Iterator<String> it = im.keys(); it.hasNext(); ) {
                String name = it.next();
                JSONArray a = im.getJSONArray(name);
                String f = a.getString(0);
                if (!f.matches("[\\w.-]+")) throw new IOException("bad file name " + f);
                Bitmap b = pics.get(f);
                if (b == null) {
                    try (InputStream in = dir.open(f)) { b = BitmapFactory.decodeStream(in); }
                    if (b == null) throw new IOException("not a picture: " + f);
                    pics.put(f, b);
                }
                Rect r = null;
                if (a.length() > 1) {
                    JSONArray c = a.getJSONArray(1);
                    r = new Rect(c.getInt(0), c.getInt(1), c.getInt(2), c.getInt(3));
                }
                imgs.put(name, new Object[]{b, r});
            }
            JSONArray ls = j.getJSONArray("layers");
            layers = new Node[ls.length()];
            for (int i = 0; i < ls.length(); i++) layers[i] = node(ls.getJSONObject(i), imgs);
        }

        static Node node(JSONObject o, java.util.Map<String, Object[]> imgs) throws JSONException {
            Node n = new Node();
            n.w = (float) o.getDouble("w");
            n.h = (float) o.getDouble("h");
            n.x = (float) o.getDouble("x");
            n.y = (float) o.getDouble("y");
            n.sc = (float) o.optDouble("sc", 1);
            n.op = (float) o.optDouble("op", 1);
            n.clip = o.optInt("clip", 0) == 1;
            JSONArray c = o.optJSONArray("color");
            if (c != null) {
                n.hasColor = true;
                n.color = Color.rgb(c.getInt(0), c.getInt(1), c.getInt(2));
            }
            if (o.has("img")) {
                Object[] e = imgs.get(o.getString("img"));
                if (e != null) {
                    n.img = (Bitmap) e[0];
                    n.crop = (Rect) e[1];
                }
            }
            JSONArray p = o.optJSONArray("par");
            if (p != null) {
                n.par = new float[p.length()][];
                for (int i = 0; i < p.length(); i++) {
                    JSONArray b = p.getJSONArray(i);
                    String kp = b.getString(1);
                    n.par[i] = new float[]{"y".equals(b.getString(0)) ? 1 : 0, kp.equals("opacity") ? 2 : kp.endsWith(".x") ? 0 : 1,
                            (float) b.getDouble(2), (float) b.getDouble(3)};
                }
            }
            JSONArray k = o.optJSONArray("kids");
            if (k != null) {
                n.kids = new Node[k.length()];
                for (int i = 0; i < k.length(); i++) n.kids[i] = node(k.getJSONObject(i), imgs);
            }
            return n;
        }

        /** The scene at tilt t (-1 .. +1 as iOS hands it to the wallpaper: + is a left tilt). */
        void draw(Canvas c, float t) {
            this.t = Math.max(-1, Math.min(1, t));
            for (Node L : layers) draw(c, L, s, 0, 0);
        }

        static float clamp(float v) {
            return Math.max(0, Math.min(1, v));
        }

        /** Parent-local point p -> s0 * p + (x0, y0) in scene px, y up; the screen has y down from the scene's top. */
        void draw(Canvas c, Node L, float s0, float px0, float py0) {
            float tx = 0, ty = 0, op = L.op;
            if (L.par != null) for (float[] b : L.par) {
                float v = b[2] + (b[3] - b[2]) * ((b[0] == 0 ? t : 0) + 1) / 2;
                if (b[1] == 2) op = v;
                else if (b[1] == 0) tx += v;
                else ty += v;
            }
            op = clamp(op);
            if (op <= 0) return;
            float s1 = s0 * L.sc, x0 = px0 + s0 * (L.x + tx - L.sc * L.w / 2), y0 = py0 + s0 * (L.y + ty - L.sc * L.h / 2);
            float bottom = oy + H * s;
            int bx = Math.round(ox + x0), bx1 = Math.round(ox + x0 + s1 * L.w), by = Math.round(bottom - y0 - s1 * L.h), by1 = Math.round(bottom - y0);
            int cw = c.getWidth(), chh = c.getHeight();
            boolean off = bx1 <= 0 || by1 <= 0 || bx >= cw || by >= chh, empty = bx1 <= bx || by1 <= by;
            if (L.clip && (off || empty)) return;
            int save = -1, alpha = Math.round(op * 255);
            if (op < 1 && L.kids.length > 0)       // a clip window only needs its own rect (the soft edge is 16 of them)
                save = L.clip ? c.saveLayerAlpha(bx, by, bx1, by1, alpha) : c.saveLayerAlpha(0, 0, cw, chh, alpha);
            int a = save >= 0 ? 255 : alpha;
            if (!empty && !off) {
                if (L.hasColor) {
                    fill.setColor(L.color);
                    fill.setAlpha(a);
                    c.drawRect(bx, by, bx1, by1, fill);
                }
                if (L.img != null) {
                    paint.setAlpha(a);
                    dst.set(bx, by, bx1, by1);
                    c.drawBitmap(L.img, L.crop, dst, paint);
                }
            }
            if (L.kids.length > 0) {
                if (L.clip) {
                    c.save();
                    c.clipRect(bx, by, bx1, by1);
                }
                for (Node k : L.kids) draw(c, k, s1, x0, y0);
                if (L.clip) c.restore();
            }
            if (save >= 0) c.restoreToCount(save);
        }
    }

    /** A moving picture's loop: JPEG bytes, decoded one frame at a time into the same bitmap. */
    static class Anim {
        byte[][] jpg;
        long durMs;
        RectF dst;              // where the frames go on the screen
        Bitmap cur;
        int idx = -1;
        final BitmapFactory.Options o = new BitmapFactory.Options();
        { o.inMutable = true; }

        Bitmap at(long now) {
            int i = (int) ((now % durMs) * jpg.length / durMs);
            if (i != idx || cur == null) {
                o.inBitmap = cur;
                try {
                    cur = BitmapFactory.decodeByteArray(jpg[i], 0, jpg[i].length, o);
                } catch (IllegalArgumentException e) {       // the bitmap could not be reused
                    o.inBitmap = null;
                    cur = BitmapFactory.decodeByteArray(jpg[i], 0, jpg[i].length, o);
                }
                idx = i;
            }
            return cur;
        }
    }

    class LensEngine extends Engine implements SensorEventListener {
        final Handler main = new Handler(Looper.getMainLooper());
        final Paint fadePaint = new Paint(), edge = new Paint(), smooth = new Paint(Paint.FILTER_BITMAP_FLAG);
        { edge.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.DST_IN)); }
        final float[] g = new float[3], rot = new float[9], rot0 = new float[9];
        SensorManager sensors;
        KeyguardManager keyguard;
        Scene scene;
        int loading;            // counts surface sizes, so a slow decode for an old size is dropped
        boolean haveG, sensing, visible, locked = true;
        float tilt, fade;       // fade: 0 = lock screen, 1 = home screen
        // tilt is + for a right tilt; iOS hands the wallpaper + for a LEFT tilt (on an iPhone, tilting left brings in the
        // last lock picture from the right), so the scenes get -tilt and Android does what an iPhone does
        float zero;             // the reading at rest: tilt counts from it
        long senseAt, lastNs;   // when the tilt started being read (uptime ms), the last reading's time (ns)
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
                else animate();                             // the screen now showing may move
            }
        };

        /** Moving pictures: redraw while the lock screen shows one (pic() picks the frame from the clock). */
        final Runnable tick = new Runnable() {
            @Override
            public void run() {
                Scene s = scene;
                if (!visible || s == null || (fade < 1 ? s.anims == null : s.homeAnim == null)) return;
                draw();
                main.postDelayed(this, TICK_MS);
            }
        };

        void animate() {
            main.removeCallbacks(tick);
            main.post(tick);
        }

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
                    animate();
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
            if (visible) animate();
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
                tilt = 0;
                senseAt = SystemClock.uptimeMillis();
                Sensor gyro = sensors.getDefaultSensor(Sensor.TYPE_GAME_ROTATION_VECTOR);      // gyroscope + accelerometer
                sensors.registerListener(this, gyro != null ? gyro : sensors.getDefaultSensor(Sensor.TYPE_ACCELEROMETER), SensorManager.SENSOR_DELAY_GAME);
            } else {
                sensors.unregisterListener(this);
            }
        }

        /** The screen's x axis in the phone's own axes, whichever way the screen is turned. */
        float[] screenX() {
            switch (getSystemService(DisplayManager.class).getDisplay(Display.DEFAULT_DISPLAY).getRotation()) {
                case Surface.ROTATION_90: return new float[]{0, -1, 0};
                case Surface.ROTATION_180: return new float[]{-1, 0, 0};
                case Surface.ROTATION_270: return new float[]{0, 1, 0};
                default: return new float[]{1, 0, 0};
            }
        }

        /** Left/right tilt, counted from the pose the lock screen came on in (as iOS counts from the pose it starts in):
         *  the centre picture shows however the phone is held, and either side can be reached. Right edge away (or down)
         *  is positive. With a gyroscope: the turn about the screen's upright axis, the way a lenticular card is turned,
         *  measured the same however far the phone leans back. Without one: how far the screen's horizontal axis leans
         *  out of level, which barely changes for that turn while the phone is held upright. */
        @Override
        public void onSensorChanged(SensorEvent e) {
            boolean first = !haveG;
            haveG = true;
            float[] sx = screenX();
            float t;
            if (e.sensor.getType() == Sensor.TYPE_GAME_ROTATION_VECTOR) {
                SensorManager.getRotationMatrixFromVector(rot, e.values);         // phone axes -> world
                if (first) System.arraycopy(rot, 0, rot0, 0, 9);          // the reference; zero below says where at rest is
                float[] v = new float[3];                                          // the screen's x axis now, in the axes the phone had at the start
                for (int k = 0; k < 3; k++)
                    for (int i = 0; i < 3; i++)
                        v[k] += rot0[3 * i + k] * (rot[3 * i] * sx[0] + rot[3 * i + 1] * sx[1] + rot[3 * i + 2] * sx[2]);
                float x = v[0] * sx[0] + v[1] * sx[1] + v[2] * sx[2];
                t = (float) Math.toDegrees(Math.atan2(-v[2], x)) / FULL_TILT_DEG;
            } else {
                float a = first ? 1 : 0.2f;             // light smoothing against a shaking hand
                for (int i = 0; i < 3; i++) g[i] += a * (e.values[i] - g[i]);
                float n = (float) Math.sqrt(g[0] * g[0] + g[1] * g[1] + g[2] * g[2]);
                if (n < 1) return;
                float x = g[0] * sx[0] + g[1] * sx[1];  // gravity along the screen's x axis
                t = (float) Math.toDegrees(Math.asin(Math.max(-1, Math.min(1, -x / n)))) / FULL_TILT_DEG;
            }
            // At rest = the pose the phone settles in after the screen comes on, not the first reading: the phone is
            // often still being lifted (and turned) then. For SETTLE_MS the zero follows the reading, then it stays.
            if (first) zero = t;
            else if (SystemClock.uptimeMillis() - senseAt < SETTLE_MS)
                zero += (t - zero) * Math.min(1, (e.timestamp - lastNs) / 1e6f / SETTLE_TAU_MS);
            lastNs = e.timestamp;
            t -= zero;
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
                if (s.ch != null) s.ch.draw(c, -tilt * s.ch.range / RANGE);     // the character is done by its range, as the lenticular by RANGE
                else lens(c, s);
                if (s.text != null) c.drawBitmap(s.text, 0, 0, null);
            }
            if (fade > 0) {
                fadePaint.setAlpha(Math.round(fade * 255));
                c.drawBitmap(s.home, 0, 0, fadePaint);
                if (s.homeAnim != null) {
                    smooth.setAlpha(fadePaint.getAlpha());
                    c.drawBitmap(s.homeAnim.at(SystemClock.uptimeMillis()), null, s.homeAnim.dst, smooth);
                    smooth.setAlpha(255);
                }
            }
        }

        /** caml.js lens(): the leftmost picture is the base, every next one above it, sweeping in from the right behind a
         *  soft edge (clear -> solid over EDGE of the width) over its switch span. */
        void lens(Canvas c, Scene s) {
            int n = s.bs.length, base = 0;
            float[] a = new float[n];
            for (int j = 0; j < n; j++) {
                a[j] = Math.max(0, Math.min(1, (-tilt - (s.bs[j] - s.s / 2)) / s.s));
                if (a[j] >= 1) base = j + 1;                             // already whole: hides what is below
            }
            pic(c, s, base);
            float bw = EDGE * s.w;
            for (int j = base; j < n && a[j] > 0; j++) {
                float x0 = s.w - a[j] * (s.w + bw);                      // left side of the soft edge
                c.save();
                c.clipRect(x0 + bw, 0, s.w, s.h);                       // solid right of the edge
                pic(c, s, j + 1);
                c.restore();
                int l = c.saveLayer(x0, 0, x0 + bw, s.h, null);          // the edge: the picture, faded left to right
                pic(c, s, j + 1);
                edge.setShader(new LinearGradient(x0, 0, x0 + bw, 0, 0x00000000, 0xFF000000, Shader.TileMode.CLAMP));
                c.drawRect(x0, 0, x0 + bw, s.h, edge);
                c.restoreToCount(l);
            }
        }

        /** Lock picture j: its still, and its moving picture's current frame over it. */
        void pic(Canvas c, Scene s, int j) {
            c.drawBitmap(s.frames[j], 0, 0, null);
            Anim a = s.anims == null ? null : s.anims[j];
            if (a != null) c.drawBitmap(a.at(SystemClock.uptimeMillis()), null, a.dst, smooth);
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
                    man = shape(readJson(in), w, h);      // turning the tablet or opening the foldable loads again (onSurfaceChanged): one set in memory
                } catch (IOException e) {
                    continue;
                }
                JSONObject cj = man.getJSONObject("normal").optJSONObject("character");
                if (cj != null) {                      // a character has the lock screen to itself
                    s.ch = new Ch(dir, cj, w, h);
                    if (!man.isNull("text")) s.text = cover(dir, man.getString("text"), w, h);
                    String home = file(man, "home");
                    if (home == null) {                // home screen: the character as the lock screen shows it at rest
                        s.home = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
                        Canvas hc = new Canvas(s.home);
                        hc.drawColor(Color.BLACK);
                        s.ch.draw(hc, 0);
                    } else {
                        s.home = cover(dir, home, w, h);
                        s.homeAnim = anim(dir, man.getJSONObject("home").optJSONObject("anim"), man.optJSONArray("size"), w, h);
                    }
                    Log.i(TAG, man.optString("target") + ": character " + cj.optString("id") + ", " + w + "x" + h);
                    return s;
                }
                JSONArray fr = man.getJSONObject("normal").getJSONArray("frames");
                List<String> files = new ArrayList<>();
                List<Integer> pos = new ArrayList<>();
                List<JSONObject> anim = new ArrayList<>();
                for (int i = 0; i < fr.length(); i++) {
                    JSONObject f = fr.getJSONObject(i);
                    if (f.has("file")) {                       // a character entry has no picture of its own: left out
                        files.add(f.getString("file"));
                        pos.add(f.getInt("pos"));
                        anim.add(f.optJSONObject("anim"));
                    }
                }
                if (files.isEmpty()) continue;

                int n = files.size(), far = 1, centre = 0;
                s.frames = new Bitmap[n];
                for (int i = 0; i < n; i++) {
                    s.frames[i] = cover(dir, files.get(i), w, h);
                    far = Math.max(far, Math.abs(pos.get(i)));
                    if (Math.abs(pos.get(i)) < Math.abs(pos.get(centre))) centre = i;
                }
                // moving pictures: their rect is in fractions of the picture (manifest size), placed as cover() places it
                JSONArray size = man.optJSONArray("size");
                for (int i = 0; i < n; i++) {
                    Anim a = anim(dir, anim.get(i), size, w, h);
                    if (a == null) continue;
                    if (s.anims == null) s.anims = new Anim[n];
                    s.anims[i] = a;
                }
                // bounds(pos)
                float wd = 2 * RANGE / (2 * far + 1);
                s.bs = new float[n - 1];
                for (int i = 0; i < n - 1; i++) s.bs[i] = (pos.get(i) + pos.get(i + 1)) / 2f * wd;
                s.s = SWEEP * wd;

                if (!man.isNull("text")) s.text = cover(dir, man.getString("text"), w, h);
                String home = file(man, "home");   // the swipe-up entry is iOS only: the tool hides it for Android
                s.home = home == null ? s.frames[centre] : cover(dir, home, w, h);
                JSONObject ho = man.optJSONObject("home");
                s.homeAnim = home == null ? (s.anims == null ? null : s.anims[centre]) : anim(dir, ho.optJSONObject("anim"), size, w, h);
                Log.i(TAG, man.optString("target") + ": " + n + " lock pictures, home = " + (home == null ? files.get(centre) : home) + ", " + w + "x" + h);
                return s;
            }
            throw new IllegalStateException("no composition with lock pictures");
        }

        /** A moving picture's loop from its manifest "anim"; rect is in fractions of the picture (manifest size), placed
         *  as cover() places the picture. */
        Anim anim(Src dir, JSONObject am, JSONArray size, int w, int h) throws Exception {
            if (am == null || size == null) return null;
            Anim a = new Anim();
            JSONArray fs = am.getJSONArray("files"), r = am.getJSONArray("rect");
            a.jpg = new byte[fs.length()][];
            for (int k = 0; k < fs.length(); k++) {
                String name = fs.getString(k);
                if (!name.matches("[\\w.-]+")) throw new IOException("bad file name " + name);
                try (InputStream in = dir.open(name)) { a.jpg[k] = readAll(in); }
            }
            a.durMs = Math.max(1, Math.round(am.getDouble("dur") * 1000));
            float pw = (float) size.getDouble(0), ph = (float) size.getDouble(1), k = Math.max(w / pw, h / ph);
            float ox = (w - pw * k) / 2, oy = (h - ph * k) / 2;
            a.dst = new RectF(ox + (float) r.getDouble(0) * pw * k, oy + (float) r.getDouble(1) * ph * k,
                    ox + (float) (r.getDouble(0) + r.getDouble(2)) * pw * k, oy + (float) (r.getDouble(1) + r.getDouble(3)) * ph * k);
            return a;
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
    }
}
