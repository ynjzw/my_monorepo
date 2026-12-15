from fastapi import APIRouter,HTTPException
from fastapi.responses import FileResponse
from vosk import Model, KaldiRecognizer
from ollama import chat,ChatResponse
from pathlib import Path
from schemas import FilterRule,FilePathInput,QuestionInput,TripleResponse,TextInput,SynthesizeRequest,WeatherGreetingRequest
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parse_api 
from langchain_core.prompts import ChatPromptTemplate
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
import json,os,logging,queue,json,pyttsx3,subprocess,os,asyncio,uuid
import re,secrets,requests
import sounddevice as sd
from pydub import AudioSegment
from pydub.playback import play
app=APIRouter()
CHROMA_DB_PATH = "/home/jack/chroma_db"
logger=logging.getLogger(__name__)

# MODEL_PATH = './model/zh_CN-huayan-x_low.onnx'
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
        
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate speech: {str(e)}")

# 异步版本的 TTS 生成
async def synthesize_text_async(text: str, output_file: str):
    try:
        # 使用异步方式调用 piper 命令生成音频
        process = await asyncio.create_subprocess_exec(
            'echo', text, '|', 'piper', '--model', MODEL_PATH, '--output_file', output_file,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        # 打印 piper 命令的输出（标准输出和标准错误）
        print(f"piper stdout: {stdout.decode()}")
        print(f"piper stderr: {stderr.decode()}")

        if process.returncode != 0 or not os.path.exists(output_file):
            raise FileNotFoundError(f"音频文件未生成: {output_file}")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate speech: {str(e)}")

WEATHER_DESCRIPTIONS = {
    0: "晴朗",
    1: "大致晴朗",
    2: "局部多云",
    3: "阴天",
    45: "有雾",
    48: "有雾凇",
    51: "毛毛雨",
    53: "中等毛毛雨",
    55: "较强毛毛雨",
    56: "冻毛毛雨",
    57: "较强冻毛毛雨",
    61: "小雨",
    63: "中雨",
    65: "大雨",
    66: "冻雨",
    67: "强冻雨",
    71: "小雪",
    73: "中雪",
    75: "大雪",
    77: "雪粒",
    80: "零星阵雨",
    81: "中等阵雨",
    82: "强阵雨",
    85: "零星阵雪",
    86: "强阵雪",
    95: "雷雨",
    96: "雷雨并伴有小冰雹",
    99: "强雷雨并伴有冰雹",
}

GREETING_STYLES = (
    "像一位熟悉当地天气的老朋友，亲切又自然",
    "带一点轻松幽默，但不要刻意讲段子",
    "用有画面感的短句，像电影开场",
    "温柔治愈，给人恰到好处的鼓励",
    "像一首简短的小诗，但避免陈词滥调",
    "俏皮灵动，适合年轻人的日常对话",
    "有一点奇思妙想，像从天气里发现了小惊喜",
    "简洁明快，像清晨收到的一条暖心消息",
    "带些生活气息，像邀请对方开始新的一天",
    "用新鲜的比喻表达天气感受，不要夸张",
    "沉静松弛，像提醒对方不必着急",
    "像一位元气满满的伙伴，积极但不说教",
)

def get_weather_for_address(address: str) -> tuple[str, dict, str]:
    try:
        geocoding_response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": address, "count": 1, "language": "zh", "format": "json"},
            timeout=10,
        )
        geocoding_response.raise_for_status()
        geocoding_data = geocoding_response.json()
    except (requests.RequestException, ValueError) as error:
        logger.warning("Weather geocoding request failed: %s", error)
        raise HTTPException(status_code=502, detail="地址查询服务暂不可用") from error

    locations = geocoding_data.get("results", []) if isinstance(geocoding_data, dict) else None
    if not isinstance(locations, list):
        raise HTTPException(status_code=502, detail="地址查询服务返回了无效数据")
    if not locations:
        raise HTTPException(status_code=404, detail="未找到该地址对应的地点")

    location = locations[0]
    if not isinstance(location, dict):
        raise HTTPException(status_code=502, detail="地址查询服务返回了无效地点")
    latitude = location.get("latitude")
    longitude = location.get("longitude")
    if latitude is None or longitude is None:
        raise HTTPException(status_code=502, detail="地址查询服务未返回有效坐标")

    location_name = ", ".join(
        part
        for part in (location.get("name"), location.get("admin1"), location.get("country"))
        if part
    )

    try:
        weather_response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,apparent_temperature,relative_humidity_2m,"
                    "is_day,precipitation,weather_code,wind_speed_10m"
                ),
                "timezone": "auto",
                "forecast_days": 1,
            },
            timeout=10,
        )
        weather_response.raise_for_status()
        weather_data = weather_response.json()
    except (requests.RequestException, ValueError) as error:
        logger.warning("Current weather request failed: %s", error)
        raise HTTPException(status_code=502, detail="天气服务暂不可用") from error

    current = weather_data.get("current") if isinstance(weather_data, dict) else None
    if not isinstance(current, dict) or "weather_code" not in current:
        raise HTTPException(status_code=502, detail="天气服务未返回有效天气数据")

    weather_code = current["weather_code"]
    description = WEATHER_DESCRIPTIONS.get(weather_code, "天气状况多变")
    return location_name, current, description

