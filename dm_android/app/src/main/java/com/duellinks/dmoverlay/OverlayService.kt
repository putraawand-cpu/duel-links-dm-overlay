package com.duellinks.dmoverlay

import android.annotation.SuppressLint
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.os.IBinder
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.webkit.WebSettings
import android.webkit.WebView
import android.widget.LinearLayout
import android.widget.TextView
import kotlin.math.abs

class OverlayService : Service() {

    private lateinit var wm: WindowManager
    private lateinit var bubbleView: TextView
    private lateinit var bubbleParams: WindowManager.LayoutParams
    private lateinit var panelView: LinearLayout
    private lateinit var panelParams: WindowManager.LayoutParams
    private var isExpanded = false
    private val alphas = floatArrayOf(0.95f, 0.78f, 0.58f)
    private var alphaIdx = 0
    private val sizeLabels = arrayOf("Mini", "Sedang", "Besar")
    private var sizeIdx = 0

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        startAsForeground()
        wm = getSystemService(WINDOW_SERVICE) as WindowManager
        setupBubble()
        setupPanel()
        wm.addView(bubbleView, bubbleParams)
    }

    private fun startAsForeground() {
        val chId = "dm_overlay_channel"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val ch = NotificationChannel(chId, "DM Overlay", NotificationManager.IMPORTANCE_LOW)
            getSystemService(NotificationManager::class.java).createNotificationChannel(ch)
        }
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, chId)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }
        val notif = builder
            .setContentTitle("Dark Magician Overlay")
            .setContentText("Ketuk bubble DM untuk buka/tutup panduan combo")
            .setSmallIcon(android.R.drawable.ic_menu_compass)
            .build()
        startForeground(101, notif)
    }

    private fun overlayType(): Int {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }
    }

    @SuppressLint("ClickableViewAccessibility")
    private fun setupBubble() {
        val sizePx = dp(52)
        bubbleView = TextView(this).apply {
            text = "DM"
            textSize = 15f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.parseColor("#2A1503"))
            gravity = Gravity.CENTER
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.parseColor("#FF8A3D"))
                setStroke(dp(2), Color.parseColor("#F5EFE8"))
            }
        }
        bubbleParams = WindowManager.LayoutParams(
            sizePx, sizePx,
            overlayType(),
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = 24
            y = 220
        }

        var startX = 0
        var startY = 0
        var touchX = 0f
        var touchY = 0f
        bubbleView.setOnTouchListener { _, ev ->
            when (ev.action) {
                MotionEvent.ACTION_DOWN -> {
                    startX = bubbleParams.x
                    startY = bubbleParams.y
                    touchX = ev.rawX
                    touchY = ev.rawY
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    bubbleParams.x = startX + (ev.rawX - touchX).toInt()
                    bubbleParams.y = startY + (ev.rawY - touchY).toInt()
                    wm.updateViewLayout(bubbleView, bubbleParams)
                    true
                }
                MotionEvent.ACTION_UP -> {
                    if (abs(ev.rawX - touchX) < 12 && abs(ev.rawY - touchY) < 12) {
                        toggleExpand(true)
                    }
                    true
                }
                else -> false
            }
        }
    }

    private fun panelSizeFor(idx: Int): Pair<Int, Int> {
        val dm = resources.displayMetrics
        return when (idx) {
            0 -> Pair((dm.widthPixels * 0.94f).toInt(), minOf(dp(270), (dm.heightPixels * 0.38f).toInt()))
            1 -> Pair(minOf(dp(320), (dm.widthPixels * 0.92f).toInt()), minOf(dp(390), (dm.heightPixels * 0.54f).toInt()))
            else -> Pair(minOf(dp(340), (dm.widthPixels * 0.94f).toInt()), minOf(dp(540), (dm.heightPixels * 0.76f).toInt()))
        }
    }

    @SuppressLint("SetJavaScriptEnabled", "ClickableViewAccessibility")
    private fun setupPanel() {
        val (wPx, hPx) = panelSizeFor(sizeIdx)

        panelView = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = GradientDrawable().apply {
                setColor(Color.parseColor("#141210"))
                setStroke(dp(1), Color.parseColor("#332A21"))
                cornerRadius = dp(10).toFloat()
            }
            alpha = alphas[alphaIdx]
        }

        val header = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setBackgroundColor(Color.parseColor("#1E1A16"))
            setPadding(dp(10), dp(6), dp(8), dp(6))
        }

        val title = TextView(this).apply {
            text = "DARK MAGICIAN OVERLAY"
            textSize = 12f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.parseColor("#FF8A3D"))
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
        }

        val btnSize = makeHeaderBtn(sizeLabels[sizeIdx], "#3DDC84") { btn ->
            sizeIdx = (sizeIdx + 1) % sizeLabels.size
            val (nw, nh) = panelSizeFor(sizeIdx)
            panelParams.width = nw
            panelParams.height = nh
            wm.updateViewLayout(panelView, panelParams)
            btn.text = sizeLabels[sizeIdx]
        }

        val btnAlpha = makeHeaderBtn("95%", "#B8AFA3") { btn ->
            alphaIdx = (alphaIdx + 1) % alphas.size
            panelView.alpha = alphas[alphaIdx]
            btn.text = "${(alphas[alphaIdx] * 100).toInt()}%"
        }

        val btnMin = makeHeaderBtn("—", "#F5EFE8") {
            toggleExpand(false)
        }

        val btnClose = makeHeaderBtn("✕", "#FF6B5E") {
            stopSelf()
        }

        header.addView(title)
        header.addView(btnSize)
        header.addView(btnAlpha)
        header.addView(btnMin)
        header.addView(btnClose)

        val webView = WebView(this).apply {
            isFocusable = true
            isFocusableInTouchMode = true
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = true
            settings.cacheMode = WebSettings.LOAD_NO_CACHE
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f
            )
            loadUrl("file:///android_asset/web/index.html")
        }

        panelView.addView(header)
        panelView.addView(webView)

        panelParams = WindowManager.LayoutParams(
            wPx, hPx,
            overlayType(),
            WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = 20
            y = 100
        }

        var startX = 0
        var startY = 0
        var touchX = 0f
        var touchY = 0f
        header.setOnTouchListener { _, ev ->
            when (ev.action) {
                MotionEvent.ACTION_DOWN -> {
                    startX = panelParams.x
                    startY = panelParams.y
                    touchX = ev.rawX
                    touchY = ev.rawY
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    panelParams.x = startX + (ev.rawX - touchX).toInt()
                    panelParams.y = startY + (ev.rawY - touchY).toInt()
                    wm.updateViewLayout(panelView, panelParams)
                    true
                }
                else -> false
            }
        }
    }

    private fun makeHeaderBtn(label: String, colorHex: String, onClick: (TextView) -> Unit): TextView {
        return TextView(this).apply {
            text = label
            textSize = 12f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.parseColor(colorHex))
            setPadding(dp(10), dp(4), dp(10), dp(4))
            setOnClickListener { onClick(this) }
        }
    }

    private fun toggleExpand(expand: Boolean) {
        if (expand == isExpanded) return
        isExpanded = expand
        if (expand) {
            wm.removeView(bubbleView)
            wm.addView(panelView, panelParams)
        } else {
            wm.removeView(panelView)
            wm.addView(bubbleView, bubbleParams)
        }
    }

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    override fun onDestroy() {
        super.onDestroy()
        try {
            if (isExpanded) wm.removeView(panelView) else wm.removeView(bubbleView)
        } catch (_: Exception) {
        }
    }
}
