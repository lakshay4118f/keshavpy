import webview
from app import app

webview.create_window("Home Ease", app, width=450, height=850)
webview.start(private_mode=False)