@app.post("/weather_greeting")
def weather_greeting(request: WeatherGreetingRequest):
    location_name, current, weather_description = get_weather_for_address(request.address)
    weather_summary = {
        "天气": weather_description,
        "气温": current.get("temperature_2m"),
        "体感温度": current.get("apparent_temperature"),
        "湿度": current.get("relative_humidity_2m"),
        "降水量": current.get("precipitation"),
        "风速": current.get("wind_speed_10m"),
        "白天": bool(current.get("is_day")),
    }
    style = secrets.choice(GREETING_STYLES)
    inspiration_id = secrets.randbelow(1_000_000_000)

    try:
        response: ChatResponse = chat(
            model="qwen2.5:3b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是一位富有创造力的中文问候语作家。根据用户提供的真实地点和天气，"
                        "写一句自然、贴切、令人愉快的当日问候。每次表达都要有新鲜感，"
                        "不要编造天气信息，不要输出分析、标题或引号，只输出问候语。"
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"地点：{location_name}\n当地时间：{current.get('time', '今天')}\n"
                        f"天气：{json.dumps(weather_summary, ensure_ascii=False)}\n"
                        f"创作风格：{style}\n本次灵感编号：{inspiration_id}\n"
                        "请写一句不超过60字的中文问候语。"
                    ),
                },
            ],
            options={"temperature": 1.15, "top_p": 0.95, "repeat_penalty": 1.2},
        )
        greeting = re.sub(
            r"<think>.*?</think>", "", response.message.content, flags=re.DOTALL
        ).strip().strip('"“”')
        if not greeting:
            raise ValueError("The language model returned an empty greeting")
    except Exception as error:
        logger.exception("Weather greeting generation failed")
        raise HTTPException(status_code=503, detail="问候语生成服务暂不可用") from error

    return {
        "address": request.address,
        "location": location_name,
        "weather": weather_summary,
        "greeting": greeting,
    }

@app.post("/synthesize/")
async def synthesize():
    text = weather_greeting['greeting']
    if not text:
        raise HTTPException(status_code=400, detail="Text is required")

    # 生成音频文件路径（绝对路径）
    # output_file = os.path.join(OUTPUT_DIR, 'welcome.wav')
    # 生成唯一的文件名，避免并发冲突
    unique_id = str(uuid.uuid4())  # 使用 UUID 生成唯一标识符
    output_file = os.path.join(OUTPUT_DIR, f"{unique_id}.wav")  # 生成唯一的文件名
    synthesize_text_sync(text, output_file)

    # 根据请求的模式选择同步或异步
    # if request.mode == 'sync':
    #     synthesize_text_sync(text, output_file)
    # elif request.mode == 'async':
    #     await synthesize_text_async(text, output_file)
    # else:
    #     raise HTTPException(status_code=400, detail="Invalid mode, must be 'sync' or 'async'")

    # 确保文件存在后再返回
    if not os.path.exists(output_file):
        raise HTTPException(status_code=500, detail=f"音频文件生成失败: {output_file}")
    else:
            # 加载音频文件
            song = AudioSegment.from_wav(output_file)

            # 播放音频文件
            play(song)


