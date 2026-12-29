package top.badhope.nodepulse;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.view.View;
import android.view.Window;
import android.webkit.DownloadListener;
import android.webkit.JavascriptInterface;
import android.webkit.URLUtil;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/**
 * NodePulse 安卓客户端：轻量 WebView 壳，加载 https://nodepulse.badhope.top/。
 * 仅申请 INTERNET 权限；不收集设备信息、不内置统计 SDK、不代理流量。
 */
public class MainActivity extends Activity {
    private static final String HOME_URL = "https://nodepulse.badhope.top/";
    private static final String APP_VERSION = BuildConfig.VERSION_NAME;
    private WebView webView;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        setContentView(R.layout.activity_main);

        Window window = getWindow();
        window.setStatusBarColor(Color.parseColor("#f3efe4"));
        window.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);

        webView = findViewById(R.id.webview);
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setSupportZoom(false);
        settings.setBuiltInZoomControls(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setSafeBrowsingEnabled(true);
        settings.setUserAgentString(settings.getUserAgentString() + " NodePulseAndroid/" + APP_VERSION);
        webView.setBackgroundColor(Color.parseColor("#f3efe4"));
        webView.setOverScrollMode(View.OVER_SCROLL_NEVER);
        webView.addJavascriptInterface(new JsBridge(), "NodePulseAndroid");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return handleUrl(request.getUrl());
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                View splash = findViewById(R.id.splash);
                if (splash != null) splash.setVisibility(View.GONE);
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request != null && request.isForMainFrame()) {
                    View splash = findViewById(R.id.splash);
                    if (splash != null) splash.setVisibility(View.GONE);
                    showOfflinePage(view, "请检查手机网络，或关掉代理后再试一次。");
                }
            }

            @Override
            public void onReceivedHttpError(WebView view, WebResourceRequest request, WebResourceResponse errorResponse) {
                if (request != null && request.isForMainFrame() && errorResponse != null && errorResponse.getStatusCode() >= 500) {
                    View splash = findViewById(R.id.splash);
                    if (splash != null) splash.setVisibility(View.GONE);
                    showOfflinePage(view, "站点暂时返回 " + errorResponse.getStatusCode() + "，请稍后点「重新加载」再试。");
                }
            }
        });

        webView.setDownloadListener(new DownloadListener() {
            @Override
            public void onDownloadStart(String url, String userAgent, String contentDisposition, String mimetype, long contentLength) {
                if (url == null || url.startsWith("blob:") || url.startsWith("data:")) {
                    toast("请在页面上使用「下载」或「复制」按钮");
                    return;
                }
                try {
                    String fileName = URLUtil.guessFileName(url, contentDisposition, mimetype);
                    if (fileName == null || fileName.trim().isEmpty()) fileName = "nodepulse-download.yaml";
                    DownloadManager.Request req = new DownloadManager.Request(Uri.parse(url));
                    req.setMimeType(mimetype == null || mimetype.trim().isEmpty() ? "application/octet-stream" : mimetype);
                    req.addRequestHeader("User-Agent", userAgent);
                    req.setTitle(fileName);
                    req.setDescription("NodePulse 订阅文件");
                    req.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                    if (Build.VERSION.SDK_INT >= 29) {
                        req.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, fileName);
                    } else {
                        req.setDestinationInExternalFilesDir(MainActivity.this, Environment.DIRECTORY_DOWNLOADS, fileName);
                    }
                    DownloadManager dm = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
                    if (dm != null) {
                        dm.enqueue(req);
                        toast("开始下载 " + fileName);
                    } else {
                        openExternal(Uri.parse(url));
                    }
                } catch (Exception e) {
                    toast("下载失败，请打开浏览器下载");
                }
            }
        });

        if (savedInstanceState == null) {
            webView.loadUrl(HOME_URL);
        } else {
            webView.restoreState(savedInstanceState);
        }
    }

    private boolean handleUrl(Uri uri) {
        if (uri == null) return false;
        String scheme = uri.getScheme() == null ? "" : uri.getScheme().toLowerCase();
        String host = uri.getHost() == null ? "" : uri.getHost().toLowerCase();
        if ("http".equals(scheme) || "https".equals(scheme)) {
            if ("nodepulse.badhope.top".equals(host) || "nodepulse.pages.dev".equals(host)) return false; // 留在 WebView 内
            openExternal(uri);
            return true;
        }
        // clash:// / mihomo:// 等交给外部客户端处理
        if (scheme.startsWith("clash") || scheme.startsWith("mihomo") || scheme.startsWith("sn")) {
            if (openExternal(uri)) toast("正在唤起 Clash 客户端…");
            else toast("未安装支持 clash:// 的客户端，请复制订阅链接手动导入");
            return true;
        }
        if ("mailto".equals(scheme) || "tel".equals(scheme)) {
            openExternal(uri);
            return true;
        }
        if ("about".equals(scheme) || "data".equals(scheme) || "blob".equals(scheme)) return false;
        openExternal(uri);
        return true;
    }

    private boolean openExternal(Uri uri) {
        try {
            Intent intent = new Intent(Intent.ACTION_VIEW, uri);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(intent);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private void showOfflinePage(WebView view, String message) {
        String escaped = message.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;");
        String html = "<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
                + "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
                + "<title>暂时连不上 NodePulse</title></head>"
                + "<body style=\"margin:0;background:#f3efe4;color:#17352d;font-family:sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh;text-align:center;padding:24px;box-sizing:border-box;\">"
                + "<div><h1 style=\"font-size:24px;\">暂时连不上 NodePulse</h1>"
                + "<p style=\"color:#75847b;line-height:1.8;\">" + escaped + "</p>"
                + "<button onclick=\"location.href='" + HOME_URL + "'\" style=\"border:0;border-radius:999px;background:#c45a38;color:#fff8ee;padding:12px 22px;font-size:15px;font-weight:700;\">重新加载</button>"
                + "</div></body></html>";
        view.loadDataWithBaseURL(HOME_URL, html, "text/html", "utf-8", null);
    }

    private void toast(final String msg) {
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                Toast.makeText(MainActivity.this, msg, Toast.LENGTH_SHORT).show();
            }
        });
    }

    /** 暴露给站点页面的最小 JS 桥：版本查询、外部链接、保存定制订阅、复制。 */
    private class JsBridge {
        @JavascriptInterface
        public String appVersion() {
            return APP_VERSION;
        }

        @JavascriptInterface
        public void openExternal(String url) {
            if (url == null) return;
            try {
                Uri uri = Uri.parse(url);
                String scheme = uri.getScheme() == null ? "" : uri.getScheme().toLowerCase();
                if ("https".equals(scheme) || "http".equals(scheme)) {
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            MainActivity.this.openExternal(uri);
                        }
                    });
                }
            } catch (Exception ignored) {
            }
        }

        @JavascriptInterface
        public void shareText(final String text) {
            if (text == null || text.trim().isEmpty()) return;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        Intent send = new Intent(Intent.ACTION_SEND);
                        send.setType("text/plain");
                        send.putExtra(Intent.EXTRA_TEXT, text);
                        startActivity(Intent.createChooser(send, "分享 NodePulse"));
                    } catch (Exception ignored) {
                    }
                }
            });
        }

        @JavascriptInterface
        public void copyText(String text) {
            try {
                ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                if (cm != null) {
                    cm.setPrimaryClip(ClipData.newPlainText("NodePulse", text == null ? "" : text));
                    toast("已复制到剪贴板");
                }
            } catch (Exception ignored) {
            }
        }

        @JavascriptInterface
        public boolean saveFile(String filename, String content) {
            String name = filename == null ? "nodepulse-custom.yaml" : filename.replaceAll("[^A-Za-z0-9._-]", "_");
            if (name.isEmpty() || ".".equals(name) || "..".equals(name)) name = "nodepulse-custom.yaml";
            String data = content == null ? "" : content;
            Uri mediaUri = null;
            boolean legacy = Build.VERSION.SDK_INT < 29;
            try {
                if (!legacy) {
                    ContentValues values = new ContentValues();
                    values.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                    String mime = name.endsWith(".json") ? "application/json" : (name.endsWith(".txt") ? "text/plain" : "text/yaml");
                    values.put(MediaStore.MediaColumns.MIME_TYPE, mime);
                    values.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                    values.put(MediaStore.MediaColumns.IS_PENDING, 1);
                    mediaUri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                    if (mediaUri == null) throw new IOException("MediaStore insert returned null");
                    try (OutputStream os = getContentResolver().openOutputStream(mediaUri)) {
                        if (os == null) throw new IOException("openOutputStream returned null");
                        os.write(data.getBytes(StandardCharsets.UTF_8));
                        os.flush();
                    }
                    ContentValues done = new ContentValues();
                    done.put(MediaStore.MediaColumns.IS_PENDING, 0);
                    getContentResolver().update(mediaUri, done, null, null);
                    mediaUri = null;
                } else {
                    File dir = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
                    if (dir == null) dir = getFilesDir();
                    if (!dir.exists() && !dir.mkdirs()) throw new IOException("cannot create download dir");
                    File out = new File(dir, name);
                    try (FileOutputStream fos = new FileOutputStream(out)) {
                        fos.write(data.getBytes(StandardCharsets.UTF_8));
                        fos.flush();
                    }
                }
                toast(legacy ? "已保存到应用下载目录：" + name : "已保存到「下载」目录：" + name);
                return true;
            } catch (Exception e) {
                if (mediaUri != null) {
                    try { getContentResolver().delete(mediaUri, null, null); } catch (Exception ignored) {}
                }
                toast("保存失败，请使用「复制」");
                return false;
            }
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        if (webView != null) webView.saveState(outState);
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (webView != null) {
            webView.removeJavascriptInterface("NodePulseAndroid");
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}