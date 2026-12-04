



from apps.server.app.routes.pypipertts import PyPiper
# Initialize Piper TTS
piper = PyPiper()
# Set a voice model (downloads automatically if missing)
piper.set_model("zh_CN-huayan-medium")
# Speak the text
piper.say("你好。")