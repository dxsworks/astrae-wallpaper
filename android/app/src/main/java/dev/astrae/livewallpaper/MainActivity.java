package dev.astrae.livewallpaper;

import android.app.Activity;
import android.app.WallpaperManager;
import android.content.ActivityNotFoundException;
import android.content.ComponentName;
import android.content.Intent;
import android.app.WallpaperInfo;
import android.content.res.ColorStateList;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.widget.ImageView;
import android.widget.ScrollView;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/**
 * The app's one screen: load a composition file (.zip from the site: manifest.json + PNGs) and set the live wallpaper.
 * Opening a .zip with this app (file manager, browser downloads) loads it too.
 */
public class MainActivity extends Activity {
    static final int PICK = 1;
    static final long MAX_BYTES = 200L << 20;     // a composition is at most a few tens of MB; refuse anything far bigger
    // the site's colours (index.html :root)
    static final int BG = 0xFF0B1120, CARD = 0xFF1B2336, BORDER = 0xFF334155, FG = 0xFFF8FAFC, FG2 = 0xFF94A3B8,
            ACCENT = 0xFF22C55E, ON_ACCENT = 0xFF0F172A, BAD = 0xFFF87171;
    float dp;
    TextView state, detail, badge, pick, set;
    ImageView thumb;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        dp = getResources().getDisplayMetrics().density;
        getWindow().setStatusBarColor(BG);
        getWindow().setNavigationBarColor(BG);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(px(24), px(56), px(24), px(32));

        TextView brand = text("ASTRAE", 12, ACCENT, true);
        brand.setLetterSpacing(0.25f);
        TextView title = text("라이브 배경화면", 28, FG, true);
        title.setPadding(0, px(6), 0, px(4));
        TextView sub = text(getString(R.string.description), 15, FG2, false);

