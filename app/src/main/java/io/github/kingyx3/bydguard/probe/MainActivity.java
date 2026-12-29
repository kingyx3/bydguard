package io.github.kingyx3.bydguard.probe;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

public final class MainActivity extends Activity {
    private static final int BACKGROUND = Color.rgb(17, 31, 42);
    private static final int PANEL = Color.rgb(27, 46, 58);
    private static final int PRIMARY = Color.rgb(240, 248, 250);
    private static final int MUTED = Color.rgb(174, 196, 207);
    private static final int ACCENT = Color.rgb(81, 223, 192);

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setBackgroundColor(BACKGROUND);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(24), dp(24), dp(24), dp(24));
        scroll.addView(root, new ScrollView.LayoutParams(-1, -2));
        TextView title = text("BYDGuard", 27, PRIMARY, true);
        root.addView(title);
        TextView subtitle = text("PROBE  /  " + BuildConfig.VERSION_NAME, 14, MUTED, true);
        root.addView(subtitle);
        space(root, 20);
        LinearLayout status = panel();
        status.addView(text(getString(R.string.launch_success), 22, ACCENT, true));
        space(status, 8);
        status.addView(text(getString(R.string.launch_detail), 16, PRIMARY, false));
        root.addView(status);
        space(root, 16);
        root.addView(text("Device compatibility", 20, PRIMARY, true));
        space(root, 10);

        String android = Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + ")";
        String abis = TextUtils.join(", ", Build.SUPPORTED_ABIS);
        String[] labels = {"Android", "CPU architectures", "Manufacturer", "Model", "Build display"};
        String[] values = {android, abis, Build.MANUFACTURER, Build.MODEL, Build.DISPLAY};
        LinearLayout info = panel();
        StringBuilder report = new StringBuilder("BYDGuard Probe ").append(BuildConfig.VERSION_NAME)
            .append("\nLaunch: successful\n");
        for (int i = 0; i < labels.length; i++) {
            String value = TextUtils.isEmpty(values[i]) ? "Unavailable" : values[i];
            info.addView(text(labels[i], 14, MUTED, true));
            TextView valueView = text(value, 18, PRIMARY, false);
            valueView.setTextIsSelectable(true);
            info.addView(valueView);
            report.append(labels[i]).append(": ").append(value).append("\n");
            if (i < labels.length - 1) space(info, 14);
        }
        root.addView(info);
        space(root, 14);
        LinearLayout authorization = panel();
        authorization.addView(text("Authorization assistant", 20, PRIMARY, true));
        space(authorization, 6);
        authorization.addView(text("Select the screen you observed. This does not authorize ADB or modify firmware.", 16, MUTED, false));
        final String[] labelsAuth = {"Not sure", "IMEI/password screen", "QR authorization screen", "ADB already authorized"};
        final String[] route = {
            "Identify the verification type using the vehicle's supported settings or service channel.",
            "Complete supported verification with an authorized credential on the head unit. Then use BYDGuard Installer on a computer.",
            "Complete manufacturer-supported QR verification. A downgrade for this build is not verified; do not flash it.",
            "Use the desktop installer to verify the connection and install the official APKs."
        };
        final int[] selected = {0};
        RadioGroup options = new RadioGroup(this);
        options.setOrientation(LinearLayout.VERTICAL);
        for (int i = 0; i < labelsAuth.length; i++) {
            RadioButton item = new RadioButton(this);
            item.setId(View.generateViewId());
            item.setText(labelsAuth[i]);
            item.setTextColor(PRIMARY);
            item.setButtonTintList(ColorStateList.valueOf(ACCENT));
            item.setMinHeight(dp(48));
            options.addView(item);
        }
        TextView next = text(route[0], 16, PRIMARY, false);
        options.setOnCheckedChangeListener((group, checkedId) -> {
            for (int i = 0; i < group.getChildCount(); i++) {
                if (group.getChildAt(i).getId() == checkedId) {
                    selected[0] = i;
                    next.setText(route[i]);
                    break;
                }
            }
        });
        options.check(options.getChildAt(0).getId());
        authorization.addView(options);
        space(authorization, 8);
        authorization.addView(next);
        root.addView(authorization);
        space(root, 14);
        Button copy = new Button(this);
        copy.setText(R.string.copy_report);
        copy.setAllCaps(false);
        copy.setTextColor(BACKGROUND);
        copy.setTextSize(16);
        copy.setBackgroundTintList(ColorStateList.valueOf(ACCENT));
        copy.setMinHeight(dp(54));
        copy.setOnClickListener(v -> {
            ClipboardManager clipboard = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            if (clipboard != null) {
                clipboard.setPrimaryClip(ClipData.newPlainText("BYDGuard Probe report", report.toString() + "Observed authorization: " + labelsAuth[selected[0]] + "\n"));
                Toast.makeText(this, R.string.report_copied, Toast.LENGTH_SHORT).show();
            }
        });
        root.addView(copy, new LinearLayout.LayoutParams(-1, -2));
        space(root, 12);
        root.addView(text(getString(R.string.privacy_note), 15, MUTED, false));
        setContentView(scroll);
    }

    private LinearLayout panel() {
        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(18), dp(18), dp(18), dp(18));
        GradientDrawable background = new GradientDrawable();
        background.setColor(PANEL);
        background.setCornerRadius(dp(14));
        panel.setBackground(background);
        panel.setLayoutParams(new LinearLayout.LayoutParams(-1, -2));
        return panel;
    }

    private TextView text(String content, int sp, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(content);
        view.setTextColor(color);
        view.setTextSize(sp);
        view.setGravity(Gravity.START);
        view.setLineSpacing(dp(2), 1.0f);
        if (bold) view.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        return view;
    }

    private void space(LinearLayout parent, int height) {
        parent.addView(new View(this), new LinearLayout.LayoutParams(-1, dp(height)));
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