def apply_rule(rule: str, comment: str) -> bool:
    """
    简单规则解析：
    - 包含关键词xxx
    - 长度大于N
    - 长度小于N
    后续可扩展
    """
    rule = rule.strip()
    # 检测无意义文字
    meaningless_words = ["哈哈哈", "啦啦啦", "啊啊啊", "123456", "abcdef"]
    if rule == "无意义文字":
        # 1. 检查是否为常见无意义词
        for w in meaningless_words:
            if w in comment:
                return False
        # 2. 检查是否为单一字符重复
        if len(set(comment)) == 1 and len(comment) > 3:
            return False
        # 3. 检查是否为同一词语重复
        import re
        match = re.match(r"^(\w+)(\\1){2,}$", comment)
        if match:
            return False
        return True
    elif rule == "重复文字":
        # 检查是否为同一词语重复
        import re
        match = re.match(r"^(\w+)(\\1){2,}$", comment)
        if match:
            return False
        # 检查是否为单一字符重复
        if len(set(comment)) == 1 and len(comment) > 3:
            return False
        return True
    elif rule.startswith('包含关键词'):
        keyword = rule.replace('包含关键词', '').strip()
        return keyword in comment
    elif rule.startswith('长度大于'):
        try:
            n = int(rule.replace('长度大于', '').strip())
            return len(comment) > n
        except:
            return False
    elif rule.startswith('长度小于'):
        try:
            n = int(rule.replace('长度小于', '').strip())
            return len(comment) < n
        except:
            return False
    else:
        # 默认通过
        return True

@app.post('/filter_comment')
def filter_comment(rule_data: FilterRule):
    """
    根据规则描述过滤评论，返回是否通过筛选
    """
    result = apply_rule(rule_data.rule, rule_data.comment)
    return {"passed": result}

# AI评论筛选接口
@app.post('/ai_filter_comment')
def ai_filter_comment(rule_data: FilterRule):
    """
    使用AI模型，根据规则过滤评论，返回是否通过筛选
    """
    prompt = f"你是一个评论审核助手。请根据以下规则判断评论是否通过筛选。\n规则：{rule_data.rule}\n评论：{rule_data.comment}\n只回答True或False，不要解释。"
    try:
        response: ChatResponse = chat(messages=[{"role": "user", "content": prompt}])
        ai_result = response.message.content.strip()
        passed = ai_result.lower() == "true"
    except Exception as e:
        return {"error": str(e), "passed": False}
    return {"passed": passed}

@app.get("/speechtotext")
def speech_to_text():
    # 加载离线模型（确保模型路径正确）
    model_path = "../model/vosk-model-small-cn-0.22"  # 替换为你的模型文件夹路径
    
    model = Model(model_path)
    recognizer = KaldiRecognizer(model, 16000)  # 设置采样率为 16kHz
    audio_queue = queue.Queue()

    def callback(indata, frames, time, status):
        if status:
            logger.info(f"状态错误: {status}")
        audio_queue.put(bytes(indata))

    print("请开始说话...")
    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype="int16",
                           channels=1, callback=callback):
        while True:
            data = audio_queue.get()
            if recognizer.AcceptWaveform(data):
                result = recognizer.Result()
                result=json.loads(result)['text']
                result=result.replace(' ', '')
                return result
                break

