package com.duellinks.dmoverlay

import android.annotation.SuppressLint
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.webkit.WebSettings
import android.webkit.WebView
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity

class MainActivity : AppCompatActivity() {

    private lateinit var statusText: TextView
    private lateinit var menuContainer: LinearLayout
    private lateinit var fullWebView: WebView

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor("#141210"))
            setPadding(48, 64, 48, 48)
        }

        menuContainer = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
        }

        val title = TextView(this).apply {
            text = "DARK MAGICIAN OVERLAY"
            textSize = 20f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.parseColor("#FF8A3D"))
            gravity = Gravity.CENTER
            setPadding(0, 0, 0, 16)
        }

        val subtitle = TextView(this).apply {
            text = "Combo Guide + Simulator Live untuk Duel Links\n(!tachi Cloudy City #81 & Coolsy101)"
            textSize = 13f
            setTextColor(Color.parseColor("#B8AFA3"))
            gravity = Gravity.CENTER
            setPadding(0, 0, 0, 36)
        }

        statusText = TextView(this).apply {
            textSize = 13f
            setTextColor(Color.parseColor("#FFD166"))
            gravity = Gravity.CENTER
            setPadding(0, 0, 0, 24)
        }

        val btnPerm = makeButton("1. Aktifkan Izin Overlay (Display over apps)", "#27211B", "#F5EFE8") {
            val intent = Intent(
                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:$packageName")
            )
            startActivity(intent)
        }

        val btnStart = makeButton("2. Jalankan Floating Overlay", "#FF8A3D", "#2A1503") {
            if (!Settings.canDrawOverlays(this)) {
                Toast.makeText(this, "Aktifkan izin Display over other apps dulu!", Toast.LENGTH_SHORT).show()
                val intent = Intent(
                    Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:$packageName")
                )
                startActivity(intent)
                return@makeButton
            }
            val svc = Intent(this, OverlayService::class.java)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                startForegroundService(svc)
            } else {
                startService(svc)
            }
            moveTaskToBack(true)
        }

        val btnStop = makeButton("Tutup Floating Overlay", "#27211B", "#FF6B5E") {
            stopService(Intent(this, OverlayService::class.java))
            Toast.makeText(this, "Overlay dimatikan", Toast.LENGTH_SHORT).show()
        }

        val btnFullscreen = makeButton("Buka Mode Fullscreen / Split-Screen", "#1E1A16", "#3DDC84") {
            menuContainer.visibility = View.GONE
            fullWebView.visibility = View.VISIBLE
            fullWebView.loadUrl("file:///android_asset/web/index.html")
        }

        menuContainer.addView(title)
        menuContainer.addView(subtitle)
        menuContainer.addView(statusText)
        menuContainer.addView(btnPerm)
        menuContainer.addView(btnStart)
        menuContainer.addView(btnStop)
        menuContainer.addView(btnFullscreen)

        fullWebView = WebView(this).apply {
            visibility = View.GONE
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = true
            settings.cacheMode = WebSettings.LOAD_NO_CACHE
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.MATCH_PARENT
            )
        }

        root.addView(menuContainer)
        root.addView(fullWebView)
        setContentView(root)
    }

    override fun onResume() {
        super.onResume()
        val granted = Settings.canDrawOverlays(this)
        statusText.text = if (granted) {
            "Status Izin Overlay: AKTIF ✓"
        } else {
            "Status Izin Overlay: BELUM AKTIF (klik tombol 1)"
        }
        statusText.setTextColor(
            Color.parseColor(if (granted) "#3DDC84" else "#FFD166")
        )
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (fullWebView.visibility == View.VISIBLE) {
            fullWebView.visibility = View.GONE
            menuContainer.visibility = View.VISIBLE
        } else {
            super.onBackPressed()
        }
    }

    private fun makeButton(label: String, bgHex: String, fgHex: String, onClick: () -> Unit): Button {
        return Button(this).apply {
            text = label
            isAllCaps = false
            textSize = 14f
            setTypeface(null, Typeface.BOLD)
            setBackgroundColor(Color.parseColor(bgHex))
            setTextColor(Color.parseColor(fgHex))
            setPadding(32, 28, 32, 28)
            val lp = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
            lp.setMargins(0, 0, 0, 20)
            layoutParams = lp
            setOnClickListener { onClick() }
        }
    }
}
