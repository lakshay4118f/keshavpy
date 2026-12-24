[app]
title = Home Ease
package.name = homeease
package.domain = org.homeease
source.dir = .
source.include_exts = py,html,css,jpg,png
version = 1.0
requirements = python3,flask
orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.accept_sdk_license = True
android.api = 33
android.minapi = 21
android.build_tools_version = 35.0.0
android.archs = arm64-v8a, armeabi-v7a
p4a.bootstrap = webview
p4a.port = 5000

[buildozer]
log_level = 2