        // the loaded composition: its centre picture beside what it holds
        LinearLayout card = new LinearLayout(this);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setPadding(px(16), px(16), px(16), px(16));
        card.setBackground(round(CARD, 20, BORDER));
        thumb = new ImageView(this);
        thumb.setScaleType(ImageView.ScaleType.CENTER_CROP);
        thumb.setClipToOutline(true);
        thumb.setBackground(round(BG, 12, BORDER));
        card.addView(thumb, new LinearLayout.LayoutParams(px(84), px(182)));
        LinearLayout info = new LinearLayout(this);
        info.setOrientation(LinearLayout.VERTICAL);
        info.setPadding(px(16), 0, 0, 0);
        state = text("", 18, FG, true);
        detail = text("", 14, FG2, false);
        detail.setPadding(0, px(6), 0, 0);
        detail.setLineSpacing(px(3), 1);
        badge = text("배경화면으로 쓰는 중", 12, ACCENT, true);
        badge.setPadding(px(10), px(4), px(10), px(4));
        badge.setBackground(round(0x2622C55E, 999, 0));
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-2, -2);
        bl.topMargin = px(12);
        info.addView(state);
        info.addView(detail);
        info.addView(badge, bl);
        card.addView(info, new LinearLayout.LayoutParams(0, -2, 1));

        pick = button(v -> {
            Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                    .putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"application/zip", "application/x-zip-compressed", "application/octet-stream"});
            startActivityForResult(i, PICK);
        });
        set = button(v -> setWallpaper());
        set.setText("배경화면으로 지정");

        // how to use it, as three steps
        LinearLayout how = new LinearLayout(this);
        how.setOrientation(LinearLayout.VERTICAL);
        how.setPadding(px(20), px(18), px(20), px(18));
        how.setBackground(round(0xFF0F172A, 20, 0xFF1E293B));
        how.addView(text("사용 방법", 13, FG2, true));
        String[] steps = {"사이트에서 Android를 고르고 배경화면 파일 만들기를 눌러 구성 파일(.zip)을 받아요",
                "여기서 구성 파일 불러오기로 그 파일을 골라요",
                "배경화면으로 지정을 누르고 홈 화면 및 잠금 화면을 골라요"};
        for (int i = 0; i < steps.length; i++) {
            LinearLayout row = new LinearLayout(this);
            row.setPadding(0, px(12), 0, 0);
            row.setBaselineAligned(false);                    // else the number drops to the text's baseline and is cut off
            TextView n = text(String.valueOf(i + 1), 12, ACCENT, true);
            n.setGravity(Gravity.CENTER);
            n.setIncludeFontPadding(false);
            n.setBackground(round(0x2622C55E, 999, 0));
            row.addView(n, new LinearLayout.LayoutParams(px(22), px(22)));
            TextView t = text(steps[i], 14, FG, false);
            t.setPadding(px(12), px(1), 0, 0);
            t.setLineSpacing(px(2), 1);
            row.addView(t, new LinearLayout.LayoutParams(0, -2, 1));
            how.addView(row);
        }
        TextView note = text("구성을 바꿀 때는 새 파일을 다시 불러오기만 하면 돼요.", 13, FG2, false);
        note.setPadding(0, px(14), 0, 0);
        how.addView(note);

        root.addView(brand);
        root.addView(title);
        root.addView(sub);
        root.addView(card, margins(28));
        root.addView(pick, margins(20));
        root.addView(set, margins(10));
        root.addView(how, margins(28));
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(BG);
        scroll.addView(root);
        setContentView(scroll);

        Uri u = getIntent().getData();
        if (Intent.ACTION_VIEW.equals(getIntent().getAction()) && u != null) load(u);
        else showState(null);
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (badge != null) showActive();
    }

    int px(float v) {
        return Math.round(v * dp);
    }

    LinearLayout.LayoutParams margins(int top) {
        LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(-1, -2);
        l.topMargin = px(top);
        return l;
    }

    GradientDrawable round(int color, float r, int stroke) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(r * dp);
        if (stroke != 0) g.setStroke(Math.max(1, px(1)), stroke);
        return g;
    }

    TextView text(String s, int sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextColor(color);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    TextView button(View.OnClickListener on) {
        TextView b = text("", 16, FG, true);
        b.setGravity(Gravity.CENTER);
        b.setMinHeight(px(56));
        b.setClickable(true);
        b.setFocusable(true);
        b.setOnClickListener(on);
        return b;
    }

    /** The one to press next is filled with the accent colour, the other is outlined. */
    void style(TextView b, boolean main) {
        b.setTextColor(main ? ON_ACCENT : FG);
        b.setBackground(new RippleDrawable(ColorStateList.valueOf(main ? 0x33000000 : 0x22FFFFFF),
                round(main ? ACCENT : CARD, 16, main ? 0 : BORDER), null));
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (req == PICK && res == RESULT_OK && data != null && data.getData() != null) load(data.getData());
    }

    void showState(String err) {
        boolean has = false;
        Bitmap pic = null;
        try {
            JSONObject m = LensWallpaper.manifest(this);
            JSONObject lock = m.getJSONObject("normal");
            JSONArray fr = lock.getJSONArray("frames");
            boolean ch = lock.optJSONObject("character") != null;
            JSONObject home = m.optJSONObject("home");
            state.setText("구성을 불러왔어요");
            detail.setText(("ipad".equals(m.optString("target")) ? "아이패드 (가로)" : "아이폰 (세로)")
                    + "\n잠금화면: " + (ch ? "영지선언" : fr.length() > 1 ? "그림 " + fr.length() + "장 (기울이기)" : "그림 1장")
                    + "\n홈 화면: " + (home != null ? "홈 그림" : "잠금화면 그대로"));
            String f = null;                                       // the picture at rest: pos 0, else the first, else home
            for (int i = 0; i < fr.length(); i++) if (fr.getJSONObject(i).optInt("pos", 9) == 0 || f == null) f = fr.getJSONObject(i).optString("file", f);
            if (f == null && home != null) f = home.optString("file", null);
            File d = LensWallpaper.dir(this);
            if (ch) {                                              // the character as the lock screen shows it at rest
                int w = px(84), h = px(182);
                pic = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
                new LensWallpaper.Ch(name -> new FileInputStream(new File(d, name)), lock.getJSONObject("character"), w, h).draw(new Canvas(pic), 0);
            } else if (f != null) pic = thumbnail(new File(d, f));
            has = true;
        } catch (Exception e) {
            state.setText("아직 불러온 구성이 없어요");
            detail.setText("사이트에서 만든 구성 파일(.zip)을 불러와 주세요.");
        }
        if (err != null) {
            state.setText("불러오지 못했어요");
            detail.setText(err);
        }
        state.setTextColor(err != null ? BAD : FG);
        thumb.setImageBitmap(pic);
        pick.setText(has ? "다른 구성 파일 불러오기" : "구성 파일 불러오기");
        style(pick, !has);
        style(set, has);
        set.setEnabled(has);
        set.setAlpha(has ? 1 : 0.4f);
        showActive();
    }

    void showActive() {
        WallpaperInfo w = WallpaperManager.getInstance(this).getWallpaperInfo();
        badge.setVisibility(w != null && getPackageName().equals(w.getPackageName()) ? View.VISIBLE : View.GONE);
    }

    /** A small copy of a picture for the card, decoded at a fraction of its size. */
    Bitmap thumbnail(File f) {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        BitmapFactory.decodeFile(f.getPath(), o);
        o.inJustDecodeBounds = false;
        o.inSampleSize = Math.max(1, Integer.highestOneBit(Math.max(1, o.outWidth / px(84))));
        return BitmapFactory.decodeFile(f.getPath(), o);
    }

    /** Unpack the zip into a fresh folder, check it, then swap it in for the current composition. */
    void load(Uri uri) {
        state.setText("불러오는 중...");
        state.setTextColor(FG);
        detail.setText("");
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
                err = "사이트에서 Android로 만든 구성 파일(.zip)인지 확인해 주세요. (" + e.getMessage() + ")";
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

    void setWallpaper() {
        try {
            startActivity(new Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER)
                    .putExtra(WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT, new ComponentName(this, LensWallpaper.class)));
        } catch (ActivityNotFoundException e) {
            startActivity(new Intent(WallpaperManager.ACTION_LIVE_WALLPAPER_CHOOSER));
        }
    }
}
