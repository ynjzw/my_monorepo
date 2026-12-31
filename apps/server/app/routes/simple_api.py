from fastapi import Depends,APIRouter
from fastapi import HTTPException
from pydantic import BaseModel, Field
from typing import Literal
from math import isfinite
from ollama import chat as ollama_chat
from sqlalchemy.orm import Session
from sqlalchemy import text,insert
from database import get_db
from schemas import NodeBatchIn,LinkBatchIn,PersonalDataUpdate,eleData
from models import PersonalData,Nodes,liveCycle,ImportedData,Link,family,world,Structure,Population,solar,EleData
import csv, io,json
from PIL import Image, ImageDraw, ImageOps

app=APIRouter()

class ChartDataRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    component: Literal['graph', 'tree', 'circle', 'system', 'funnel']


def _sanitize_tree(node, counter, depth=0):
    if depth > 6 or counter[0] >= 100 or not isinstance(node, dict):
        raise HTTPException(status_code=502, detail="生成的树形数据格式无效")

    name = node.get('name')
    children = node.get('children', [])
    value = node.get('value', 10)
    if not isinstance(name, str) or not name.strip() or not isinstance(children, list):
        raise HTTPException(status_code=502, detail="生成的树形数据格式无效")
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not isfinite(value):
        raise HTTPException(status_code=502, detail="生成的树形数据数值无效")

    counter[0] += 1
    result = {'name': name.strip(), 'value': value}
    if children:
        result['children'] = [
            _sanitize_tree(child, counter, depth + 1)
            for child in children
        ]
    return result


def _sanitize_chart_data(component, payload):
    if not isinstance(payload, dict):
        raise HTTPException(status_code=502, detail="生成的数据格式无效")

    data = payload.get('data')
    if component == 'graph':
        links = payload.get('link')
        if not isinstance(data, list) or not data or len(data) > 100:
            raise HTTPException(status_code=502, detail="生成的关系图节点无效")
        if not isinstance(links, list) or len(links) > 300:
            raise HTTPException(status_code=502, detail="生成的关系图连线无效")
        names = {
            node.get('name') for node in data
            if isinstance(node, dict) and isinstance(node.get('name'), str) and node['name'].strip()
        }
        if len(names) != len(data):
            raise HTTPException(status_code=502, detail="生成的关系图节点名称无效")
        for link in links:
            if (
                not isinstance(link, dict)
                or not isinstance(link.get('source'), str)
                or not isinstance(link.get('target'), str)
                or link['source'] not in names
                or link['target'] not in names
            ):
                raise HTTPException(status_code=502, detail="生成的关系图连线无效")
        return {'data': data, 'link': links, 'layout': 'force'}

    if component in ('tree', 'circle'):
        return {'data': _sanitize_tree(data, [0])}

    if not isinstance(data, list) or not data or len(data) > 50:
        raise HTTPException(status_code=502, detail="生成的图表数据无效")

    if component == 'system':
        colors = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de', '#9a60b4']
        normalized = []
        for index, item in enumerate(data):
            if not isinstance(item, dict) or not isinstance(item.get('name'), str) or not item['name'].strip():
                raise HTTPException(status_code=502, detail="生成的星系图数据无效")
            num = item.get('num', 24)
            size = item.get('size', 20)
            if (
                not isinstance(num, int)
                or isinstance(num, bool)
                or not 1 <= num <= 100
                or not isinstance(size, int)
                or isinstance(size, bool)
                or not 1 <= size <= 100
            ):
                raise HTTPException(status_code=502, detail="生成的星系图尺寸无效")
            normalized.append({
                'circlesize': f'{min(82, 12 + index * 17)}%',
                'num': num,
                'size': size,
                'name': item['name'].strip(),
                'color': colors[index % len(colors)]
            })
        return {'data': normalized}

    normalized = []
    for item in data:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get('name'), str)
            or not item['name'].strip()
            or not isinstance(item.get('value'), (int, float))
            or isinstance(item.get('value'), bool)
            or not isfinite(item['value'])
        ):
            raise HTTPException(status_code=502, detail="生成的漏斗图数据无效")
        normalized.append({'name': item['name'].strip(), 'value': item['value']})
    return {'data': normalized}


