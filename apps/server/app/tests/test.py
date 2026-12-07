from pypipertts import PyPiper
import json,os,logging,queue,json,pyttsx3,subprocess,os,asyncio,uuid
# 初始化 Piper 实例
from pydub import AudioSegment
from pydub.playback import play



MODEL_PATH = '../model/piper/zh_CN-huayan-medium.onnx'
OUTPUT_DIR = os.path.abspath('../../output/')  # 使用绝对路径

# 确保输出目录存在
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)


# 同步版本的 TTS 生成
def synthesize_text_sync(text: str, output_file: str):
    try:
        # 调用 piper 命令生成音频
        command = f"echo '{text}' | piper --model {MODEL_PATH} --output_file {output_file}"
        print(command)
        result = subprocess.run(
            #['echo', text, '|', 'piper', '--model', MODEL_PATH, '--output_file', output_file],
            command,
            check=True, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )

        # 打印 piper 命令的输出（标准输出和标准错误）
        print(f"piper stdout: {result.stdout.decode()}")
        print(f"piper stderr: {result.stderr.decode()}")

        if not os.path.exists(output_file):
            raise FileNotFoundError(f"音频文件未生成: {output_file}")
        else:
            # 加载音频文件
            song = AudioSegment.from_wav(output_file)

            # 播放音频文件
            play(song)
    except subprocess.CalledProcessError as e:
        print(f"piper 命令执行失败: {e.stderr.decode()}")
if __name__ == "__main__":
    text = "你好，世界！"
    output_file = os.path.join(OUTPUT_DIR, "output.wav")
    synthesize_text_sync(text, output_file)