@app.post("/chat")
def chat_with_ollama(text: str):
    engine=pyttsx3.init()
    print("欢迎使用 Ollama AI 对话功能！输入 '退出' 退出对话。")
    model = "deepseek-r1:1.5b"  # 使用的模型名称（确保已通过 Ollama 下载）
    # url = f"http://localhost:11434/api/chat"  # Ollama 本地 API 地址
    conversation = []  # 用于存储对话上下文

    while True:
        # 用户输入
        user_input=text
        if user_input.startswith("退出") :
            print("对话结束，再见！")
            engine.say("对话结束，再见！")
            engine.runAndWait()
            break
        else:
            print("你: ", user_input)

        # 添加用户消息到上下文
        
        conversation.append({"role": "user", "content": user_input})

        # 发送请求到 Ollama API
        response: ChatResponse = chat(model=model, stream=True, messages=[
            {"role": "system", "content": "你是一个友好的 AI 助手，随时准备回答用户的问题。"},
            {"role": "user", "content": user_input}
        ])

        # 实时输出 AI 回复
        print("AI: ", end="", flush=True)
        ai_response = ""
        for chunk in response:
            if chunk.message and chunk.message.content:
                data = chunk.message.content                     
                print(data, end="", flush=True)
                ai_response += data
        engine.say(ai_response)
        engine.runAndWait()
        print()
        
        # 将 AI 回复添加到上下文
        conversation.append({"role": "assistant", "content": ai_response})
        engine.stop()

@app.post("/extract_triples", response_model=TripleResponse)
def extract_triples(text_input: TextInput):
    """
    从文本中提取三元组（主语、谓语、宾语）
    """
    try:
        llm = ChatOllama(
            model="qwen2.5:3b",
            base_url="http://localhost:11434",
            temperature=0,
            num_predict=2048,
            top_k=40,
            top_p=0.9,
        )
        
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "你是信息抽取专家。从给定的文本中提取所有（主语、谓语、宾语）三元组，并以JSON数组格式输出，每个元素包含subject, predicate, object字段。"
            ),
            ("human", "文本：{input}"),
        ])
        
        chain = prompt | llm
        response = chain.invoke({
            "input": text_input.text,  # 使用传入的文本参数
        })
        
        # 解析响应内容
        content = response.content if hasattr(response, 'content') else str(response)
        
        # 尝试解析JSON，如果失败则返回原始内容
        try:
            # 提取JSON部分（如果响应中包含其他文本）
            if '```json' in content:
                json_str = content.split('```json')[1].split('```')[0]
            elif '```' in content:
                json_str = content.split('```')[1]
            else:
                json_str = content
            triples_data = json.loads(json_str)
            return {"triples": triples_data}
        except:
            # 如果解析失败，返回单个三元组格式
            return {"triples": [{"subject": "", "predicate": "", "object": content}]}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"提取三元组失败: {str(e)}")

@app.get('/test_extract_triples')
def test_extract_triples():
    """
    测试函数
    """
    test_input = TextInput(text="姚明是著名的篮球运动员，他出生于上海。")
    result = extract_triples(test_input)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result