@app.post('/generate_chart_data')
def generate_chart_data(request: ChartDataRequest):
    schemas = {
        'graph': '{"data":[{"name":"节点名称","value":10,"symbolSize":50}],"link":[{"source":"节点名称","target":"另一个节点","value":"关系"}]}',
        'tree': '{"data":{"name":"根节点","value":100,"children":[{"name":"子节点","value":20}]}}',
        'circle': '{"data":{"name":"根节点","value":100,"children":[{"name":"子节点","value":20}]}}',
        'system': '{"data":[{"name":"主题名称","num":24,"size":20}]}',
        'funnel': '{"data":[{"name":"阶段名称","value":100}]}'
    }
    try:
        response = ollama_chat(
            model='deepseek-r1:1.5b',
            format='json',
            messages=[
                {
                    'role': 'system',
                    'content': (
                        '根据用户描述生成合理的中文图表数据。只返回 JSON，不要 markdown 或解释。'
                        f'结构必须符合：{schemas[request.component]} '
                        '名称简洁，数量适中；关系图的连线 source/target 必须引用已有节点名称。'
                    )
                },
                {'role': 'user', 'content': request.prompt.strip()}
            ]
        )
    except Exception as error:
        raise HTTPException(status_code=502, detail='图表数据生成服务暂不可用') from error

    try:
        payload = json.loads(response.message.content)
    except (AttributeError, TypeError, json.JSONDecodeError) as error:
        raise HTTPException(status_code=502, detail='图表数据生成结果无法解析') from error
    return _sanitize_chart_data(request.component, payload)

@app.get('/cropCircle')
def crop_circle(input_path, output_path, size=None, supersample=4):
    """
    将图片裁剪为圆形，输出透明背景的 PNG。
    :param size: 输出边长（像素），None 则用原图短边
    :param supersample: 超采样倍数，用于抗锯齿
    """
    img = Image.open(input_path).convert("RGBA")
    # 居中裁剪为正方形
    img = ImageOps.fit(img, (img.width, img.height), centering=(0.5, 0.5))
    side = min(img.size)
    img = img.crop(((img.width - side) // 2, (img.height - side) // 2,
                    (img.width + side) // 2, (img.height + side) // 2))

    if size:
        img = img.resize((size, size), Image.LANCZOS)
    s = img.width

    # 超采样蒙版：放大 s*supersample 画圆，再缩小，得到平滑边缘
    mask = Image.new("L", (s * supersample, s * supersample), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, s * supersample, s * supersample), fill=255)
    mask = mask.resize((s, s), Image.LANCZOS)

    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    out.save(output_path, "PNG")

@app.get('/sum2whole')
def sum2whole(df):
    df['col'] = df['col'] / df['col'].sum() * 100
    df['col'] = df['col'].clip(lower=1)   # 小于 1 置 1

@app.get('/csv_to_tree')
def csv_to_tree(csv_text):
    reader = csv.reader(io.StringIO(csv_text.strip()))
    rows = list(reader)
    header, data = rows[0], rows[1:]

    parent_map = {}  # 父 -> [子...]
    for row in data:
        parent = row[0].strip()
        # 子节点列可能被拆成多列（因引号内逗号），合并
        children_raw = ','.join(row[1:]).strip()
        children = [c.strip() for c in children_raw.split(',') if c.strip()]
        parent_map.setdefault(parent, []).extend(children)

    all_children = set(c for chs in parent_map.values() for c in chs)
    roots = [p for p in parent_map if p not in all_children]
    root_name = '孩子' if '孩子' in roots else (roots[0] if roots else next(iter(parent_map)))

    def build(name):
        node = {'name': name, 'value': 10}
        chs = parent_map.get(name)
        if chs:
            node['children'] = [build(c) for c in chs]
        return node

    tree = {'name': '我', 'value': 100, 'symbolSize': 10, 'children': []}
    if root_name == '孩子':
        tree['children'] = [build(c) for c in parent_map.get('孩子', [])]
    else:
        tree['children'] = [build(root_name)]
    return tree

# ========== 2. 树 -> 圆圈 ==========
def build_circle_node(node):
    obj = {'$count': node.get('value', 10)}
    for child in node.get('children', []):
        obj[child['name']] = build_circle_node(child)
    return obj

@app.get('/tree_to_circle')
def tree_to_circle(tree):
    result = {}
    for child in tree.get('children', []):
        result[child['name']] = build_circle_node(child)
    return {tree['name']: result}

@app.get('/data')
def get_datas(db:Session=Depends(get_db)):
    data = db.query(ImportedData).all()
    return [item.to_dict() for item in data]

@app.get('/nodes')
def get_nodes(db:Session=Depends(get_db)):
    nodes = db.query(Nodes).all()
    return nodes

@app.get('/liveCycle')
def get_liveCycle(db:Session=Depends(get_db)):
    data = db.query(liveCycle).all()
    return data

@app.get('/population_structure')
def get_population_structure(db:Session=Depends(get_db)):
    data = db.query(Population).all()
    return data

@app.get('/base_nodes')
def get_base_nodes(node_type: str ,db:Session=Depends(get_db)):
    data = db.query(Nodes).filter(Nodes.node_type==node_type).all()
    return data

@app.get('/maslow_needs')
def get_maslow_needs(db:Session=Depends(get_db)):
    data = db.query(Nodes).filter(Nodes.node_type=='马斯洛需求').all()
    return data

@app.get('/ele_data')
def get_eleData(db:Session=Depends(get_db)):
    data = db.query(EleData).all()
    return data

@app.get('/personal_data')
def get_personal_data(db:Session=Depends(get_db)):
    data = db.query(PersonalData).first()
    return data

@app.get('/old_structure')
def get_old_structure(db:Session=Depends(get_db)):
    data = db.query(Structure).filter(Structure.type=='old').all()
    return data

@app.get('/new_structure')
def get_new_structure(db:Session=Depends(get_db)):
    data = db.query(Structure).filter(Structure.type=='new').all()
    return data

@app.get('/link')
def get_link(db:Session=Depends(get_db)):
    link = db.query(Link).all()
    return link

@app.get('/solar')
def get_solar(db:Session=Depends(get_db)):
    solar = db.query(solar).all()
    return solar

@app.get('/family')
def get_family(db:Session=Depends(get_db)):
    data = db.query(family).all()
    return data

@app.get('/world')
def get_world(db:Session=Depends(get_db)):
    data = db.query(world).all()
    return data

@app.get('/supply_chain')
def get_supply_chain(db:Session=Depends(get_db)):
    data = db.query(Nodes).filter(Nodes.node_type=='供应链').all()
    return data

@app.get('/sidebar_options')
def get_sidebar_options(db:Session=Depends(get_db)):
    industries = db.execute(text(
        "SELECT DISTINCT name FROM industry WHERE type='门类'"
    )).scalars().all()
    subjects = db.execute(text(
        "SELECT DISTINCT name FROM subjects WHERE name IS NOT NULL AND name <> '' ORDER BY name"
    )).scalars().all()
    return {
        "industries": industries,
        "subjects": subjects,
    }

@app.post('/insert_nodes')
def insert_nodes(payload: NodeBatchIn, db:Session=Depends(get_db)):
    rows = [
        {
            "id": n.id,
            "name": n.name,
            "x": n.x,
            "y": n.y,
            "symbolSize": n.symbolSize,
            "symbol": n.symbol
        }
        for n in payload.nodes
    ]
    
    sql = text("""
        INSERT INTO nodes (id, name, x, y, symbol, symbolSize)
        VALUES (:id, :name, :x, :y, :symbol, :symbolSize)
    """)
    db.execute(sql, rows)
    db.commit()

    return {"inserted": len(rows)}

@app.post('/insert_links')
def insert_links(payload: LinkBatchIn, db:Session=Depends(get_db)):
    rows = [n.model_dump() for n in payload.links]    
    stmt = insert(Link).values(rows)
    db.execute(stmt)
    db.commit()

    return {"inserted": len(rows)}


@app.post('/update_personal_data')
def update_personal_data(payload:PersonalDataUpdate,db:Session=Depends(get_db)):
    db.query(PersonalData).filter(PersonalData.user_id == payload.user_id).update({
        "skill": payload.skill,
        "resource": payload.resource,
        "wish": payload.wish,
    })
    db.commit()