@app.post('/create_knowledge_base')
def create_knowledge_base(file_path: FilePathInput):
    """
    从文件创建知识库
    """
    
    # 检查文件是否存在
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"文件不存在: {file_path}")
    
    
    try:
        
        ext = Path(file_path).suffix.lower()
        if ext == '.pdf':
            text ,metadata= parse_api.extract_text_from_pdf(file_path)
        if ext == '.epub':
            text ,metadata= parse_api.extract_text_from_epub(file_path)
        
        if not text.strip():
            raise HTTPException(status_code=400, detail="文件无法提取任何文本内容")
        
        # 分割文本（改进的分割方式）
        words = text.split()
        chunks = []
        chunk_size = 500
        overlap = 50  # 添加重叠避免上下文丢失
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk = ' '.join(words[i:i + chunk_size])
            if chunk:  # 只添加非空块
                chunks.append(chunk)
        
        documents = [
            Document(page_content=chunk, metadata=metadata)
            for i, chunk in enumerate(chunks)
        ]
        
        # 创建向量存储
        embeddings = OllamaEmbeddings(
            model="nomic-embed-text",
            base_url="http://localhost:11434"
        )
        # embeddings = HuggingFaceEmbeddings(
        #     model_name="paraphrase-multilingual-MiniLM-L12-v2",  # 多语言，约 470MB
        #     model_kwargs={'device': 'cpu'}
        # )
        # 如果已存在，先清理
        import shutil
        if os.path.exists(CHROMA_DB_PATH):
            shutil.rmtree(CHROMA_DB_PATH)
        
        vector_store = Chroma.from_documents(
            documents,
            embeddings,
            persist_directory=CHROMA_DB_PATH
        )
        
        return {
            "message": f"知识库创建完成",
            "chunks_count": len(chunks),
            "total_characters": len(text),
            "persist_directory": CHROMA_DB_PATH
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建知识库失败: {str(e)}")

@app.post('/insert_knowledge')
def insert_knowledge(file_path: str):
        
    # 检查文件是否存在
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"文件不存在: {file_path}")
    
    try:
        ext = Path(file_path).suffix.lower()
        if ext == '.pdf':
            text ,metadata= parse_api.extract_text_from_pdf(file_path)
        if ext == '.epub':
            text ,metadata= parse_api.extract_text_from_epub(file_path)
        
        if not text.strip():
            raise HTTPException(status_code=400, detail="PDF文件无法提取任何文本内容")
        
        # 分割文本（改进的分割方式）
        words = text.split()
        chunks = []
        chunk_size = 500
        overlap = 50  # 添加重叠避免上下文丢失
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk = ' '.join(words[i:i + chunk_size])
            if chunk:  # 只添加非空块
                chunks.append(chunk)
        
        documents = [
            Document(page_content=chunk, metadata=metadata)
            for i, chunk in enumerate(chunks)
        ]
        
        # 创建向量存储
        embeddings = OllamaEmbeddings(
            model="nomic-embed-text",
            base_url="http://localhost:11434"
        )
        # embeddings = HuggingFaceEmbeddings(
        #     model_name="paraphrase-multilingual-MiniLM-L12-v2",  # 多语言，约 470MB
        #     model_kwargs={'device': 'cpu'}
        # )
        
        vector_store = Chroma(
            persist_directory=CHROMA_DB_PATH,
            embedding_function=embeddings
        )
        vector_store.add_documents(documents)
        return {
            "message": f"知识引入完成",
            "chunks_count": len(chunks),
            "total_characters": len(text),
            "persist_directory": CHROMA_DB_PATH
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"引入知识失败: {str(e)}")

@app.post('/use_knowledge')
def use_knowledge(question_input: QuestionInput):
    """
    基于知识库回答问题
    """
    question = question_input.question
    
    # 检查向量库是否存在
    if not os.path.exists(CHROMA_DB_PATH):
        raise HTTPException(status_code=404, detail="知识库不存在，请先调用/create_knowledge_base接口创建知识库")
    
    try:
        # 1. 加载向量库
        embeddings = OllamaEmbeddings(
            model="qwen2.5:7b",
            base_url="http://localhost:11434"
        )
        
        vector_store = Chroma(
            persist_directory=CHROMA_DB_PATH,
            embedding_function=embeddings
        )
        
        # 检查是否有文档
        try:
            collection_size = vector_store._collection.count()
            if collection_size == 0:
                raise HTTPException(status_code=404, detail="知识库为空")
        except:
            pass
        
        # 2. 创建检索器
        retriever = vector_store.as_retriever(search_kwargs={"k": 3})
        
        # 3. 设置LLM
        llm = ChatOllama(
            model="qwen2.5:7b",
            base_url="http://localhost:11434",
            temperature=0.7
        )
        
        # 4. 构建RAG链
        prompt = ChatPromptTemplate.from_template("""
        基于以下上下文信息，回答用户的问题。如果无法从上下文中找到答案，请如实说明。
        
        上下文信息：
        {context}
        
        用户问题：{question}
        
        请给出准确、专业的回答：
        """)
        
        def format_docs(docs):
            return "\n\n".join([doc.page_content for doc in docs])
        
        rag_chain = (
            {"context": retriever | format_docs, "question": RunnablePassthrough()}
            | prompt
            | llm
            | StrOutputParser()
        )
        
        # 5. 提问
        answer = rag_chain.invoke(question)
        
        return {
            "question": question,
            "answer": answer,
            "status": "success"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询知识库失败: {str(e)}")

@app.get('/health')
def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "chroma_db_exists": os.path.exists(CHROMA_DB_PATH)
    }
